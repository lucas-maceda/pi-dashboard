"""Sección «Cuentas» (desde el PC, con PIN): clientes OAuth y conexión de Google y Spotify.

«Conectar» crea un `state` de un solo uso con su verificador PKCE y devuelve la URL de
autorización. Google o Spotify vuelven a /api/cuentas/vuelta con el código, que se canjea
por los tokens. Si esa página no puede cargar (servidor en la Pi), se pega su URL en la sección.
"""
from __future__ import annotations

import html
import secrets
import threading
import time
from typing import Awaitable, Callable
from urllib.parse import parse_qs, urlparse

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from . import oauth
from .credenciales import SERVICIOS, Credenciales, pin_valido
from .fuentes import SinConectar

DURACION_SESION = 30 * 60
DURACION_FLUJO = 10 * 60
MAX_FALLOS = 5
BLOQUEO = 60
BLOQUEO_MAX = 3600
URL_PERFIL = {
    "google": "https://gmail.googleapis.com/gmail/v1/users/me/profile",
    "spotify": "https://api.spotify.com/v1/me",
}


class ErrorCuenta(Exception):
    """Fallo al conectar una cuenta; el mensaje se enseña en la sección Cuentas."""


class Pin(BaseModel):
    pin: str
    pin_actual: str | None = None


class Cliente(BaseModel):
    servicio: str
    id: str
    secreto: str | None = None


class UrlVuelta(BaseModel):
    url: str


class Sesiones:
    """Sesiones abiertas con el PIN (en memoria) y freno a quien prueba PINs a ciegas."""

    def __init__(self, reloj: Callable[[], float] = time.monotonic):
        self._reloj = reloj
        self._abiertas: dict[str, float] = {}
        self._fallos = 0
        self._bloqueo_hasta = 0.0
        self._bloqueo = BLOQUEO
        # Un solo scrypt a la vez (unos 16 MB cada uno) y el contador de fallos sin carreras.
        self._candado = threading.Lock()

    def cerrar_todas(self) -> None:
        self._abiertas.clear()

    def abrir(self) -> str:
        token = secrets.token_urlsafe(32)
        self._abiertas[token] = self._reloj() + DURACION_SESION
        return token

    def valida(self, token: str | None) -> bool:
        caduca = self._abiertas.get(token or "")
        if caduca is None:
            return False
        if caduca < self._reloj():
            self._abiertas.pop(token, None)
            return False
        return True

    def comprobar(self, credenciales: Credenciales, pin) -> None:
        with self._candado:
            if self._reloj() < self._bloqueo_hasta:
                raise HTTPException(429, "Demasiados intentos: espera un poco")
            if not credenciales.comprobar_pin(pin):
                self._fallos += 1
                if self._fallos >= MAX_FALLOS:
                    self._fallos = 0
                    self._bloqueo_hasta = self._reloj() + self._bloqueo
                    # Cada bloqueo dura el doble que el anterior, hasta 1 h.
                    self._bloqueo = min(self._bloqueo * 2, BLOQUEO_MAX)
                raise HTTPException(403, "PIN incorrecto")
            self._fallos = 0
            self._bloqueo = BLOQUEO


def _pagina(titulo: str, texto: str) -> str:
    return ("<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            f"<title>{html.escape(titulo)}</title>"
            "<body style='font-family:system-ui;background:#0a1214;color:#f2f4f5;padding:40px'>"
            f"<h1>{html.escape(titulo)}</h1><p>{html.escape(texto)}</p></body>")


def crear_rutas_cuentas(credenciales: Credenciales, tokens: oauth.Tokens, url_vuelta: str,
                        al_cambiar: Callable[[str], Awaitable[None]],
                        reloj: Callable[[], float] = time.monotonic, uso=None) -> APIRouter:
    rutas = APIRouter()
    sesiones = Sesiones(reloj)
    flujos: dict[str, tuple[str, str, float]] = {}  # state → (servicio, verificador, caduca)

    def con_sesion(x_sesion: str | None = Header(default=None)) -> None:
        if not sesiones.valida(x_sesion):
            raise HTTPException(401, "Hace falta el PIN")

    privada = [Depends(con_sesion)]

    @rutas.get("/uso", dependencies=privada)
    async def token_uso() -> dict:
        if uso is None:
            raise HTTPException(404)
        return {"token": uso.token()}

    def resumen() -> dict:
        return {**credenciales.resumen_privado(), "vuelta": url_vuelta}

    async def completar(codigo: str | None, estado: str | None, error: str | None) -> tuple[str, str]:
        flujo = flujos.pop(estado or "", None)  # de un solo uso, también si se canceló
        if error:
            raise ErrorCuenta(f"Se canceló la autorización ({error})")
        if flujo is None or flujo[2] < reloj():
            raise ErrorCuenta("El enlace ha caducado o ya se usó: vuelve a pulsar «Conectar»")
        servicio, verificador, _ = flujo
        if not codigo:
            raise ErrorCuenta("Falta el código de autorización")
        try:
            respuesta = await oauth.pedir_token(tokens.http, servicio, credenciales.cliente(servicio), {
                "grant_type": "authorization_code", "code": codigo,
                "redirect_uri": url_vuelta, "code_verifier": verificador,
            })
            perfil = await tokens.http.get(URL_PERFIL[servicio],
                                           headers={"Authorization": f"Bearer {respuesta['access_token']}"})
            perfil.raise_for_status()
            perfil = perfil.json()
            if servicio == "google":
                cuenta, datos = perfil["emailAddress"], {}
            else:
                cuenta, datos = perfil["id"], {"nombre": perfil.get("display_name") or perfil["id"]}
        except (SinConectar, httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError) as fallo:
            raise ErrorCuenta(f"No se pudo completar la conexión: {fallo}") from fallo
        # Solo se exigen los obligatorios; los opcionales (Tareas) se pueden dejar sin marcar.
        concedidos = respuesta.get("scope")
        if concedidos and not set(oauth.PROVEEDORES[servicio].alcances) <= set(str(concedidos).split()):
            raise ErrorCuenta("Faltan permisos: marca todas las casillas al autorizar")
        if not respuesta.get("refresh_token"):
            raise ErrorCuenta("No llegó el token de renovación: quita el acceso de la app en tu cuenta "
                              "y vuelve a conectar")
        credenciales.guardar_cuenta(servicio, cuenta, {"refresh_token": respuesta["refresh_token"], **datos},
                                    unica=servicio == "spotify")
        tokens.olvidar(servicio)
        tokens.recordar(servicio, cuenta, respuesta)
        await al_cambiar(servicio)
        return servicio, cuenta

    @rutas.get("/estado")
    def estado() -> dict:
        return {"hay_pin": credenciales.hay_pin}

    # Las rutas del PIN son síncronas a propósito: scrypt corre en el pool de hilos de FastAPI
    # y no bloquea el bucle de eventos.
    @rutas.post("/pin")
    def crear_o_cambiar_pin(cuerpo: Pin) -> dict:
        if credenciales.hay_pin:
            sesiones.comprobar(credenciales, cuerpo.pin_actual or "")
        if not pin_valido(cuerpo.pin):
            raise HTTPException(400, "El PIN son de 4 a 8 cifras")
        credenciales.fijar_pin(cuerpo.pin)
        sesiones.cerrar_todas()
        return {"sesion": sesiones.abrir()}

    @rutas.post("/entrar")
    def entrar(cuerpo: Pin) -> dict:
        sesiones.comprobar(credenciales, cuerpo.pin)
        return {"sesion": sesiones.abrir()}

    @rutas.get("", dependencies=privada)
    def ver() -> dict:
        return resumen()

    @rutas.put("/clientes", dependencies=privada)
    def fijar_cliente(cuerpo: Cliente) -> dict:
        try:
            credenciales.fijar_cliente(cuerpo.servicio, cuerpo.id, cuerpo.secreto)
        except ValueError as error:
            raise HTTPException(400, str(error)) from error
        tokens.olvidar(cuerpo.servicio)
        return resumen()

    @rutas.post("/{servicio}/conectar", dependencies=privada)
    async def conectar(servicio: str) -> dict:
        if servicio not in SERVICIOS:
            raise HTTPException(404, "Servicio desconocido")
        cliente = credenciales.cliente(servicio)
        if not cliente:
            raise HTTPException(400, "Primero guarda el ID de cliente")
        ahora = reloj()
        for viejo in [e for e, f in flujos.items() if f[2] < ahora]:
            del flujos[viejo]
        estado_nuevo = secrets.token_urlsafe(24)
        verificador, reto = oauth.pkce()
        flujos[estado_nuevo] = (servicio, verificador, ahora + DURACION_FLUJO)
        return {"url": oauth.url_autorizacion(servicio, cliente["id"], url_vuelta, estado_nuevo, reto)}

    @rutas.get("/vuelta", response_class=HTMLResponse)
    async def vuelta_navegador(code: str | None = None, state: str | None = None, error: str | None = None):
        try:
            servicio, cuenta = await completar(code, state, error)
        except ErrorCuenta as fallo:
            return HTMLResponse(_pagina("No se pudo conectar", str(fallo)), status_code=400)
        return HTMLResponse(_pagina("Cuenta conectada", f"{cuenta} ({servicio}). Ya puedes cerrar esta pestaña."))

    @rutas.post("/vuelta", dependencies=privada)
    async def vuelta_pegada(cuerpo: UrlVuelta) -> dict:
        try:
            consulta = parse_qs(urlparse(cuerpo.url.strip()).query)
        except ValueError as error:
            raise HTTPException(400, "Esa dirección no es válida") from error

        def uno(clave):
            return consulta.get(clave, [None])[0]

        try:
            servicio, cuenta = await completar(uno("code"), uno("state"), uno("error"))
        except ErrorCuenta as fallo:
            raise HTTPException(400, str(fallo)) from fallo
        return {"servicio": servicio, "cuenta": cuenta, **resumen()}

    @rutas.delete("/{servicio}/{cuenta}", dependencies=privada)
    async def quitar(servicio: str, cuenta: str) -> dict:
        if servicio not in SERVICIOS or not credenciales.quitar_cuenta(servicio, cuenta):
            raise HTTPException(404, "Esa cuenta no está conectada")
        tokens.olvidar(servicio, cuenta)
        await al_cambiar(servicio)
        return resumen()

    return rutas
