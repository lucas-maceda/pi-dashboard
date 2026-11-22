import importlib.util
import io
import json
from pathlib import Path
from urllib.error import URLError

import pytest

RUTA = Path(__file__).resolve().parents[2] / "pc" / "statusline.py"
spec = importlib.util.spec_from_file_location("statusline", RUTA)
sl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sl)

# 2025-11-13 18:00:00 UTC
T = 1763056800
DATOS = {"rate_limits": {"five_hour": {"used_percentage": 23.5, "resets_at": T},
                         "seven_day": {"used_percentage": 41.2, "resets_at": T + 86400}}}


@pytest.fixture(autouse=True)
def entorno(tmp_path, monkeypatch):
    monkeypatch.setenv("DASHBOARD_USO_CONFIG", str(tmp_path / "config.json"))
    monkeypatch.setenv("DASHBOARD_USO_ULTIMO", str(tmp_path / "ultimo.json"))
    monkeypatch.setenv("DASHBOARD_USO_FALLO", str(tmp_path / "fallo"))
    return tmp_path


def _config(tmp_path, **valores):
    (tmp_path / "config.json").write_text(json.dumps(valores), encoding="utf-8")


class Falso:
    def __init__(self, error=None):
        self.llamadas, self.error = [], error

    def __call__(self, peticion, timeout=None):
        if self.error:
            raise self.error
        self.llamadas.append((peticion, timeout))
        return io.BytesIO(b"{}")


def test_ventanas():
    assert sl.ventanas(DATOS) == {"sesion": {"usado": 23.5, "reinicio": T},
                                  "semana": {"usado": 41.2, "reinicio": T + 86400}}
    assert sl.ventanas({}) == {"sesion": None, "semana": None}
    assert sl.ventanas({"rate_limits": None}) == {"sesion": None, "semana": None}
    solo = {"rate_limits": {"five_hour": {"used_percentage": 5, "resets_at": float(T)}}}
    assert sl.ventanas(solo) == {"sesion": {"usado": 5, "reinicio": T}, "semana": None}
    rota = {"rate_limits": {"five_hour": {"used_percentage": "x", "resets_at": T}, "seven_day": 3}}
    assert sl.ventanas(rota) == {"sesion": None, "semana": None}
    assert sl.ventanas([1]) == {"sesion": None, "semana": None}


def test_enviar_la_primera_vez_no_la_segunda_y_si_al_cambiar(entorno):
    config = {"url": "http://pi:8000", "token": "tk"}
    falso, cuerpo = Falso(), sl.ventanas(DATOS)
    assert sl.enviar_si_cambia(cuerpo, config, falso) is True
    peticion, timeout = falso.llamadas[0]
    assert peticion.full_url == "http://pi:8000/api/uso" and peticion.get_method() == "POST"
    assert peticion.get_header("X-token") == "tk" and peticion.get_header("Content-type") == "application/json"
    assert json.loads(peticion.data) == cuerpo and timeout == 1
    assert sl.enviar_si_cambia(cuerpo, config, falso) is False
    assert len(falso.llamadas) == 1
    assert sl.enviar_si_cambia({**cuerpo, "semana": None}, config, falso) is True
    assert len(falso.llamadas) == 2


def test_url_con_barra_final(entorno):
    falso = Falso()
    sl.enviar_si_cambia(sl.ventanas(DATOS), {"url": "http://pi:8000/", "token": "t"}, falso)
    assert falso.llamadas[0][0].full_url == "http://pi:8000/api/uso"


def test_si_falla_no_guarda_y_reintenta(entorno):
    config, cuerpo = {"url": "http://pi", "token": "t"}, sl.ventanas(DATOS)
    assert sl.enviar_si_cambia(cuerpo, config, Falso(URLError("caído")), ahora=lambda: 1000) is False
    assert not (entorno / "ultimo.json").exists()
    assert sl.enviar_si_cambia(cuerpo, config, Falso(TimeoutError()), ahora=lambda: 1061) is False
    assert sl.enviar_si_cambia(cuerpo, config, Falso(), ahora=lambda: 1200) is True


def test_tras_un_fallo_no_reintenta_durante_un_minuto(entorno):
    config, cuerpo = {"url": "http://pi", "token": "t"}, sl.ventanas(DATOS)
    assert sl.enviar_si_cambia(cuerpo, config, Falso(URLError("caído")), ahora=lambda: 1000) is False
    falso = Falso()
    assert sl.enviar_si_cambia(cuerpo, config, falso, ahora=lambda: 1030) is False
    assert falso.llamadas == []
    assert sl.enviar_si_cambia(cuerpo, config, falso, ahora=lambda: 1061) is True
    assert len(falso.llamadas) == 1
    assert not (entorno / "fallo").exists() or sl.enviar_si_cambia(cuerpo, config, falso, ahora=lambda: 1062) is False


def test_un_exito_borra_la_marca_de_fallo(entorno):
    (entorno / "fallo").write_text("1000", encoding="utf-8")
    assert sl.enviar_si_cambia(sl.ventanas(DATOS), {"url": "http://pi", "token": "t"}, Falso(), ahora=lambda: 5000) is True
    assert not (entorno / "fallo").exists()


def test_ventana_no_finita_o_negativa_se_descarta():
    for usado in (float("nan"), float("inf"), -1):
        d = {"rate_limits": {"five_hour": {"used_percentage": usado, "resets_at": T}}}
        assert sl.ventanas(d)["sesion"] is None


def test_no_envia_sin_ventanas_ni_sin_config(entorno):
    falso = Falso()
    assert sl.enviar_si_cambia({"sesion": None, "semana": None}, {"url": "u", "token": "t"}, falso) is False
    assert sl.enviar_si_cambia(sl.ventanas(DATOS), None, falso) is False
    assert falso.llamadas == []


def test_cargar_config(entorno):
    assert sl.cargar_config() is None
    (entorno / "config.json").write_text("{no", encoding="utf-8")
    assert sl.cargar_config() is None
    _config(entorno, url="http://pi")
    assert sl.cargar_config() is None
    _config(entorno, url="http://pi", token="t")
    assert sl.cargar_config() == {"url": "http://pi", "token": "t"}


def test_main_envia_sin_pintar(entorno, monkeypatch, capsys):
    _config(entorno, url="http://pi", token="t")
    falso = Falso()
    monkeypatch.setattr(sl.urllib.request, "urlopen", falso)
    assert sl.main(json.dumps(DATOS).encode()) == 0
    assert capsys.readouterr().out == ""
    assert len(falso.llamadas) == 1


def test_main_con_basura_no_falla(entorno, capsys):
    for entrada in (b"esto no es json", b"", b"[1, 2]", b"\xff\xfe"):
        assert sl.main(entrada) == 0
    assert capsys.readouterr().out == ""
