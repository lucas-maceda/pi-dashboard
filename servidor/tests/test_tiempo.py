import httpx
import pytest

from dashboard.conectores.tiempo import buscar_ciudad, espec_tiempo, obtener_tiempo

PRONOSTICO = {
    "current": {"temperature_2m": 14.2, "weather_code": 3, "is_day": 1},
    "hourly": {"time": ["2026-11-13T14:00", "2026-11-13T15:00"], "temperature_2m": [14.2, 15.0],
               "weather_code": [3, 61]},
    "daily": {"time": ["2026-11-13"], "weather_code": [61], "temperature_2m_max": [16.1],
              "temperature_2m_min": [8.0]},
}
GEO = {"results": [{"name": "Lisboa", "latitude": 38.7223, "longitude": -9.13934,
                    "admin1": "Lisboa", "country": "Portugal"}]}


def _http(respuesta, capturadas):
    def manejar(peticion):
        capturadas.append(peticion)
        return httpx.Response(200, json=respuesta)
    return httpx.AsyncClient(transport=httpx.MockTransport(manejar))


@pytest.mark.anyio
async def test_obtener_tiempo_normaliza_la_respuesta():
    capturadas = []
    async with _http(PRONOSTICO, capturadas) as http:
        dato = await obtener_tiempo(http, 38.72, -9.14)
    assert capturadas[0].url.params["latitude"] == "38.72"
    assert dato == {
        "actual": {"temp": 14.2, "codigo": 3, "es_dia": True},
        "horas": [{"hora": "14:00", "temp": 14.2, "codigo": 3}, {"hora": "15:00", "temp": 15.0, "codigo": 61}],
        "dias": [{"fecha": "2026-11-13", "max": 16.1, "min": 8.0, "codigo": 61}],
    }


@pytest.mark.anyio
async def test_buscar_ciudad():
    async with _http(GEO, []) as http:
        ciudades = await buscar_ciudad(http, "lisboa")
    assert ciudades == [{"nombre": "Lisboa", "region": "Lisboa, Portugal", "lat": 38.7223, "lon": -9.13934}]


@pytest.mark.anyio
async def test_buscar_ciudad_sin_resultados():
    async with _http({}, []) as http:
        assert await buscar_ciudad(http, "zzzz") == []


def test_espec_tiempo_solo_si_hay_ubicacion():
    crear = espec_tiempo(http=None)
    assert crear({"id": "w", "tipo": "tiempo", "config": {}}) is None
    espec = crear({"id": "w", "tipo": "tiempo",
                   "config": {"ubicacion": {"nombre": "Lisboa", "lat": 38.7223, "lon": -9.13934}}})
    assert espec.id == "tiempo:38.72,-9.14"
    assert espec.intervalo == 900
