"""Servidor del dashboard: WebSocket, API y web compilada.

Arranque: uvicorn dashboard.app:crear_app --factory --port 8000
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from . import layout as L
from .conectores.calendario import espec_calendario, listar_calendarios
from .conectores.gmail import espec_gmail
from .conectores.sol import espec_sol
from .conectores.spotify import controlar as controlar_spotify
from .conectores.spotify import espec_spotify
from .conectores.tareas import completar_tarea, espec_tareas, listar_listas
from .conectores.tiempo import buscar_ciudad, espec_tiempo
from .credenciales import Credenciales
from .cuentas import crear_rutas_cuentas
from .fuentes import GestorFuentes, SinConectar, especs_de_layout
from .hub import Hub
from .oauth import Tokens
from .pomodoro import Pomodoro
from .uso import UsoIA, espec_uso

RUTA_BASE = Path(__file__).resolve().parents[2]  # carpeta dashboard/
RUTA_DATOS = RUTA_BASE / "datos"
RUTA_WEB = RUTA_BASE / "web" / "dist"

OPERACIONES = {
    "anadir_widget": lambda lay, m: L.anadir_widget(lay, m["pantalla"], m["tipo"]),
    "quitar_widget": lambda lay, m: L.quitar_widget(lay, m["widget"]),
    "configurar_widget": lambda lay, m: L.configurar_widget(lay, m["widget"], m["config"]),
    "colocar_widgets": lambda lay, m: L.colocar_widgets(lay, m["pantalla"], m["posiciones"]),
    "anadir_pantalla": lambda lay, m: L.anadir_pantalla(lay),
    "quitar_pantalla": lambda lay, m: L.quitar_pantalla(lay, m["pantalla"]),
    "renombrar_pantalla": lambda lay, m: L.renombrar_pantalla(lay, m["pantalla"], m["nombre"]),
    "mover_pantalla": lambda lay, m: L.mover_pantalla(lay, m["pantalla"], m["posicion"]),
    "cambiar_tema": lambda lay, m: L.configurar_tema(lay, m["valores"]),
}
MAX_CUERPO_USO = 4096
ORDENES_POMODORO = {"iniciar", "pausar", "reiniciar", "saltar"}
URL_VUELTA = "http://127.0.0.1:8000/api/cuentas/vuelta"
FUENTES_DE = {"google": ("gmail", "calendario", "tareas"), "spotify": ("spotify",)}
ERRORES_SPOTIFY = {403: "Spotify no deja hacer eso (hace falta Premium)",
                   404: "No hay ningún dispositivo de Spotify activo"}

log = logging.getLogger(__name__)


class ErrorAviso(ValueError):
    """Error que se le enseña tal cual al cliente que hizo la acción."""


def crear_app(ruta_datos=None, registro=None, http: httpx.AsyncClient | None = None,
              reloj=time.monotonic, url_vuelta: str | None = None, retardo_spotify: float = 0.6) -> FastAPI:
    ruta_datos = Path(ruta_datos or os.environ.get("DASHBOARD_DATOS") or RUTA_DATOS)
    ruta_layout = ruta_datos / "layout.json"
    http = http or httpx.AsyncClient(timeout=10)
    credenciales = Credenciales(ruta_datos / "credenciales.json")
    tokens = Tokens(http, credenciales)
    uso = UsoIA(ruta_datos)
    url_vuelta = url_vuelta or os.environ.get("DASHBOARD_URL_VUELTA") or URL_VUELTA
    registro = registro if registro is not None else {
        "tiempo": espec_tiempo(http),
        "gmail": espec_gmail(tokens),
        "calendario": espec_calendario(tokens),
        "spotify": espec_spotify(tokens),
        "tareas": espec_tareas(tokens),
        "uso": espec_uso(uso),
        "sol": espec_sol(http),
    }
    hub = Hub()
    gestor = GestorFuentes(hub.publicar_dato)
    estado = {"layout": L.cargar(ruta_layout), "fuentes": {}}
    pomodoro = Pomodoro(estado["layout"].get("pomodoro", L.POMODORO_POR_DEFECTO), reloj=reloj)

    def msg_layout() -> dict:
        return {"tipo": "layout", "layout": estado["layout"], "fuentes": estado["fuentes"],
                "cuentas": credenciales.resumen()}

    def msg_pomodoro() -> dict:
        return {"tipo": "pomodoro", **pomodoro.estado()}

    def aplicar_fuentes(especs, fuentes) -> None:
        estado["fuentes"] = fuentes
        gestor.sincronizar(especs)
        activas = {e.id for e in especs}
        for fid in list(hub.datos):
            if fid not in activas:
                del hub.datos[fid]

    async def cambiar_layout(nuevo: dict) -> None:
        # Primero se comprueba y se guarda; el estado solo cambia si todo ha ido bien.
        especs, fuentes = especs_de_layout(nuevo, registro)
        L.guardar(ruta_layout, nuevo)
        estado["layout"] = nuevo
        aplicar_fuentes(especs, fuentes)
        await hub.difundir(msg_layout())

    async def cuentas_cambiadas(servicio: str) -> None:
        gestor.reiniciar({f for f in gestor.activas
                          if any(f == p or f.startswith(p + ":") for p in FUENTES_DE[servicio])})
        await hub.difundir(msg_layout())

    async def mandar_a_spotify(orden: str, valor) -> None:
        try:
            await controlar_spotify(tokens, orden, valor)
        except SinConectar as error:
            raise ErrorAviso("Conecta Spotify desde el PC") from error
        except ErrorAviso:
            raise
        except ValueError as error:  # valor no válido (p. ej. volumen fuera de 0 a 100)
            raise ErrorAviso(str(error)) from error
        except httpx.HTTPStatusError as error:
            raise ErrorAviso(ERRORES_SPOTIFY.get(error.response.status_code, "Spotify no responde")) from error
        except httpx.HTTPError as error:
            raise ErrorAviso("Spotify no responde") from error
        # Spotify tarda un poco en reflejar el cambio: se vuelve a consultar en un momento.
        asyncio.get_running_loop().call_later(retardo_spotify, gestor.reiniciar, {"spotify"})

    async def completar(widget_id: str, tarea: str) -> None:
        if not isinstance(tarea, str) or not tarea:
            raise ValueError("Tarea no válida")
        _, widget = L.buscar_widget(estado["layout"], widget_id)
        if widget["tipo"] != "tareas":
            raise ErrorAviso("Ese widget no es de tareas")
        cuenta, lista = widget["config"].get("cuenta"), widget["config"].get("lista")
        if not cuenta or not lista:
            raise ErrorAviso("Elige una lista en ajustes ⚙")
        try:
            await completar_tarea(tokens, cuenta, lista, tarea)
        except SinConectar as error:
            raise ErrorAviso(str(error)) from error
        except httpx.HTTPError as error:
            raise ErrorAviso("No se pudo completar la tarea") from error
        finally:  # con éxito o con error, la web recibe el estado real de la lista
            gestor.reiniciar({estado["fuentes"].get(widget_id)} - {None})

    async def atender(mensaje: dict) -> None:
        accion = mensaje["accion"]
        if accion in OPERACIONES:
            await cambiar_layout(OPERACIONES[accion](estado["layout"], mensaje))
        elif accion == "configurar_pomodoro":
            nuevo = L.configurar_pomodoro(estado["layout"], mensaje["valores"])
            await cambiar_layout(nuevo)
            pomodoro.cambiar_duraciones(nuevo["pomodoro"])
            await hub.difundir(msg_pomodoro())
        elif accion == "pomodoro" and mensaje["orden"] in ORDENES_POMODORO:
            getattr(pomodoro, mensaje["orden"])()
            await hub.difundir(msg_pomodoro())
        elif accion == "spotify":
            await mandar_a_spotify(mensaje["orden"], mensaje.get("valor"))
        elif accion == "completar_tarea":
            await completar(mensaje["widget"], mensaje["tarea"])
        else:
            raise ValueError(f"Acción desconocida: {accion}")

    async def bucle_pomodoro() -> None:
        while True:
            await asyncio.sleep(1)
            try:
                if pomodoro.tick():
                    await hub.difundir(msg_pomodoro())
            except Exception:  # el bucle tiene que sobrevivir a cualquier fallo puntual
                log.exception("Fallo en el bucle del pomodoro")

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        aplicar_fuentes(*especs_de_layout(estado["layout"], registro))
        tarea = asyncio.create_task(bucle_pomodoro())
        yield
        tarea.cancel()
        with suppress(asyncio.CancelledError):
            await tarea
        await gestor.parar()
        await http.aclose()

    app = FastAPI(lifespan=lifespan)

    @app.get("/api/ciudades")
    async def ciudades(q: str) -> list[dict]:
        return await buscar_ciudad(http, q)

    @app.get("/api/calendarios")
    async def calendarios(cuenta: str) -> list[dict]:
        if cuenta not in credenciales.cuentas("google"):  # sin PIN: no se crean candados por nombres al azar
            raise HTTPException(409, "Esa cuenta de Google no está conectada")
        try:
            return await listar_calendarios(tokens, cuenta)
        except SinConectar as error:
            raise HTTPException(409, str(error)) from error
        except httpx.HTTPError as error:
            raise HTTPException(502, "Google no responde") from error

    @app.get("/api/listas-tareas")
    async def listas_tareas(cuenta: str) -> list[dict]:
        if cuenta not in credenciales.cuentas("google"):
            raise HTTPException(409, "Esa cuenta de Google no está conectada")
        try:
            return await listar_listas(tokens, cuenta)
        except SinConectar as error:
            raise HTTPException(409, str(error)) from error
        except httpx.HTTPError as error:
            raise HTTPException(502, "Google no responde") from error

    app.include_router(crear_rutas_cuentas(credenciales, tokens, url_vuelta, cuentas_cambiadas, uso=uso),
                       prefix="/api/cuentas")

    @app.post("/api/uso")
    async def recibir_uso(request: Request) -> dict:
        if not uso.token_valido(request.headers.get("x-token")):  # primero el token, luego el cuerpo
            raise HTTPException(401, "Token no válido")
        largo = request.headers.get("content-length", "")
        if largo.isdigit() and int(largo) > MAX_CUERPO_USO:
            raise HTTPException(413, "Cuerpo demasiado grande")
        crudo = b""
        async for trozo in request.stream():
            crudo += trozo
            if len(crudo) > MAX_CUERPO_USO:
                raise HTTPException(413, "Cuerpo demasiado grande")
        try:
            uso.guardar(json.loads(crudo))
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        gestor.reiniciar({"uso"})
        return {"ok": True}

    @app.websocket("/ws")
    async def websocket(ws: WebSocket) -> None:
        # Un navegador siempre manda Origin: si no es esta misma web, se rechaza.
        origen = ws.headers.get("origin")
        if origen is not None and urlparse(origen).netloc.lower() != ws.headers.get("host", "").lower():
            await ws.close(code=1008)
            return
        await ws.accept()
        hub.clientes.add(ws)
        try:
            await ws.send_json(msg_layout())
            await ws.send_json(msg_pomodoro())
            for fuente, valor in list(hub.datos.items()):
                await ws.send_json({"tipo": "dato", "fuente": fuente, **valor})
            while True:
                texto = await ws.receive_text()
                try:
                    await atender(json.loads(texto))
                    continue
                except WebSocketDisconnect:
                    raise
                except (L.ErrorLayout, ErrorAviso) as error:
                    await ws.send_json({"tipo": "error", "mensaje": str(error)})
                except json.JSONDecodeError:
                    log.warning("Mensaje que no es JSON: %.200s", texto)
                    await ws.send_json({"tipo": "error", "mensaje": "Error interno"})
                except (KeyError, TypeError, ValueError):
                    await ws.send_json({"tipo": "error", "mensaje": "Petición no válida"})
                except Exception:
                    log.exception("Error atendiendo %.200s", texto)
                    await ws.send_json({"tipo": "error", "mensaje": "Error interno"})
                # Tras cualquier error se reenvía el layout para que el cliente deshaga lo que no se aceptó.
                await ws.send_json(msg_layout())
        except WebSocketDisconnect:
            pass
        finally:
            hub.clientes.discard(ws)

    if RUTA_WEB.is_dir():
        app.mount("/", StaticFiles(directory=RUTA_WEB, html=True), name="web")

    return app
