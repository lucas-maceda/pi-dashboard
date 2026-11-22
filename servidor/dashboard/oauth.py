"""OAuth 2 con PKCE para Google y Spotify, y caché de tokens de acceso.

Los tokens de renovación están en Credenciales; los de acceso (1 h) solo en memoria.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import secrets
import time
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import urlencode

import httpx

from .credenciales import Credenciales
from .fuentes import SinConectar


@dataclass(frozen=True)
class Proveedor:
    url_autorizacion: str
    url_token: str
    alcances: tuple[str, ...]  # obligatorios: sin ellos la cuenta no se guarda
    extra: dict = field(default_factory=dict)  # parámetros añadidos a la URL de autorización
    opcionales: tuple[str, ...] = ()  # se piden, pero se puede conectar sin ellos (p. ej. Tareas)


PROVEEDORES = {
    "google": Proveedor(
        "https://accounts.google.com/o/oauth2/v2/auth",
        "https://oauth2.googleapis.com/token",
        ("https://www.googleapis.com/auth/gmail.metadata", "https://www.googleapis.com/auth/calendar.readonly"),
        # offline + consent: Google devuelve siempre el token de renovación.
        {"access_type": "offline", "prompt": "consent"},
        opcionales=("https://www.googleapis.com/auth/tasks",),
    ),
    "spotify": Proveedor(
        "https://accounts.spotify.com/authorize",
        "https://accounts.spotify.com/api/token",
        ("user-read-playback-state", "user-modify-playback-state", "user-read-currently-playing"),
    ),
}


def pkce() -> tuple[str, str]:
    """Devuelve (verificador, reto S256)."""
    verificador = secrets.token_urlsafe(64)
    reto = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()
    return verificador, reto


def url_autorizacion(servicio: str, cliente_id: str, vuelta: str, estado: str, reto: str) -> str:
    p = PROVEEDORES[servicio]
    return p.url_autorizacion + "?" + urlencode({
        "client_id": cliente_id, "response_type": "code", "redirect_uri": vuelta,
        "scope": " ".join(p.alcances + p.opcionales), "state": estado,
        "code_challenge": reto, "code_challenge_method": "S256", **p.extra,
    })


def _codigo_error(respuesta: httpx.Response) -> str:
    try:
        return str(respuesta.json().get("error", respuesta.status_code))
    except (ValueError, AttributeError):
        return str(respuesta.status_code)


async def pedir_token(http: httpx.AsyncClient, servicio: str, cliente: dict, datos: dict) -> dict:
    """POST al endpoint de tokens. Si el servicio rechaza la autorización, lanza SinConectar."""
    cuerpo = {**datos, "client_id": cliente["id"]}
    if cliente.get("secreto"):
        cuerpo["client_secret"] = cliente["secreto"]
    respuesta = await http.post(PROVEEDORES[servicio].url_token, data=cuerpo)
    if respuesta.status_code in (400, 401):
        raise SinConectar(f"{servicio} rechazó la autorización ({_codigo_error(respuesta)})")
    respuesta.raise_for_status()
    return respuesta.json()


class Tokens:
    """Da un token de acceso válido por cuenta y hace peticiones autorizadas."""

    MARGEN = 60  # se renueva un minuto antes de que caduque

    def __init__(self, http: httpx.AsyncClient, credenciales: Credenciales,
                 reloj: Callable[[], float] = time.monotonic):
        self.http = http
        self._cred = credenciales
        self._reloj = reloj
        self._cache: dict[tuple[str, str], tuple[str, float]] = {}
        self._candados: dict[tuple[str, str], asyncio.Lock] = {}

    def cuenta_unica(self, servicio: str) -> str:
        """Para Spotify, que solo tiene una cuenta."""
        cuentas = self._cred.cuentas(servicio)
        if not cuentas:
            raise SinConectar("Conecta la cuenta desde el PC")
        return next(iter(cuentas))

    def recordar(self, servicio: str, cuenta: str, respuesta: dict) -> None:
        caduca = self._reloj() + float(respuesta.get("expires_in", 3600))
        self._cache[(servicio, cuenta)] = (respuesta["access_token"], caduca)

    def olvidar(self, servicio: str, cuenta: str | None = None) -> None:
        for clave in [c for c in self._cache if c[0] == servicio and cuenta in (None, c[1])]:
            del self._cache[clave]

    async def acceso(self, servicio: str, cuenta: str) -> str:
        clave = (servicio, cuenta)
        # Un candado por cuenta: Spotify cambia el token de renovación y dos renovaciones a la vez lo romperían.
        async with self._candados.setdefault(clave, asyncio.Lock()):
            guardado = self._cache.get(clave)
            if guardado and guardado[1] - self.MARGEN > self._reloj():
                return guardado[0]
            cliente = self._cred.cliente(servicio)
            datos = self._cred.cuenta(servicio, cuenta)
            if not cliente or not datos:
                raise SinConectar("Conecta la cuenta desde el PC")
            respuesta = await pedir_token(self.http, servicio, cliente,
                                          {"grant_type": "refresh_token", "refresh_token": datos["refresh_token"]})
            # La cuenta pudo quitarse o reconectarse mientras se esperaba al servicio.
            actual = self._cred.cuenta(servicio, cuenta)
            if not actual or actual["refresh_token"] != datos["refresh_token"]:
                raise SinConectar("La cuenta ha cambiado: vuelve a intentarlo")
            nuevo = respuesta.get("refresh_token")
            if nuevo and nuevo != datos["refresh_token"]:
                self._cred.guardar_cuenta(servicio, cuenta, {**datos, "refresh_token": nuevo})
            self.recordar(servicio, cuenta, respuesta)
            return respuesta["access_token"]

    async def pedir(self, servicio: str, cuenta: str, metodo: str, url: str, **kwargs) -> httpx.Response:
        """Petición con el token de la cuenta. Un 401 renueva el token y se reintenta una vez."""
        for intento in (1, 2):
            token = await self.acceso(servicio, cuenta)
            respuesta = await self.http.request(metodo, url, headers={"Authorization": f"Bearer {token}"}, **kwargs)
            if respuesta.status_code == 401 and intento == 1:
                self.olvidar(servicio, cuenta)
                continue
            respuesta.raise_for_status()
            return respuesta
        raise AssertionError("inalcanzable")
