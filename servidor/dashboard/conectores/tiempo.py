"""Tiempo con Open-Meteo (no necesita clave)."""
from __future__ import annotations

import httpx

from ..fuentes import Espec

URL_PRONOSTICO = "https://api.open-meteo.com/v1/forecast"
URL_GEOCODIFICACION = "https://geocoding-api.open-meteo.com/v1/search"
INTERVALO = 900


async def obtener_tiempo(http: httpx.AsyncClient, lat: float, lon: float) -> dict:
    respuesta = await http.get(URL_PRONOSTICO, params={
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,weather_code,is_day",
        "hourly": "temperature_2m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min",
        "timezone": "auto",
        "forecast_days": 7,
        "forecast_hours": 12,
    })
    respuesta.raise_for_status()
    j = respuesta.json()
    actual, horas, dias = j["current"], j["hourly"], j["daily"]
    return {
        "actual": {"temp": actual["temperature_2m"], "codigo": actual["weather_code"],
                   "es_dia": bool(actual["is_day"])},
        "horas": [{"hora": t[11:16], "temp": temp, "codigo": codigo}
                  for t, temp, codigo in zip(horas["time"], horas["temperature_2m"], horas["weather_code"])],
        "dias": [{"fecha": fecha, "max": maxima, "min": minima, "codigo": codigo}
                 for fecha, codigo, maxima, minima in zip(dias["time"], dias["weather_code"],
                                                          dias["temperature_2m_max"], dias["temperature_2m_min"])],
    }


async def buscar_ciudad(http: httpx.AsyncClient, texto: str) -> list[dict]:
    respuesta = await http.get(URL_GEOCODIFICACION,
                               params={"name": texto, "count": 5, "language": "es", "format": "json"})
    respuesta.raise_for_status()
    return [
        {"nombre": r["name"],
         "region": ", ".join(v for v in (r.get("admin1"), r.get("country")) if v),
         "lat": r["latitude"], "lon": r["longitude"]}
        for r in respuesta.json().get("results", [])
    ]


def espec_tiempo(http: httpx.AsyncClient):
    def crear(widget: dict) -> Espec | None:
        ubicacion = widget["config"].get("ubicacion")
        if not ubicacion:
            return None
        lat, lon = round(ubicacion["lat"], 2), round(ubicacion["lon"], 2)
        return Espec(id=f"tiempo:{lat},{lon}", obtener=lambda: obtener_tiempo(http, lat, lon), intervalo=INTERVALO)
    return crear
