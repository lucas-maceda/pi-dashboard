from io import BytesIO

import httpx
import pytest
from falsos import TokensFalsos
from PIL import Image

from dashboard.conectores.spotify import controlar, espec_spotify, obtener_spotify

SONANDO = {
    "is_playing": True, "progress_ms": 30000,
    "device": {"name": "PC", "volume_percent": 60, "supports_volume": True},
    "item": {"name": "Canción", "duration_ms": 200000, "artists": [{"name": "A"}, {"name": "B"}],
             "album": {"images": [{"url": "https://i.scdn.co/640"}, {"url": "https://i.scdn.co/300"},
                                  {"url": "https://i.scdn.co/64"}]}},
}


def _png(color):
    buf = BytesIO()
    Image.new("RGB", (4, 4), color).save(buf, "PNG")
    return buf.getvalue()


def _manejador(reproductor, imagenes):
    def manejar(p):
        if p.url.host == "i.scdn.co":
            imagenes.append(str(p.url))
            return httpx.Response(200, content=_png((200, 10, 20)))
        assert p.url.params["additional_types"] == "episode"
        return httpx.Response(200, json=reproductor) if reproductor else httpx.Response(204)
    return manejar


@pytest.mark.anyio
async def test_normaliza_y_saca_el_color_de_la_caratula_pequena():
    imagenes, cache = [], {}
    tokens = TokensFalsos(_manejador(SONANDO, imagenes))
    dato = await obtener_spotify(tokens, cache)
    assert dato == {"activo": True, "sonando": True, "titulo": "Canción", "artista": "A, B",
                    "caratula": "https://i.scdn.co/640", "progreso_ms": 30000, "duracion_ms": 200000,
                    "volumen": 60, "dispositivo": "PC", "permite_volumen": True, "color": "#c80a14"}
    assert imagenes == ["https://i.scdn.co/64"]
    await obtener_spotify(tokens, cache)
    assert imagenes == ["https://i.scdn.co/64"]  # el color se guarda por URL


@pytest.mark.anyio
async def test_sin_dispositivo_activo():
    assert await obtener_spotify(TokensFalsos(_manejador(None, [])), {}) == {"activo": False}


@pytest.mark.anyio
async def test_si_la_caratula_falla_no_hay_color():
    def manejar(p):
        if p.url.host == "i.scdn.co":
            return httpx.Response(404)
        return httpx.Response(200, json=SONANDO)

    cache = {}
    assert (await obtener_spotify(TokensFalsos(manejar), cache))["color"] is None
    assert cache == {}  # un fallo no se guarda: se reintenta


@pytest.mark.anyio
async def test_caratula_demasiado_grande_no_da_color():
    from dashboard.conectores.spotify import color_medio

    buf = BytesIO()
    Image.new("RGB", (1001, 1000), (1, 2, 3)).save(buf, "PNG")
    for cuerpo in (buf.getvalue(), b"x" * 2_000_001):
        tokens = TokensFalsos(lambda p, c=cuerpo: httpx.Response(200, content=c))
        cache = {}
        assert await color_medio(tokens.http, "https://i.scdn.co/64", cache) is None
        assert cache == {}


@pytest.mark.anyio
async def test_controles():
    llamadas = []

    def manejar(p):
        llamadas.append((p.method, p.url.path, dict(p.url.params)))
        return httpx.Response(204)

    tokens = TokensFalsos(manejar)
    await controlar(tokens, "siguiente")
    await controlar(tokens, "pausar")
    await controlar(tokens, "volumen", 30)
    assert llamadas == [("POST", "/v1/me/player/next", {}), ("PUT", "/v1/me/player/pause", {}),
                        ("PUT", "/v1/me/player/volume", {"volume_percent": "30"})]
    with pytest.raises(ValueError):
        await controlar(tokens, "volumen", 150)
    for malo in (True, "30", None, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            await controlar(tokens, "volumen", malo)
    with pytest.raises(ValueError):
        await controlar(tokens, "inventada")


def test_espec_spotify_consulta_mas_a_menudo_si_suena():
    espec = espec_spotify(tokens=None)({"id": "w", "tipo": "spotify", "config": {}})
    assert espec.id == "spotify"
    assert espec.intervalo_de({"sonando": True}) == 3
    assert espec.intervalo_de({"activo": False}) == 15
