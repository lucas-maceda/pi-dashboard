from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from dashboard.credenciales import Credenciales
from dashboard.cuentas import crear_rutas_cuentas
from dashboard.oauth import Tokens

VUELTA = "http://127.0.0.1:8000/api/cuentas/vuelta"


def manejar_apis(p):
    if p.url.host == "oauth2.googleapis.com":
        datos = parse_qs(p.content.decode())
        assert datos["grant_type"] == ["authorization_code"] and datos["code"] == ["codigo"]
        assert datos["redirect_uri"] == [VUELTA] and datos["client_secret"] == ["sec"]
        assert datos["code_verifier"]
        return httpx.Response(200, json={"access_token": "a1", "refresh_token": "r1", "expires_in": 3600})
    if p.url.path == "/gmail/v1/users/me/profile":
        return httpx.Response(200, json={"emailAddress": "a@gmail.com"})
    if p.url.host == "accounts.spotify.com":
        return httpx.Response(200, json={"access_token": "s1", "refresh_token": "sr1", "expires_in": 3600})
    if p.url.path == "/v1/me":
        return httpx.Response(200, json={"id": "ana", "display_name": "Ana"})
    return httpx.Response(404)


@pytest.fixture
def montaje(tmp_path):
    cambios = []

    async def al_cambiar(servicio):
        cambios.append(servicio)

    cred = Credenciales(tmp_path / "credenciales.json")
    tokens = Tokens(httpx.AsyncClient(transport=httpx.MockTransport(manejar_apis)), cred)
    ahora = [0.0]
    app = FastAPI()
    app.include_router(crear_rutas_cuentas(cred, tokens, VUELTA, al_cambiar, reloj=lambda: ahora[0]),
                       prefix="/api/cuentas")
    with TestClient(app) as cliente:
        yield cliente, cred, cambios, ahora


def _crear_pin(cliente):
    return {"X-Sesion": cliente.post("/api/cuentas/pin", json={"pin": "1234"}).json()["sesion"]}


def _estado_de(url):
    return parse_qs(urlparse(url).query)["state"][0]


def test_crear_pin_entrar_y_cambiarlo(montaje):
    cliente, *_ = montaje
    assert cliente.get("/api/cuentas/estado").json() == {"hay_pin": False}
    assert cliente.post("/api/cuentas/pin", json={"pin": "12"}).status_code == 400
    cabecera = _crear_pin(cliente)
    assert cliente.get("/api/cuentas/estado").json() == {"hay_pin": True}
    assert cliente.get("/api/cuentas").status_code == 401
    assert cliente.get("/api/cuentas", headers=cabecera).json()["vuelta"] == VUELTA
    assert cliente.post("/api/cuentas/entrar", json={"pin": "1234"}).status_code == 200
    assert cliente.post("/api/cuentas/pin", json={"pin": "5678"}).status_code == 403
    assert cliente.post("/api/cuentas/pin", json={"pin": "5678", "pin_actual": "1234"}).status_code == 200
    assert cliente.post("/api/cuentas/entrar", json={"pin": "5678"}).status_code == 200


def test_bloqueo_tras_cinco_fallos_y_la_sesion_caduca(montaje):
    cliente, _, _, ahora = montaje
    _crear_pin(cliente)
    for _ in range(5):
        assert cliente.post("/api/cuentas/entrar", json={"pin": "0000"}).status_code == 403
    assert cliente.post("/api/cuentas/entrar", json={"pin": "1234"}).status_code == 429
    ahora[0] += 61
    respuesta = cliente.post("/api/cuentas/entrar", json={"pin": "1234"})
    assert respuesta.status_code == 200
    cabecera = {"X-Sesion": respuesta.json()["sesion"]}
    ahora[0] += 31 * 60
    assert cliente.get("/api/cuentas", headers=cabecera).status_code == 401


def test_el_bloqueo_se_duplica_y_se_reinicia_con_el_pin_bueno(montaje):
    cliente, _, _, ahora = montaje
    _crear_pin(cliente)
    for espera in (60, 120, 240):
        for _ in range(5):
            assert cliente.post("/api/cuentas/entrar", json={"pin": "0000"}).status_code == 403
        ahora[0] += espera - 1
        assert cliente.post("/api/cuentas/entrar", json={"pin": "1234"}).status_code == 429
        ahora[0] += 2
    assert cliente.post("/api/cuentas/entrar", json={"pin": "1234"}).status_code == 200
    for _ in range(5):
        assert cliente.post("/api/cuentas/entrar", json={"pin": "0000"}).status_code == 403
    ahora[0] += 61
    assert cliente.post("/api/cuentas/entrar", json={"pin": "1234"}).status_code == 200


def test_conectar_google_de_principio_a_fin(montaje):
    cliente, cred, cambios, _ = montaje
    cabecera = _crear_pin(cliente)
    assert cliente.post("/api/cuentas/google/conectar", headers=cabecera).status_code == 400
    r = cliente.put("/api/cuentas/clientes", headers=cabecera,
                    json={"servicio": "google", "id": "cid", "secreto": "sec"})
    assert r.json()["clientes"]["google"] == {"id": "cid", "con_secreto": True}
    url = cliente.post("/api/cuentas/google/conectar", headers=cabecera).json()["url"]
    assert url.startswith("https://accounts.google.com/")
    estado = _estado_de(url)
    respuesta = cliente.get("/api/cuentas/vuelta", params={"code": "codigo", "state": estado})
    assert respuesta.status_code == 200 and "a@gmail.com" in respuesta.text
    assert cred.cuenta("google", "a@gmail.com") == {"refresh_token": "r1"}
    assert cambios == ["google"]
    # El state es de un solo uso.
    assert cliente.get("/api/cuentas/vuelta", params={"code": "codigo", "state": estado}).status_code == 400
    r = cliente.delete("/api/cuentas/google/a@gmail.com", headers=cabecera)
    assert r.json()["cuentas"]["google"] == []
    assert cambios == ["google", "google"]
    assert cliente.delete("/api/cuentas/google/a@gmail.com", headers=cabecera).status_code == 404


def test_conectar_spotify_pegando_la_url_de_vuelta(montaje):
    cliente, cred, cambios, _ = montaje
    cabecera = _crear_pin(cliente)
    cliente.put("/api/cuentas/clientes", headers=cabecera, json={"servicio": "spotify", "id": "sid"})
    estado = _estado_de(cliente.post("/api/cuentas/spotify/conectar", headers=cabecera).json()["url"])
    r = cliente.post("/api/cuentas/vuelta", headers=cabecera,
                     json={"url": f"{VUELTA}?code=codigo&state={estado}"})
    assert r.status_code == 200 and r.json()["cuenta"] == "ana"
    assert cred.cuenta("spotify", "ana") == {"refresh_token": "sr1", "nombre": "Ana"}
    assert cambios == ["spotify"]


def test_vuelta_con_error_o_state_desconocido_o_caducado(montaje):
    cliente, _, _, ahora = montaje
    r = cliente.get("/api/cuentas/vuelta", params={"error": "access_denied"})
    assert r.status_code == 400 and "access_denied" in r.text
    assert cliente.get("/api/cuentas/vuelta", params={"code": "x", "state": "inventado"}).status_code == 400
    cabecera = _crear_pin(cliente)
    cliente.put("/api/cuentas/clientes", headers=cabecera, json={"servicio": "spotify", "id": "sid"})
    estado = _estado_de(cliente.post("/api/cuentas/spotify/conectar", headers=cabecera).json()["url"])
    ahora[0] += 601
    r = cliente.get("/api/cuentas/vuelta", params={"code": "codigo", "state": estado})
    assert r.status_code == 400 and "caducado" in r.text


def test_pins_erroneos_en_paralelo_no_pasan_de_cinco(montaje):
    from concurrent.futures import ThreadPoolExecutor
    cliente, *_ = montaje
    _crear_pin(cliente)
    with ThreadPoolExecutor(10) as pool:
        codigos = list(pool.map(lambda _: cliente.post("/api/cuentas/entrar", json={"pin": "0000"}).status_code,
                                range(30)))
    assert codigos.count(403) == 5 and codigos.count(429) == 25


def test_url_pegada_mal_formada_es_400(montaje):
    cliente, *_ = montaje
    cabecera = _crear_pin(cliente)
    r = cliente.post("/api/cuentas/vuelta", headers=cabecera, json={"url": "http://[x?code=1"})
    assert r.status_code == 400 and "no es válida" in r.json()["detail"]


def test_cambiar_el_pin_cierra_las_otras_sesiones(montaje):
    cliente, *_ = montaje
    vieja = _crear_pin(cliente)
    r = cliente.post("/api/cuentas/pin", json={"pin": "5678", "pin_actual": "1234"})
    assert cliente.get("/api/cuentas", headers=vieja).status_code == 401
    assert cliente.get("/api/cuentas", headers={"X-Sesion": r.json()["sesion"]}).status_code == 200


def test_google_con_permisos_incompletos_no_se_guarda(tmp_path):
    def apis(p):
        if p.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "a", "refresh_token": "r", "expires_in": 3600,
                                             "scope": "https://www.googleapis.com/auth/gmail.metadata"})
        return httpx.Response(200, json={"emailAddress": "a@gmail.com"})

    cred = Credenciales(tmp_path / "credenciales.json")
    tokens = Tokens(httpx.AsyncClient(transport=httpx.MockTransport(apis)), cred)

    async def nada(_):
        pass

    app = FastAPI()
    app.include_router(crear_rutas_cuentas(cred, tokens, VUELTA, nada), prefix="/api/cuentas")
    with TestClient(app) as cliente:
        cabecera = _crear_pin(cliente)
        cliente.put("/api/cuentas/clientes", headers=cabecera, json={"servicio": "google", "id": "c", "secreto": "s"})
        estado = _estado_de(cliente.post("/api/cuentas/google/conectar", headers=cabecera).json()["url"])
        r = cliente.get("/api/cuentas/vuelta", params={"code": "x", "state": estado})
    assert r.status_code == 400 and "Faltan permisos" in r.text
    assert cred.cuenta("google", "a@gmail.com") is None


def test_google_sin_el_permiso_opcional_de_tareas_se_guarda(tmp_path):
    def apis(p):
        if p.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={
                "access_token": "a", "refresh_token": "r", "expires_in": 3600,
                "scope": "https://www.googleapis.com/auth/gmail.metadata "
                         "https://www.googleapis.com/auth/calendar.readonly"})
        return httpx.Response(200, json={"emailAddress": "a@gmail.com"})

    cred = Credenciales(tmp_path / "credenciales.json")
    tokens = Tokens(httpx.AsyncClient(transport=httpx.MockTransport(apis)), cred)

    async def nada(_):
        pass

    app = FastAPI()
    app.include_router(crear_rutas_cuentas(cred, tokens, VUELTA, nada), prefix="/api/cuentas")
    with TestClient(app) as cliente:
        cabecera = _crear_pin(cliente)
        cliente.put("/api/cuentas/clientes", headers=cabecera, json={"servicio": "google", "id": "c", "secreto": "s"})
        estado = _estado_de(cliente.post("/api/cuentas/google/conectar", headers=cabecera).json()["url"])
        r = cliente.get("/api/cuentas/vuelta", params={"code": "x", "state": estado})
    assert r.status_code == 200
    assert cred.cuenta("google", "a@gmail.com") is not None


def test_ruta_de_uso_es_privada_y_da_el_token(tmp_path):
    from dashboard.uso import UsoIA
    uso = UsoIA(tmp_path)
    cred = Credenciales(tmp_path / "credenciales.json")
    tokens = Tokens(httpx.AsyncClient(transport=httpx.MockTransport(manejar_apis)), cred)
    app = FastAPI()

    async def nada(servicio):
        pass

    app.include_router(crear_rutas_cuentas(cred, tokens, VUELTA, nada, uso=uso), prefix="/api/cuentas")
    with TestClient(app) as cliente:
        assert cliente.get("/api/cuentas/uso").status_code == 401
        cabecera = _crear_pin(cliente)
        assert cliente.get("/api/cuentas/uso", headers=cabecera).json() == {"token": uso.token()}


def test_ruta_de_uso_sin_uso_da_404(montaje):
    cliente, *_ = montaje
    assert cliente.get("/api/cuentas/uso", headers=_crear_pin(cliente)).status_code == 404
