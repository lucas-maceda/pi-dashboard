from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
import pytest
from falsos import TokensFalsos

from dashboard.conectores.calendario import espec_calendario, listar_calendarios, obtener_calendario

ZONA = ZoneInfo("Europe/Berlin")

CALENDARIOS = {"items": [
    {"id": "yo@gmail.com", "summary": "yo@gmail.com", "backgroundColor": "#4986e7", "primary": True},
    {"id": "fam", "summary": "Familia", "summaryOverride": "Casa", "backgroundColor": "#f83a22"},
]}


def _local(texto):
    return datetime.fromisoformat(texto.replace("Z", "+00:00")).astimezone(ZONA).isoformat(timespec="minutes")


def _manejador(pedidas):
    def manejar(p):
        if p.url.path.endswith("/calendarList"):
            return httpx.Response(200, json=CALENDARIOS)
        pedidas.append(p)
        if "/calendars/fam/" in p.url.path:
            return httpx.Response(200, json={"items": [
                {"summary": "Cumple", "start": {"date": "2026-11-14"}, "end": {"date": "2026-11-15"}},
                {"status": "cancelled", "summary": "No", "start": {"date": "2026-11-14"}, "end": {"date": "2026-11-15"}},
            ]})
        return httpx.Response(200, json={"items": [
            {"summary": "Dentista", "start": {"dateTime": "2026-11-14T09:00:00Z"},
             "end": {"dateTime": "2026-11-14T10:00:00Z"}},
            {"start": {"dateTime": "2026-11-13T18:00:00+01:00"}, "end": {"dateTime": "2026-11-13T19:00:00+01:00"}},
        ]})
    return manejar


@pytest.mark.anyio
async def test_listar_calendarios():
    tokens = TokensFalsos(_manejador([]))
    assert await listar_calendarios(tokens, "yo@gmail.com") == [
        {"id": "yo@gmail.com", "nombre": "yo@gmail.com", "color": "#4986e7", "principal": True},
        {"id": "fam", "nombre": "Casa", "color": "#f83a22", "principal": False},
    ]


@pytest.mark.anyio
async def test_junta_calendarios_ordena_y_pasa_a_hora_local():
    # Las horas se pasan a la zona pedida (en producción, la del sistema).
    pedidas = []
    ahora = datetime(2026, 11, 13, 12, 0, tzinfo=ZONA)
    dato = await obtener_calendario(TokensFalsos(_manejador(pedidas)), "yo@gmail.com", ["yo@gmail.com", "fam"],
                                    ahora, ZONA)
    assert dato == {"eventos": [
        {"titulo": "(sin título)", "inicio": _local("2026-11-13T18:00:00+01:00"),
         "fin": _local("2026-11-13T19:00:00+01:00"), "todo_el_dia": False, "color": "#4986e7"},
        {"titulo": "Cumple", "inicio": "2026-11-14", "fin": "2026-11-15", "todo_el_dia": True, "color": "#f83a22"},
        {"titulo": "Dentista", "inicio": _local("2026-11-14T09:00:00Z"), "fin": _local("2026-11-14T10:00:00Z"),
         "todo_el_dia": False, "color": "#4986e7"},
    ]}
    params = pedidas[0].url.params
    assert params["timeMin"] == "2026-11-13T00:00:00+01:00"
    assert params["timeMax"] == "2026-11-21T00:00:00+01:00"
    assert params["singleEvents"] == "true" and params["orderBy"] == "startTime"


@pytest.mark.anyio
async def test_ventana_con_cambio_de_hora_y_eventos_sin_inicio():
    pedidas = []

    def manejar(p):
        if p.url.path.endswith("/calendarList"):
            return httpx.Response(200, json=CALENDARIOS)
        pedidas.append(p)
        return httpx.Response(200, json={"items": [
            {"summary": "Roto", "start": {}, "end": {"dateTime": "2026-10-28T10:00:00Z"}},
            {"summary": "Sin fin", "start": {"dateTime": "2026-10-28T09:00:00Z"}},
            {"summary": "Bien", "start": {"dateTime": "2026-10-28T09:00:00Z"}, "end": {"dateTime": "2026-10-28T10:00:00Z"}},
        ]})

    ahora = datetime(2026, 10, 25, 12, 0, tzinfo=ZONA)  # el 25-10-2026 cambia la hora (CEST a CET)
    dato = await obtener_calendario(TokensFalsos(manejar), "yo@gmail.com", [], ahora, ZONA)
    assert [e["titulo"] for e in dato["eventos"]] == ["Bien"]
    assert pedidas[0].url.params["timeMin"] == "2026-10-25T00:00:00+02:00"
    assert pedidas[0].url.params["timeMax"] == "2026-11-02T00:00:00+01:00"


@pytest.mark.anyio
async def test_un_calendario_que_da_403_o_404_se_salta():
    def manejar(p):
        if p.url.path.endswith("/calendarList"):
            return httpx.Response(200, json=CALENDARIOS)
        if "/calendars/fam/" in p.url.path:
            return httpx.Response(404)
        return httpx.Response(200, json={"items": [
            {"summary": "Dentista", "start": {"date": "2026-11-14"}, "end": {"date": "2026-11-15"}}]})

    dato = await obtener_calendario(TokensFalsos(manejar), "yo@gmail.com", ["fam", "yo@gmail.com"],
                                    datetime(2026, 11, 13, 12, 0, tzinfo=ZONA), ZONA)
    assert [e["titulo"] for e in dato["eventos"]] == ["Dentista"]


@pytest.mark.anyio
async def test_sin_calendarios_elegidos_usa_el_principal():
    pedidas = []
    await obtener_calendario(TokensFalsos(_manejador(pedidas)), "yo@gmail.com", [])
    assert len(pedidas) == 1
    assert "/calendars/yo" in pedidas[0].url.path


def test_espec_calendario():
    crear = espec_calendario(tokens=None)
    assert crear({"id": "w", "tipo": "calendario", "config": {"cuenta": None, "calendarios": []}}) is None
    espec = crear({"id": "w", "tipo": "calendario", "config": {"cuenta": "yo@gmail.com", "calendarios": ["z", "a"]}})
    assert espec.id == "calendario:yo@gmail.com:a,z" and espec.intervalo == 300
    espec = crear({"id": "w", "tipo": "calendario", "config": {"cuenta": "yo@gmail.com", "calendarios": []}})
    assert espec.id == "calendario:yo@gmail.com:principal"
