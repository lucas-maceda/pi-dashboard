import json

import httpx
import pytest
from starlette.websockets import WebSocketDisconnect
from fastapi.testclient import TestClient

from dashboard.app import crear_app
from dashboard.credenciales import Credenciales
from dashboard.fuentes import Espec, GestorFuentes


def _recibir_inicio(ws):
    return ws.receive_json(), ws.receive_json()


def test_al_conectar_recibe_layout_y_pomodoro(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        layout, pomodoro = _recibir_inicio(ws)
    assert layout["tipo"] == "layout"
    assert layout["layout"]["pantallas"][0]["id"] == "p1"
    assert layout["fuentes"] == {}
    assert pomodoro["tipo"] == "pomodoro" and pomodoro["fase"] == "foco"


def test_websocket_rechaza_un_origen_ajeno(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente:
        with pytest.raises(WebSocketDisconnect):
            with cliente.websocket_connect("/ws", headers={"origin": "http://malo.example"}) as ws:
                ws.receive_json()


def test_websocket_acepta_el_mismo_origen_o_ninguno(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente:
        with cliente.websocket_connect("/ws", headers={"origin": "http://TestServer"}) as ws:
            assert ws.receive_json()["tipo"] == "layout"
        with cliente.websocket_connect("/ws") as ws:
            assert ws.receive_json()["tipo"] == "layout"


def test_accion_de_layout_se_guarda_y_se_difunde(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws1, \
            cliente.websocket_connect("/ws") as ws2:
        _recibir_inicio(ws1)
        _recibir_inicio(ws2)
        ws1.send_json({"accion": "anadir_pantalla"})
        assert len(ws1.receive_json()["layout"]["pantallas"]) == 2
        assert len(ws2.receive_json()["layout"]["pantallas"]) == 2
    guardado = json.loads((tmp_path / "layout.json").read_text(encoding="utf-8"))
    assert len(guardado["pantallas"]) == 2


def test_accion_no_valida_devuelve_error_solo_al_que_la_pide(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "quitar_pantalla", "pantalla": "p1"})
        assert ws.receive_json() == {"tipo": "error", "mensaje": "Tiene que quedar al menos una pantalla"}
        assert ws.receive_json()["tipo"] == "layout"
        ws.send_json({"accion": "inventada"})
        assert ws.receive_json() == {"tipo": "error", "mensaje": "Petición no válida"}
        assert ws.receive_json()["tipo"] == "layout"
        ws.send_json({"sin": "accion"})
        assert ws.receive_json() == {"tipo": "error", "mensaje": "Petición no válida"}
        assert ws.receive_json()["tipo"] == "layout"


def test_tras_un_error_reenvia_el_layout_para_deshacer_el_movimiento(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "colocar_widgets", "pantalla": "p1",
                      "posiciones": [{"id": "w3", "x": 0, "y": 1, "w": 3, "h": 2}]})
        assert ws.receive_json() == {"tipo": "error", "mensaje": "Hay widgets solapados"}
        layout = ws.receive_json()
    w3 = layout["layout"]["pantallas"][0]["widgets"][2]
    assert (w3["x"], w3["y"]) == (0, 2)


def test_json_no_valido_da_error_interno_y_sigue_conectado(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_text("{esto no es json")
        assert ws.receive_json() == {"tipo": "error", "mensaje": "Error interno"}
        assert ws.receive_json()["tipo"] == "layout"
        ws.send_json({"accion": "anadir_pantalla"})
        assert len(ws.receive_json()["layout"]["pantallas"]) == 2


def test_si_no_se_puede_guardar_el_layout_no_cambia(tmp_path, monkeypatch):
    from dashboard import layout as L

    def guardar_roto(ruta, layout):
        raise OSError("disco lleno")

    app = crear_app(ruta_datos=tmp_path, registro={})
    monkeypatch.setattr(L, "guardar", guardar_roto)
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "anadir_pantalla"})
        assert ws.receive_json() == {"tipo": "error", "mensaje": "Error interno"}
        assert len(ws.receive_json()["layout"]["pantallas"]) == 1
        ws.send_json({"accion": "configurar_pomodoro", "valores": {"foco": 50}})
        assert ws.receive_json() == {"tipo": "error", "mensaje": "Error interno"}
        assert ws.receive_json()["layout"]["pomodoro"]["foco"] == 25
        ws.send_json({"accion": "pomodoro", "orden": "pausar"})
        assert ws.receive_json()["restante"] == 1500
        with cliente.websocket_connect("/ws") as ws2:
            layout, _ = _recibir_inicio(ws2)
    assert len(layout["layout"]["pantallas"]) == 1
    assert not (tmp_path / "layout.json").exists()


def test_al_cambiar_el_layout_se_olvidan_los_datos_de_fuentes_quitadas(tmp_path):
    async def obtener():
        return {"hola": 1}

    registro = {"reloj": lambda w: Espec(f"falsa:{w['id']}", obtener, 999)}
    app = crear_app(ruta_datos=tmp_path, registro=registro)
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        assert ws.receive_json()["fuente"] == "falsa:w1"
        ws.send_json({"accion": "quitar_widget", "widget": "w1"})
        assert ws.receive_json()["fuentes"] == {}
        with cliente.websocket_connect("/ws") as ws2:
            _recibir_inicio(ws2)
            ws2.send_json({"accion": "pomodoro", "orden": "pausar"})
            assert ws2.receive_json()["tipo"] == "pomodoro"


def test_ordenes_y_duraciones_del_pomodoro(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "pomodoro", "orden": "iniciar"})
        assert ws.receive_json()["corriendo"] is True
        ws.send_json({"accion": "pomodoro", "orden": "reiniciar"})
        assert ws.receive_json()["corriendo"] is False
        ws.send_json({"accion": "configurar_pomodoro", "valores": {"foco": 50}})
        assert ws.receive_json()["layout"]["pomodoro"]["foco"] == 50
        assert ws.receive_json()["restante"] == 3000


def test_las_fuentes_del_layout_se_publican(tmp_path):
    async def obtener():
        return {"hola": 1}

    registro = {"reloj": lambda w: Espec(f"falsa:{w['id']}", obtener, 999)}
    app = crear_app(ruta_datos=tmp_path, registro=registro)
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        layout, _ = _recibir_inicio(ws)
        assert layout["fuentes"] == {"w1": "falsa:w1"}
        mensaje = ws.receive_json()
    assert mensaje["tipo"] == "dato" and mensaje["fuente"] == "falsa:w1"
    assert mensaje["estado"] == "ok" and mensaje["dato"] == {"hola": 1}


def test_api_ciudades(tmp_path):
    def manejar(peticion):
        return httpx.Response(200, json={"results": [
            {"name": "Lisboa", "latitude": 38.7, "longitude": -9.14, "country": "Portugal"}]})

    http = httpx.AsyncClient(transport=httpx.MockTransport(manejar))
    app = crear_app(ruta_datos=tmp_path, registro={}, http=http)
    with TestClient(app) as cliente:
        respuesta = cliente.get("/api/ciudades", params={"q": "lisboa"})
    assert respuesta.json() == [{"nombre": "Lisboa", "region": "Portugal", "lat": 38.7, "lon": -9.14}]


def _cred_spotify(tmp_path):
    cred = Credenciales(tmp_path / "credenciales.json")
    cred.fijar_cliente("spotify", "sid")
    cred.guardar_cuenta("spotify", "ana", {"refresh_token": "r"}, unica=True)
    return cred


def _http_spotify(estado_control, llamadas):
    def manejar(p):
        if p.url.host == "accounts.spotify.com":
            return httpx.Response(200, json={"access_token": "a", "expires_in": 3600})
        llamadas.append((p.method, p.url.path))
        return httpx.Response(estado_control)
    return httpx.AsyncClient(transport=httpx.MockTransport(manejar))


def test_el_layout_lleva_las_cuentas_sin_secretos(tmp_path):
    Credenciales(tmp_path / "credenciales.json").guardar_cuenta("google", "a@gmail.com", {"refresh_token": "r1"})
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        layout, _ = _recibir_inicio(ws)
    assert layout["cuentas"] == {"google": ["a@gmail.com"], "spotify": []}
    assert "r1" not in json.dumps(layout)


def test_spotify_sin_cuenta_avisa(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "spotify", "orden": "siguiente"})
        assert ws.receive_json() == {"tipo": "error", "mensaje": "Conecta Spotify desde el PC"}
        assert ws.receive_json()["tipo"] == "layout"


def test_spotify_siguiente_llama_a_la_api(tmp_path):
    _cred_spotify(tmp_path)
    llamadas = []
    app = crear_app(ruta_datos=tmp_path, registro={}, http=_http_spotify(204, llamadas))
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "spotify", "orden": "siguiente"})
        ws.send_json({"accion": "anadir_pantalla"})
        assert ws.receive_json()["tipo"] == "layout"  # el control no contesta nada si va bien
    assert llamadas == [("POST", "/v1/me/player/next")]


def test_spotify_sin_dispositivo_lo_explica(tmp_path):
    _cred_spotify(tmp_path)
    app = crear_app(ruta_datos=tmp_path, registro={}, http=_http_spotify(404, []))
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "spotify", "orden": "reproducir"})
        assert ws.receive_json() == {"tipo": "error", "mensaje": "No hay ningún dispositivo de Spotify activo"}


def test_quitar_una_cuenta_se_difunde_a_los_clientes(tmp_path):
    cred = Credenciales(tmp_path / "credenciales.json")
    cred.fijar_pin("1234")
    cred.guardar_cuenta("google", "a@gmail.com", {"refresh_token": "r1"})
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        sesion = cliente.post("/api/cuentas/entrar", json={"pin": "1234"}).json()["sesion"]
        r = cliente.delete("/api/cuentas/google/a@gmail.com", headers={"X-Sesion": sesion})
        assert r.status_code == 200
        assert ws.receive_json()["cuentas"] == {"google": [], "spotify": []}


def test_api_calendarios(tmp_path):
    cred = Credenciales(tmp_path / "credenciales.json")
    cred.fijar_cliente("google", "cid", "sec")
    cred.guardar_cuenta("google", "a@gmail.com", {"refresh_token": "r1"})

    def manejar(p):
        if p.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "a", "expires_in": 3600})
        return httpx.Response(200, json={"items": [{"id": "c1", "summary": "Casa", "backgroundColor": "#fff"}]})

    app = crear_app(ruta_datos=tmp_path, registro={}, http=httpx.AsyncClient(transport=httpx.MockTransport(manejar)))
    with TestClient(app) as cliente:
        assert cliente.get("/api/calendarios", params={"cuenta": "a@gmail.com"}).json() == [
            {"id": "c1", "nombre": "Casa", "color": "#fff", "principal": False}]
        assert cliente.get("/api/calendarios", params={"cuenta": "otra@gmail.com"}).status_code == 409


def test_spotify_volumen_no_valido_se_explica(tmp_path):
    _cred_spotify(tmp_path)
    app = crear_app(ruta_datos=tmp_path, registro={}, http=_http_spotify(204, []))
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "spotify", "orden": "volumen", "valor": 150})
        assert ws.receive_json() == {"tipo": "error", "mensaje": "El volumen va de 0 a 100"}


def test_api_calendarios_si_google_falla_da_502(tmp_path):
    cred = Credenciales(tmp_path / "credenciales.json")
    cred.fijar_cliente("google", "cid", "sec")
    cred.guardar_cuenta("google", "a@gmail.com", {"refresh_token": "r1"})

    def manejar(p):
        if p.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "a", "expires_in": 3600})
        return httpx.Response(503)

    app = crear_app(ruta_datos=tmp_path, registro={}, http=httpx.AsyncClient(transport=httpx.MockTransport(manejar)))
    with TestClient(app) as cliente:
        assert cliente.get("/api/calendarios", params={"cuenta": "a@gmail.com"}).status_code == 502


def _app_tareas(tmp_path, llamadas, estado_patch=200, respuesta_google=None):
    cred = Credenciales(tmp_path / "credenciales.json")
    cred.fijar_cliente("google", "cid", "sec")
    cred.guardar_cuenta("google", "a@gmail.com", {"refresh_token": "r1"})

    def manejar(p):
        if p.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "a", "expires_in": 3600})
        llamadas.append((p.method, p.url.path))
        if respuesta_google:
            return respuesta_google
        if p.url.path.endswith("/users/@me/lists"):
            return httpx.Response(200, json={"items": [{"id": "L1", "title": "Mis tareas"}]})
        if p.method == "PATCH":
            return httpx.Response(estado_patch, json={})
        return httpx.Response(200, json={"items": [{"id": "t1", "title": "Pan", "position": "0"}]})

    return crear_app(ruta_datos=tmp_path, http=httpx.AsyncClient(transport=httpx.MockTransport(manejar)))


def _poner_widget_tareas(ws):
    ws.send_json({"accion": "anadir_widget", "pantalla": "p1", "tipo": "tareas"})
    widget = ws.receive_json()["layout"]["pantallas"][0]["widgets"][-1]["id"]
    ws.send_json({"accion": "configurar_widget", "widget": widget,
                  "config": {"cuenta": "a@gmail.com", "lista": "L1"}})
    ws.receive_json()
    return widget


def test_api_listas_tareas(tmp_path):
    app = _app_tareas(tmp_path, [])
    with TestClient(app) as cliente:
        assert cliente.get("/api/listas-tareas", params={"cuenta": "a@gmail.com"}).json() == [
            {"id": "L1", "nombre": "Mis tareas"}]
        assert cliente.get("/api/listas-tareas", params={"cuenta": "otra@gmail.com"}).status_code == 409


def test_completar_tarea_usa_la_cuenta_y_lista_del_widget(tmp_path):
    llamadas = []
    app = _app_tareas(tmp_path, llamadas)
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        widget = _poner_widget_tareas(ws)
        ws.send_json({"accion": "completar_tarea", "widget": widget, "tarea": "t1"})
        ws.send_json({"accion": "anadir_pantalla"})
        while (m := ws.receive_json())["tipo"] != "layout" or len(m["layout"]["pantallas"]) != 2:
            assert m["tipo"] != "error", m
    assert ("PATCH", "/tasks/v1/lists/L1/tasks/t1") in llamadas


def test_completar_tarea_si_google_falla_avisa(tmp_path):
    app = _app_tareas(tmp_path, [], estado_patch=503)
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        widget = _poner_widget_tareas(ws)
        ws.send_json({"accion": "completar_tarea", "widget": widget, "tarea": "t1"})
        while (m := ws.receive_json())["tipo"] != "error":
            pass
        assert m["mensaje"] == "No se pudo completar la tarea"


def test_completar_tarea_de_un_widget_que_no_es_de_tareas(tmp_path):
    app = _app_tareas(tmp_path, [])
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "completar_tarea", "widget": "w1", "tarea": "t1"})
        while (m := ws.receive_json())["tipo"] != "error":
            pass
        assert m["mensaje"] == "Ese widget no es de tareas"


def test_api_listas_tareas_api_sin_activar_es_409(tmp_path):
    cuerpo = {"error": {"errors": [{"reason": "accessNotConfigured"}]}}
    app = _app_tareas(tmp_path, [], respuesta_google=httpx.Response(403, json=cuerpo))
    with TestClient(app) as cliente:
        r = cliente.get("/api/listas-tareas", params={"cuenta": "a@gmail.com"})
    assert r.status_code == 409 and "Activa la Google Tasks API" in r.json()["detail"]


def test_api_listas_tareas_sin_permiso_es_409(tmp_path):
    cuerpo = {"error": {"details": [{"reason": "ACCESS_TOKEN_SCOPE_INSUFFICIENT"}]}}
    app = _app_tareas(tmp_path, [], respuesta_google=httpx.Response(403, json=cuerpo))
    with TestClient(app) as cliente:
        r = cliente.get("/api/listas-tareas", params={"cuenta": "a@gmail.com"})
    assert r.status_code == 409 and "Reconecta" in r.json()["detail"]


@pytest.mark.parametrize("estado_patch", [200, 503])
def test_completar_tarea_reinicia_la_fuente_con_exito_y_con_error(tmp_path, monkeypatch, estado_patch):
    reiniciadas = []
    original = GestorFuentes.reiniciar
    monkeypatch.setattr(GestorFuentes, "reiniciar", lambda self, ids: (reiniciadas.append(set(ids)), original(self, ids)))
    app = _app_tareas(tmp_path, [], estado_patch=estado_patch)
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        widget = _poner_widget_tareas(ws)
        reiniciadas.clear()
        ws.send_json({"accion": "completar_tarea", "widget": widget, "tarea": "t1"})
        ws.send_json({"accion": "anadir_pantalla"})
        while (m := ws.receive_json())["tipo"] != "layout" or len(m["layout"]["pantallas"]) != 2:
            pass
    assert {"tareas:a@gmail.com:L1"} in reiniciadas


def test_completar_tarea_sin_lista_pide_elegirla_y_no_reinicia(tmp_path, monkeypatch):
    reiniciadas = []
    monkeypatch.setattr(GestorFuentes, "reiniciar", lambda self, ids: reiniciadas.append(set(ids)))
    app = _app_tareas(tmp_path, [])
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "anadir_widget", "pantalla": "p1", "tipo": "tareas"})
        widget = ws.receive_json()["layout"]["pantallas"][0]["widgets"][-1]["id"]
        reiniciadas.clear()
        ws.send_json({"accion": "completar_tarea", "widget": widget, "tarea": "t1"})
        while (m := ws.receive_json())["tipo"] != "error":
            pass
        assert m["mensaje"] == "Elige una lista en ajustes ⚙"
    assert reiniciadas == []


def _hasta_dato(ws, fuente):
    for _ in range(10):
        mensaje = ws.receive_json()
        if mensaje["tipo"] == "dato" and mensaje["fuente"] == fuente:
            return mensaje
    raise AssertionError("No llegó el dato")


USO = {"sesion": {"usado": 23.5, "reinicio": 1763049600}, "semana": None}


def test_uso_de_uso_exige_token_y_cuerpo_valido(tmp_path):
    app = crear_app(ruta_datos=tmp_path)
    with TestClient(app) as cliente:
        assert cliente.post("/api/uso", json=USO).status_code == 401
        assert cliente.post("/api/uso", json=USO, headers={"X-Token": "malo"}).status_code == 401
        token = cliente.get("/api/cuentas/uso", headers=_sesion(cliente)).json()["token"]
        cabecera = {"X-Token": token}
        assert cliente.post("/api/uso", json={"sesion": {"usado": -1, "reinicio": 5}, "semana": None},
                            headers=cabecera).status_code == 422
        assert cliente.post("/api/uso", json=[1], headers=cabecera).status_code == 422
        assert not (tmp_path / "uso.json").exists()
        assert cliente.post("/api/uso", json=USO, headers=cabecera).json() == {"ok": True}
    assert json.loads((tmp_path / "uso.json").read_text(encoding="utf-8"))["sesion"] == USO["sesion"]


def _sesion(cliente):
    return {"X-Sesion": cliente.post("/api/cuentas/pin", json={"pin": "1234"}).json()["sesion"]}


def test_el_widget_uso_recibe_sin_conectar_y_luego_el_dato(tmp_path):
    app = crear_app(ruta_datos=tmp_path)
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        _recibir_inicio(ws)
        ws.send_json({"accion": "anadir_widget", "pantalla": "p1", "tipo": "uso"})
        assert _hasta_dato(ws, "uso")["estado"] == "sin_conectar"
        token = cliente.get("/api/cuentas/uso", headers=_sesion(cliente)).json()["token"]
        assert cliente.post("/api/uso", json=USO, headers={"X-Token": token}).status_code == 200
        mensaje = _hasta_dato(ws, "uso")
    assert mensaje["estado"] == "ok"
    assert mensaje["dato"]["sesion"] == USO["sesion"] and mensaje["dato"]["semana"] is None
    assert "recibido" in mensaje["dato"]


def test_uso_de_uso_comprueba_el_token_antes_que_el_cuerpo_y_limita_el_tamano(tmp_path):
    app = crear_app(ruta_datos=tmp_path)
    with TestClient(app) as cliente:
        # sin token, aunque el cuerpo sea enorme o no sea JSON: 401
        assert cliente.post("/api/uso", content=b"x" * 10000).status_code == 401
        token = cliente.get("/api/cuentas/uso", headers=_sesion(cliente)).json()["token"]
        cabecera = {"X-Token": token, "Content-Type": "application/json"}
        assert cliente.post("/api/uso", content=b"x" * 10000, headers=cabecera).status_code == 413
        assert cliente.post("/api/uso", content=b"{no es json", headers=cabecera).status_code == 422
        assert cliente.post("/api/uso", content=b"", headers=cabecera).status_code == 422
        assert cliente.post("/api/uso", content=json.dumps(USO).encode(), headers=cabecera).status_code == 200


def test_cambiar_tema_se_guarda_y_se_difunde(tmp_path):
    app = crear_app(ruta_datos=tmp_path, registro={})
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws1, \
            cliente.websocket_connect("/ws") as ws2:
        _recibir_inicio(ws1)
        _recibir_inicio(ws2)
        ws1.send_json({"accion": "cambiar_tema", "valores": {"actual": "fosforo"}})
        assert ws1.receive_json()["layout"]["tema"]["actual"] == "fosforo"
        assert ws2.receive_json()["layout"]["tema"]["actual"] == "fosforo"
        ws1.send_json({"accion": "cambiar_tema", "valores": {"auto": "si"}})
        assert ws1.receive_json() == {"tipo": "error", "mensaje": "Tema no válido"}
    guardado = json.loads((tmp_path / "layout.json").read_text(encoding="utf-8"))
    assert guardado["tema"]["actual"] == "fosforo" and guardado["tema"]["auto"] is False


def test_el_tema_automatico_publica_la_fuente_del_sol(tmp_path):
    async def obtener():
        return {"dias": []}

    registro = {"sol": lambda tema: Espec("sol:1,2", obtener, 3600) if tema.get("auto") else None}
    app = crear_app(ruta_datos=tmp_path, registro=registro)
    with TestClient(app) as cliente, cliente.websocket_connect("/ws") as ws:
        layout, _ = _recibir_inicio(ws)
        assert "sol" not in layout["fuentes"]
        ws.send_json({"accion": "cambiar_tema", "valores": {"auto": True}})
        mensajes = [ws.receive_json() for _ in range(2)]
    layout = next(m for m in mensajes if m["tipo"] == "layout")
    dato = next(m for m in mensajes if m["tipo"] == "dato")
    assert layout["fuentes"] == {"sol": "sol:1,2"}
    assert dato["fuente"] == "sol:1,2" and dato["dato"] == {"dias": []}
