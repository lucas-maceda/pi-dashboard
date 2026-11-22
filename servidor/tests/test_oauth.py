import base64
import hashlib
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from dashboard.credenciales import Credenciales
from dashboard.fuentes import SinConectar
from dashboard.oauth import Tokens, pkce, url_autorizacion

VUELTA = "http://127.0.0.1:8000/api/cuentas/vuelta"


def _cred(tmp_path, servicio="google", cuenta="a@gmail.com", secreto="sec"):
    c = Credenciales(tmp_path / "credenciales.json")
    c.fijar_cliente(servicio, "cid", secreto)
    c.guardar_cuenta(servicio, cuenta, {"refresh_token": "r1"})
    return c


def _http(manejar):
    return httpx.AsyncClient(transport=httpx.MockTransport(manejar))


def test_pkce():
    verificador, reto = pkce()
    assert 43 <= len(verificador) <= 128
    assert reto == base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()


def test_url_de_google_pide_renovacion_y_permisos_minimos():
    q = parse_qs(urlparse(url_autorizacion("google", "cid", VUELTA, "st", "reto")).query)
    assert q["client_id"] == ["cid"] and q["redirect_uri"] == [VUELTA] and q["state"] == ["st"]
    assert q["code_challenge"] == ["reto"] and q["code_challenge_method"] == ["S256"]
    assert q["access_type"] == ["offline"] and q["prompt"] == ["consent"]
    assert set(q["scope"][0].split()) == {"https://www.googleapis.com/auth/gmail.metadata",
                                          "https://www.googleapis.com/auth/calendar.readonly",
                                          "https://www.googleapis.com/auth/tasks"}


def test_url_de_spotify():
    url = url_autorizacion("spotify", "sid", VUELTA, "st", "reto")
    assert url.startswith("https://accounts.spotify.com/authorize?")
    assert "user-modify-playback-state" in parse_qs(urlparse(url).query)["scope"][0]


@pytest.mark.anyio
async def test_renueva_el_token_y_lo_reutiliza_hasta_que_caduca(tmp_path):
    cuerpos = []

    def manejar(p):
        if p.url.host == "oauth2.googleapis.com":
            cuerpos.append(parse_qs(p.content.decode()))
            return httpx.Response(200, json={"access_token": "a1", "expires_in": 3600})
        assert p.headers["Authorization"] == "Bearer a1"
        return httpx.Response(200, json={"ok": True})

    ahora = [1000.0]
    async with _http(manejar) as http:
        tokens = Tokens(http, _cred(tmp_path), reloj=lambda: ahora[0])
        r = await tokens.pedir("google", "a@gmail.com", "GET", "https://gmail.googleapis.com/x")
        assert r.json() == {"ok": True}
        await tokens.pedir("google", "a@gmail.com", "GET", "https://gmail.googleapis.com/x")
        assert len(cuerpos) == 1
        ahora[0] += 3600
        await tokens.pedir("google", "a@gmail.com", "GET", "https://gmail.googleapis.com/x")
    assert len(cuerpos) == 2
    assert cuerpos[0] == {"grant_type": ["refresh_token"], "refresh_token": ["r1"],
                          "client_id": ["cid"], "client_secret": ["sec"]}


@pytest.mark.anyio
async def test_guarda_el_token_de_renovacion_nuevo(tmp_path):
    def manejar(p):
        assert "client_secret" not in parse_qs(p.content.decode())
        return httpx.Response(200, json={"access_token": "a1", "refresh_token": "r2", "expires_in": 3600})

    async with _http(manejar) as http:
        tokens = Tokens(http, _cred(tmp_path, "spotify", "ana", secreto=None))
        assert await tokens.acceso("spotify", "ana") == "a1"
    assert Credenciales(tmp_path / "credenciales.json").cuenta("spotify", "ana") == {"refresh_token": "r2"}


@pytest.mark.anyio
async def test_un_401_renueva_y_reintenta_una_vez(tmp_path):
    emitidos = iter(["a1", "a2"])
    vistos = []

    def manejar(p):
        if p.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": next(emitidos), "expires_in": 3600})
        vistos.append(p.headers["Authorization"])
        return httpx.Response(401 if len(vistos) == 1 else 200, json={})

    async with _http(manejar) as http:
        await Tokens(http, _cred(tmp_path)).pedir("google", "a@gmail.com", "GET", "https://gmail.googleapis.com/x")
    assert vistos == ["Bearer a1", "Bearer a2"]


@pytest.mark.anyio
async def test_sin_cuenta_o_con_renovacion_rechazada_es_sin_conectar(tmp_path):
    async with _http(lambda p: httpx.Response(400, json={"error": "invalid_grant"})) as http:
        tokens = Tokens(http, _cred(tmp_path))
        with pytest.raises(SinConectar):
            await tokens.acceso("google", "otra@gmail.com")
        with pytest.raises(SinConectar, match="invalid_grant"):
            await tokens.acceso("google", "a@gmail.com")


def test_cuenta_unica(tmp_path):
    c = Credenciales(tmp_path / "credenciales.json")
    tokens = Tokens(None, c)
    with pytest.raises(SinConectar):
        tokens.cuenta_unica("spotify")
    c.guardar_cuenta("spotify", "ana", {"refresh_token": "r"}, unica=True)
    assert tokens.cuenta_unica("spotify") == "ana"


@pytest.mark.anyio
async def test_cuenta_quitada_durante_la_renovacion_no_vuelve(tmp_path):
    cred = _cred(tmp_path)

    def manejar(p):
        cred.quitar_cuenta("google", "a@gmail.com")
        return httpx.Response(200, json={"access_token": "a1", "refresh_token": "r2", "expires_in": 3600})

    async with _http(manejar) as http:
        tokens = Tokens(http, cred)
        with pytest.raises(SinConectar):
            await tokens.acceso("google", "a@gmail.com")
        assert cred.cuenta("google", "a@gmail.com") is None
        assert ("google", "a@gmail.com") not in tokens._cache
