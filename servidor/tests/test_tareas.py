import httpx
import pytest
from falsos import TokensFalsos

from dashboard.conectores.tareas import completar_tarea, espec_tareas, listar_listas, obtener_tareas
from dashboard.fuentes import SinConectar

LISTAS = {"items": [{"id": "L1", "title": "Mis tareas"}, {"id": "L2", "title": "Compra"}]}


def _tarea(id, posicion, **extra):
    return {"id": id, "title": f"T{id}", "position": posicion, **extra}


@pytest.mark.anyio
async def test_listar_listas():
    tokens = TokensFalsos(lambda p: httpx.Response(200, json=LISTAS))
    assert await listar_listas(tokens, "yo") == [{"id": "L1", "nombre": "Mis tareas"},
                                                {"id": "L2", "nombre": "Compra"}]


@pytest.mark.anyio
async def test_ordena_como_google_y_pone_subtareas_tras_su_padre():
    pedidas = []

    def manejar(p):
        pedidas.append(p)
        return httpx.Response(200, json={"items": [
            _tarea("b", "00000000000000000002"),
            _tarea("hija2", "00000000000000000001", parent="a"),
            _tarea("a", "00000000000000000001", notes="nota", due="2026-11-20T00:00:00.000Z"),
            _tarea("hija1", "00000000000000000000", parent="a"),
            _tarea("huerfana", "00000000000000000000", parent="no-esta"),
            {"id": "vacia", "title": "", "position": "00000000000000000003"},
        ]})

    dato = await obtener_tareas(TokensFalsos(manejar), "yo", "L1")
    assert [(t["id"], t["padre"]) for t in dato["tareas"]] == [
        ("huerfana", None), ("a", None), ("hija1", "a"), ("hija2", "a"), ("b", None), ("vacia", None)]
    assert dato["tareas"][-1]["titulo"] == "(sin título)"
    assert dato["tareas"][1] == {"id": "a", "titulo": "Ta", "notas": "nota", "vence": "2026-11-20", "padre": None}
    assert dato["tareas"][0]["notas"] == "" and dato["tareas"][0]["vence"] is None
    params = pedidas[0].url.params
    assert pedidas[0].url.path == "/tasks/v1/lists/L1/tasks"
    assert params["showCompleted"] == "false" and params["showHidden"] == "false"


@pytest.mark.anyio
async def test_pagina_hasta_el_final():
    def manejar(p):
        if p.url.params.get("pageToken") == "sig":
            return httpx.Response(200, json={"items": [_tarea("y", "00000000000000000001")]})
        return httpx.Response(200, json={"items": [_tarea("x", "00000000000000000000")], "nextPageToken": "sig"})

    dato = await obtener_tareas(TokensFalsos(manejar), "yo", "L1")
    assert [t["id"] for t in dato["tareas"]] == ["x", "y"]


@pytest.mark.anyio
async def test_sin_permiso_pide_reconectar():
    cuerpo = {"error": {"code": 403, "status": "PERMISSION_DENIED",
                        "details": [{"reason": "ACCESS_TOKEN_SCOPE_INSUFFICIENT"}]}}
    tokens = TokensFalsos(lambda p: httpx.Response(403, json=cuerpo))
    with pytest.raises(SinConectar, match="Reconecta"):
        await obtener_tareas(tokens, "yo", "L1")


@pytest.mark.anyio
async def test_lista_borrada_lo_dice():
    tokens = TokensFalsos(lambda p: httpx.Response(404))
    with pytest.raises(SinConectar, match="lista ya no existe"):
        await obtener_tareas(tokens, "yo", "L1")


@pytest.mark.anyio
async def test_otro_403_es_un_error_normal():
    tokens = TokensFalsos(lambda p: httpx.Response(403, json={"error": {"status": "RATE_LIMIT_EXCEEDED"}}))
    with pytest.raises(httpx.HTTPStatusError):
        await obtener_tareas(tokens, "yo", "L1")


def test_espec_necesita_cuenta_y_lista():
    crear = espec_tareas(object())
    assert crear({"config": {"cuenta": None, "lista": "L1"}}) is None
    assert crear({"config": {"cuenta": "yo", "lista": None}}) is None
    espec = crear({"config": {"cuenta": "yo", "lista": "L1"}})
    assert espec.id == "tareas:yo:L1" and espec.intervalo == 60


@pytest.mark.anyio
async def test_completar_cierra_tambien_las_subtareas():
    parcheadas = []

    def manejar(p):
        if p.method == "PATCH":
            parcheadas.append((p.url.path, p.content))
            return httpx.Response(200, json={})
        return httpx.Response(200, json={"items": [
            _tarea("a", "00000000000000000000"), _tarea("h", "00000000000000000000", parent="a"),
            _tarea("b", "00000000000000000001")]})

    await completar_tarea(TokensFalsos(manejar), "yo", "L1", "a")
    assert [ruta for ruta, _ in parcheadas] == ["/tasks/v1/lists/L1/tasks/h", "/tasks/v1/lists/L1/tasks/a"]
    assert all(b'"status":"completed"' in cuerpo.replace(b" ", b"") for _, cuerpo in parcheadas)


@pytest.mark.anyio
async def test_completar_si_una_tarea_ya_no_esta_sigue_con_la_siguiente():
    parcheadas = []

    def manejar(p):
        if p.method == "PATCH":
            parcheadas.append(p.url.path)
            return httpx.Response(404 if p.url.path.endswith("/h") else 200, json={})
        return httpx.Response(200, json={"items": [
            _tarea("a", "00000000000000000000"), _tarea("h", "00000000000000000000", parent="a")]})

    await completar_tarea(TokensFalsos(manejar), "yo", "L1", "a")
    assert parcheadas == ["/tasks/v1/lists/L1/tasks/h", "/tasks/v1/lists/L1/tasks/a"]


@pytest.mark.anyio
async def test_completar_con_la_lista_borrada_sigue_avisando():
    with pytest.raises(SinConectar, match="lista ya no existe"):
        await completar_tarea(TokensFalsos(lambda p: httpx.Response(404)), "yo", "L1", "a")


@pytest.mark.anyio
@pytest.mark.parametrize("razon", ["SERVICE_DISABLED", "accessNotConfigured"])
async def test_api_sin_activar_lo_dice(razon):
    tokens = TokensFalsos(lambda p: httpx.Response(403, json={"error": {"errors": [{"reason": razon}]}}))
    with pytest.raises(SinConectar, match="Activa la Google Tasks API"):
        await obtener_tareas(tokens, "yo", "L1")
