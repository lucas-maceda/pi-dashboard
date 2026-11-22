"""Uso de IA: lo manda la status line del PC y se guarda en datos/uso.json.

El token (datos/uso_token) es lo único que autoriza al PC a mandar el dato.
"""
from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from pathlib import Path

from .fuentes import Espec, SinConectar
from .layout import guardar as guardar_json

SIN_DATOS = "Aún no ha llegado ningún dato del PC"
VENTANAS = ("sesion", "semana")


def _numero(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _ventana(v, nombre: str) -> dict | None:
    if v is None:
        return None
    if not (isinstance(v, dict) and set(v) == {"usado", "reinicio"}):
        raise ValueError(f"{nombre}: tiene que ser null o llevar usado y reinicio")
    usado, reinicio = v["usado"], v["reinicio"]
    if not (_numero(usado) and 0 <= usado <= 1000):
        raise ValueError(f"{nombre}: usado tiene que ser un número de 0 a 1000")
    if not (isinstance(reinicio, int) and not isinstance(reinicio, bool) and 0 < reinicio < 2 ** 32):
        raise ValueError(f"{nombre}: reinicio tiene que ser un entero de segundos Unix")
    return {"usado": usado, "reinicio": reinicio}


class UsoIA:
    def __init__(self, ruta_datos: Path):
        self._ruta = Path(ruta_datos) / "uso.json"
        self._ruta_token = Path(ruta_datos) / "uso_token"
        self._token: str | None = None

    def token(self) -> str:
        if self._token is None:
            try:
                token = json.loads(self._ruta_token.read_text(encoding="utf-8"))
            except (FileNotFoundError, ValueError):  # otros errores de disco se propagan
                token = None
            if not isinstance(token, str) or not token:
                token = secrets.token_urlsafe(24)
                guardar_json(self._ruta_token, token, modo=0o600)
            self._token = token
        return self._token

    def token_valido(self, recibido: str | None) -> bool:
        if not recibido:
            return False
        return secrets.compare_digest(recibido.encode(), self.token().encode())

    def guardar(self, cuerpo) -> dict:
        if not isinstance(cuerpo, dict) or not all(v in cuerpo for v in VENTANAS):
            raise ValueError("Faltan sesion y semana")
        dato = {v: _ventana(cuerpo[v], v) for v in VENTANAS}
        previo = self.leer() or {}
        for v in VENTANAS:  # dos terminales con datos viejos no deben hacer bajar el uso de la misma ventana
            antes, ahora = previo.get(v), dato[v]
            if (isinstance(antes, dict) and ahora and antes.get("reinicio") == ahora["reinicio"]
                    and _numero(antes.get("usado")) and antes["usado"] > ahora["usado"]):
                dato[v] = {"usado": antes["usado"], "reinicio": antes["reinicio"]}
        dato["recibido"] = datetime.now(timezone.utc).isoformat()
        guardar_json(self._ruta, dato)
        return dato

    def leer(self) -> dict | None:
        try:
            dato = json.loads(self._ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return dato if isinstance(dato, dict) else None

    async def obtener(self) -> dict:
        dato = self.leer()
        if dato is None:
            raise SinConectar(SIN_DATOS)
        return dato


def espec_uso(uso: UsoIA):
    def crear(widget):
        return Espec(id="uso", obtener=uso.obtener, intervalo=3600)
    return crear
