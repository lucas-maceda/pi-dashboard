"""Fuentes de datos: cada una consulta un servicio cada cierto tiempo y publica el resultado."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Awaitable, Callable

log = logging.getLogger(__name__)

Publicar = Callable[[str, dict], Awaitable[None]]
Dormir = Callable[[float], Awaitable[None]]


class SinConectar(Exception):
    """Falta la cuenta o ya no vale: el widget pide conectarla desde el PC."""


@dataclass(frozen=True)
class Espec:
    """Qué consultar (`obtener`), cada cuánto (`intervalo`, en segundos) y con qué id publicarlo.

    Si hay `intervalo_de`, la espera tras un dato bueno la decide esa función a partir del dato.
    """
    id: str
    obtener: Callable[[], Awaitable[dict]]
    intervalo: float
    intervalo_de: Callable[[dict], float] | None = None


def espera_tras_fallos(fallos: int, intervalo: float) -> float:
    return min(max(intervalo, 60), 5 * 2 ** (fallos - 1))


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _dormir_o_despertar(dormir: Dormir, espera: float, despertador: asyncio.Event | None) -> None:
    """Espera `espera` segundos, o menos si suena el despertador (que se limpia al salir)."""
    if despertador is None:
        await dormir(espera)
        return
    tareas = [asyncio.ensure_future(dormir(espera)), asyncio.ensure_future(despertador.wait())]
    try:
        hechas, _ = await asyncio.wait(tareas, return_when=asyncio.FIRST_COMPLETED)
        for tarea in hechas:
            tarea.result()  # si dormir falla (o lo cancelan), el bucle se entera
    finally:
        for tarea in tareas:
            tarea.cancel()
        await asyncio.gather(*tareas, return_exceptions=True)
        despertador.clear()


async def ejecutar_fuente(espec: Espec, publicar: Publicar, dormir: Dormir = asyncio.sleep,
                          despertador: asyncio.Event | None = None) -> None:
    ultimo: dict | None = None
    ultimo_ok_en: str | None = None
    fallos = 0
    while True:
        try:
            ultimo = await espec.obtener()
            ultimo_ok_en = _ahora()
            fallos = 0
            await publicar(espec.id, {"estado": "ok", "dato": ultimo, "actualizado_en": ultimo_ok_en, "error": None})
            espera = espec.intervalo
        except asyncio.CancelledError:
            raise
        except SinConectar as error:
            # Sin cuenta no hay nada que enseñar; al conectarla, la app reinicia la fuente.
            ultimo = ultimo_ok_en = None
            fallos = 0
            await publicar(espec.id, {"estado": "sin_conectar", "dato": None, "actualizado_en": None,
                                      "error": str(error)})
            espera = max(espec.intervalo, 60)
        except Exception as error:  # cualquier fallo del servicio se enseña en el widget
            fallos += 1
            log.warning("Fuente %s falló (%s): %s", espec.id, fallos, error)
            await publicar(espec.id, {"estado": "error", "dato": ultimo, "actualizado_en": ultimo_ok_en,
                                      "error": str(error)})
            espera = espera_tras_fallos(fallos, espec.intervalo)
        else:
            if espec.intervalo_de:
                try:
                    espera = espec.intervalo_de(ultimo)
                except Exception as error:  # un fallo al calcular la espera no es un fallo del servicio
                    log.warning("Fuente %s: no se pudo calcular la espera: %r", espec.id, error)
        await _dormir_o_despertar(dormir, espera, despertador)


class GestorFuentes:
    """Mantiene una tarea por fuente deseada; arranca las nuevas y cancela las que sobran."""

    def __init__(self, publicar: Publicar, dormir: Dormir = asyncio.sleep):
        self._publicar = publicar
        self._dormir = dormir
        self._tareas: dict[str, asyncio.Task] = {}
        self._despertadores: dict[str, asyncio.Event] = {}

    @property
    def activas(self) -> set[str]:
        return set(self._tareas)

    def sincronizar(self, especs: list[Espec]) -> None:
        deseadas = {e.id: e for e in especs}
        for fid in list(self._tareas):
            if fid not in deseadas:
                self._tareas.pop(fid).cancel()
                self._despertadores.pop(fid, None)
        for fid, espec in deseadas.items():
            if fid not in self._tareas:
                despertador = self._despertadores[fid] = asyncio.Event()
                self._tareas[fid] = asyncio.create_task(
                    ejecutar_fuente(espec, self._publicar, self._dormir, despertador))

    def reiniciar(self, ids) -> None:
        """Vuelve a consultar ya esas fuentes (al conectar una cuenta o tras pulsar ⏭)."""
        for fid in ids:
            if fid in self._despertadores:
                self._despertadores[fid].set()  # despierta la espera sin cortar una consulta en curso

    async def parar(self) -> None:
        tareas = list(self._tareas.values())
        self._tareas.clear()
        self._despertadores.clear()
        for tarea in tareas:
            tarea.cancel()
        await asyncio.gather(*tareas, return_exceptions=True)


Registro = dict[str, Callable[[dict], "Espec | None"]]


def especs_de_layout(layout: dict, registro: Registro) -> tuple[list[Espec], dict[str, str]]:
    """Devuelve las fuentes que pide el layout (sin repetir) y qué fuente usa cada widget.

    `registro["sol"]`, si existe, recibe `layout["tema"]` y su fuente se apunta con la clave "sol".
    """
    especs: dict[str, Espec] = {}
    fuentes: dict[str, str] = {}
    for pantalla in layout["pantallas"]:
        for widget in pantalla["widgets"]:
            crear = registro.get(widget["tipo"])
            try:
                espec = crear(widget) if crear else None
            except Exception as error:  # un widget mal configurado no debe tumbar los demás
                log.warning("No se pudo crear la fuente del widget %s: %r", widget.get("id"), error)
                continue
            if espec:
                especs.setdefault(espec.id, espec)
                fuentes[widget["id"]] = espec.id
    # La fuente del sol no es de ningún widget: sale del tema (modo automático).
    crear_sol = registro.get("sol")
    if crear_sol:
        try:
            espec = crear_sol(layout.get("tema") or {})
        except Exception as error:
            log.warning("No se pudo crear la fuente del sol: %r", error)
            espec = None
        if espec:
            especs.setdefault(espec.id, espec)
            fuentes["sol"] = espec.id
    return list(especs.values()), fuentes
