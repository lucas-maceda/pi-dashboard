import asyncio

import pytest

from dashboard.fuentes import (Espec, GestorFuentes, SinConectar, ejecutar_fuente, espera_tras_fallos,
                               especs_de_layout)


def test_espera_tras_fallos():
    assert [espera_tras_fallos(n, 900) for n in (1, 2, 3)] == [5, 10, 20]
    assert espera_tras_fallos(20, 900) == 900
    assert espera_tras_fallos(20, 3) == 60


@pytest.mark.anyio
async def test_error_conserva_el_ultimo_dato_y_su_hora():
    llamadas = 0

    async def obtener():
        nonlocal llamadas
        llamadas += 1
        if llamadas == 1:
            return {"v": 1}
        raise RuntimeError("caído")

    publicados, esperas = [], []

    async def publicar(fid, valor):
        publicados.append((fid, valor))

    async def dormir(segundos):
        esperas.append(segundos)
        if len(esperas) == 3:
            raise asyncio.CancelledError

    with pytest.raises(asyncio.CancelledError):
        await ejecutar_fuente(Espec("f", obtener, 100), publicar, dormir)

    (fid, ok), (_, err), _ = publicados
    assert fid == "f"
    assert ok["estado"] == "ok" and ok["dato"] == {"v": 1} and ok["error"] is None
    assert err["estado"] == "error" and err["dato"] == {"v": 1} and err["error"] == "caído"
    assert err["actualizado_en"] == ok["actualizado_en"]
    assert esperas == [100, 5, 10]


@pytest.mark.anyio
async def test_gestor_arranca_y_para_fuentes():
    publicados = []

    async def publicar(fid, valor):
        publicados.append(fid)

    async def obtener():
        return {}

    gestor = GestorFuentes(publicar)
    gestor.sincronizar([Espec("a", obtener, 999), Espec("b", obtener, 999)])
    await asyncio.sleep(0.01)
    assert gestor.activas == {"a", "b"}
    assert set(publicados) == {"a", "b"}
    gestor.sincronizar([Espec("b", obtener, 999)])
    assert gestor.activas == {"b"}
    await gestor.parar()
    assert gestor.activas == set()


def test_especs_de_layout_agrupa_fuentes_repetidas():
    async def obtener():
        return {}

    registro = {"tiempo": lambda w: Espec(f"tiempo:{w['config']['c']}", obtener, 900) if w["config"] else None}
    layout = {"pantallas": [
        {"id": "p1", "widgets": [
            {"id": "a", "tipo": "tiempo", "config": {"c": "mad"}},
            {"id": "b", "tipo": "reloj", "config": {}},
        ]},
        {"id": "p2", "widgets": [
            {"id": "c", "tipo": "tiempo", "config": {"c": "mad"}},
            {"id": "d", "tipo": "tiempo", "config": {}},
        ]},
    ]}
    especs, fuentes = especs_de_layout(layout, registro)
    assert [e.id for e in especs] == ["tiempo:mad"]
    assert fuentes == {"a": "tiempo:mad", "c": "tiempo:mad"}


def test_especs_de_layout_salta_el_widget_que_falla():
    async def obtener():
        return {}

    def crear(w):
        if w["id"] == "a":
            raise KeyError("lat")
        return Espec("bien", obtener, 900)

    layout = {"pantallas": [{"id": "p1", "widgets": [
        {"id": "a", "tipo": "tiempo", "config": {}},
        {"id": "b", "tipo": "tiempo", "config": {}},
    ]}]}
    especs, fuentes = especs_de_layout(layout, {"tiempo": crear})
    assert [e.id for e in especs] == ["bien"]
    assert fuentes == {"b": "bien"}


@pytest.mark.anyio
async def test_sin_conectar_publica_su_estado_y_espera_al_menos_un_minuto():
    async def obtener():
        raise SinConectar("Conecta la cuenta desde el PC")

    publicados, esperas = [], []

    async def publicar(fid, valor):
        publicados.append(valor)

    async def dormir(segundos):
        esperas.append(segundos)
        raise asyncio.CancelledError

    with pytest.raises(asyncio.CancelledError):
        await ejecutar_fuente(Espec("g", obtener, 3), publicar, dormir)
    assert publicados == [{"estado": "sin_conectar", "dato": None, "actualizado_en": None,
                           "error": "Conecta la cuenta desde el PC"}]
    assert esperas == [60]


@pytest.mark.anyio
async def test_la_espera_puede_depender_del_ultimo_dato():
    async def obtener():
        return {"sonando": True}

    esperas = []

    async def publicar(fid, valor):
        pass

    async def dormir(segundos):
        esperas.append(segundos)
        raise asyncio.CancelledError

    espec = Espec("s", obtener, 15, intervalo_de=lambda d: 3 if d["sonando"] else 15)
    with pytest.raises(asyncio.CancelledError):
        await ejecutar_fuente(espec, publicar, dormir)
    assert esperas == [3]


@pytest.mark.anyio
async def test_reiniciar_vuelve_a_consultar_al_momento():
    llamadas = []

    async def obtener():
        llamadas.append(1)
        return {}

    async def publicar(fid, valor):
        pass

    gestor = GestorFuentes(publicar)
    gestor.sincronizar([Espec("a", obtener, 999), Espec("b", obtener, 999)])
    await asyncio.sleep(0.05)
    assert len(llamadas) == 2
    gestor.reiniciar({"a", "no-existe"})
    await asyncio.sleep(0.05)
    assert len(llamadas) == 3
    assert gestor.activas == {"a", "b"}
    await gestor.parar()


@pytest.mark.anyio
async def test_reiniciar_y_fallar_conserva_el_ultimo_dato_bueno():
    llamadas = []

    async def obtener():
        llamadas.append(1)
        if len(llamadas) > 1:
            raise RuntimeError("caído")
        return {"n": 1}

    publicados = []

    async def publicar(fid, valor):
        publicados.append(valor)

    gestor = GestorFuentes(publicar)
    gestor.sincronizar([Espec("a", obtener, 999)])
    await asyncio.sleep(0.05)
    gestor.reiniciar({"a"})
    await asyncio.sleep(0.05)
    await gestor.parar()
    assert publicados[0]["estado"] == "ok"
    assert publicados[1]["estado"] == "error"
    assert publicados[1]["dato"] == {"n": 1}
    assert publicados[1]["actualizado_en"] == publicados[0]["actualizado_en"]


@pytest.mark.anyio
async def test_si_intervalo_de_falla_se_usa_el_intervalo_normal():
    async def obtener():
        return {}

    publicados, esperas = [], []

    async def publicar(fid, valor):
        publicados.append(valor)

    async def dormir(segundos):
        esperas.append(segundos)
        raise asyncio.CancelledError

    def roto(dato):
        raise KeyError("x")

    with pytest.raises(asyncio.CancelledError):
        await ejecutar_fuente(Espec("s", obtener, 15, intervalo_de=roto), publicar, dormir)
    assert [p["estado"] for p in publicados] == ["ok"]
    assert esperas == [15]


def test_especs_de_layout_anade_la_fuente_del_sol():
    async def obtener():
        return {}

    registro = {"sol": lambda tema: Espec("sol:1,2", obtener, 3600) if tema.get("auto") else None}
    layout = {"pantallas": [{"id": "p1", "widgets": []}], "tema": {"auto": True}}
    especs, fuentes = especs_de_layout(layout, registro)
    assert [e.id for e in especs] == ["sol:1,2"]
    assert fuentes == {"sol": "sol:1,2"}
    sin_auto = {"pantallas": [{"id": "p1", "widgets": []}], "tema": {"auto": False}}
    assert especs_de_layout(sin_auto, registro) == ([], {})
    assert especs_de_layout({"pantallas": [{"id": "p1", "widgets": []}]}, registro) == ([], {})


def test_especs_de_layout_sobrevive_a_un_fallo_del_sol():
    def crear(tema):
        raise KeyError("lat")

    layout = {"pantallas": [{"id": "p1", "widgets": []}], "tema": {"auto": True}}
    assert especs_de_layout(layout, {"sol": crear}) == ([], {})
