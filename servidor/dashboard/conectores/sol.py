"""Amanecer y anochecer con Open-Meteo, para el cambio automático de tema."""
from __future__ import annotations

import httpx

from ..fuentes import Espec
from .tiempo import URL_PRONOSTICO

INTERVALO = 6 * 3600


async def obtener_sol(http: httpx.AsyncClient, lat: float, lon: float) -> dict:
    respuesta = await http.get(URL_PRONOSTICO, params={
        "latitude": lat,
        "longitude": lon,
        "daily": "sunrise,sunset",
        "timezone": "auto",
        "forecast_days": 2,
    })
    respuesta.raise_for_status()
    dias = respuesta.json()["daily"]
    return {"dias": [{"fecha": fecha, "amanecer": amanecer[11:16], "anochecer": anochecer[11:16]}
                     for fecha, amanecer, anochecer in zip(dias["time"], dias["sunrise"], dias["sunset"])]}


def espec_sol(http: httpx.AsyncClient):
    """Recibe `layout["tema"]` (no un widget): solo hay fuente con el modo automático y una ciudad."""
    def crear(tema: dict) -> Espec | None:
        ubicacion = tema.get("ubicacion")
        if not tema.get("auto") or not ubicacion:
            return None
        lat, lon = round(ubicacion["lat"], 2), round(ubicacion["lon"], 2)
        return Espec(id=f"sol:{lat},{lon}", obtener=lambda: obtener_sol(http, lat, lon), intervalo=INTERVALO)
    return crear
