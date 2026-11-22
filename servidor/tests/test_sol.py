import httpx
import pytest

from dashboard.conectores.sol import espec_sol, obtener_sol

RESPUESTA = {"daily": {"time": ["2026-11-13", "2026-11-14"],
                       "sunrise": ["2026-11-13T08:01", "2026-11-14T08:02"],
                       "sunset": ["2026-11-13T17:56", "2026-11-14T17:55"]}}


@pytest.mark.anyio
async def test_obtener_sol_da_las_horas_locales():
    capturadas = []

    def manejar(peticion):
        capturadas.append(peticion)
        return httpx.Response(200, json=RESPUESTA)

    async with httpx.AsyncClient(transport=httpx.MockTransport(manejar)) as http:
        dato = await obtener_sol(http, 38.72, -9.14)
    params = capturadas[0].url.params
    assert params["daily"] == "sunrise,sunset" and params["timezone"] == "auto" and params["latitude"] == "38.72"
    assert dato == {"dias": [{"fecha": "2026-11-13", "amanecer": "08:01", "anochecer": "17:56"},
                             {"fecha": "2026-11-14", "amanecer": "08:02", "anochecer": "17:55"}]}


def test_espec_sol_solo_con_auto_y_ubicacion():
    crear = espec_sol(http=None)
    lisboa = {"nombre": "Lisboa", "lat": 38.7223, "lon": -9.13934}
    assert crear({"auto": False, "ubicacion": lisboa}) is None
    assert crear({"auto": True, "ubicacion": None}) is None
    espec = crear({"auto": True, "ubicacion": lisboa})
    assert espec.id == "sol:38.72,-9.14"
    assert espec.intervalo == 6 * 3600
