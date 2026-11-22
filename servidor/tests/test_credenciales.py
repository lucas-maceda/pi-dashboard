import json

import pytest

from dashboard.credenciales import Credenciales, pin_valido


def test_sin_archivo_empieza_vacio(tmp_path):
    c = Credenciales(tmp_path / "credenciales.json")
    assert not c.hay_pin
    assert c.cliente("google") is None
    assert c.resumen() == {"google": [], "spotify": []}


def test_pin_se_guarda_con_hash(tmp_path):
    ruta = tmp_path / "credenciales.json"
    c = Credenciales(ruta)
    c.fijar_pin("1234")
    assert c.hay_pin
    assert c.comprobar_pin("1234")
    assert not c.comprobar_pin("9999")
    assert not c.comprobar_pin(None)
    assert "1234" not in ruta.read_text(encoding="utf-8")
    assert Credenciales(ruta).comprobar_pin("1234")


def test_pin_valido():
    assert pin_valido("1234") and pin_valido("12345678")
    assert not pin_valido("123")
    assert not pin_valido("123456789")
    assert not pin_valido("12a4")
    assert not pin_valido(1234)
    assert not pin_valido("١٢٣٤")


def test_pin_no_valido_no_se_guarda(tmp_path):
    c = Credenciales(tmp_path / "credenciales.json")
    with pytest.raises(ValueError):
        c.fijar_pin("12")
    assert not c.hay_pin


def test_cliente_conserva_el_secreto_si_no_se_cambia(tmp_path):
    c = Credenciales(tmp_path / "credenciales.json")
    c.fijar_cliente("google", " id-1 ", "secreto-1")
    c.fijar_cliente("google", "id-1", "")
    assert c.cliente("google") == {"id": "id-1", "secreto": "secreto-1"}
    c.fijar_cliente("google", "id-2", None)
    assert c.cliente("google") == {"id": "id-2", "secreto": None}
    with pytest.raises(ValueError):
        c.fijar_cliente("twitter", "x")
    with pytest.raises(ValueError):
        c.fijar_cliente("spotify", "  ")


def test_cuentas_y_resumen_sin_secretos(tmp_path):
    ruta = tmp_path / "credenciales.json"
    c = Credenciales(ruta)
    c.fijar_cliente("google", "id-g", "secreto-g")
    c.guardar_cuenta("google", "b@gmail.com", {"refresh_token": "r1"})
    c.guardar_cuenta("google", "a@gmail.com", {"refresh_token": "r2"})
    c.guardar_cuenta("spotify", "ana", {"refresh_token": "s1"}, unica=True)
    c.guardar_cuenta("spotify", "otra", {"refresh_token": "s2"}, unica=True)
    assert c.resumen() == {"google": ["a@gmail.com", "b@gmail.com"], "spotify": ["otra"]}
    assert Credenciales(ruta).cuenta("google", "a@gmail.com") == {"refresh_token": "r2"}
    privado = c.resumen_privado()
    assert privado["clientes"] == {"google": {"id": "id-g", "con_secreto": True}, "spotify": None}
    texto = json.dumps(privado)
    assert all(secreto not in texto for secreto in ("r1", "r2", "s2", "secreto-g"))
    assert c.quitar_cuenta("google", "a@gmail.com")
    assert not c.quitar_cuenta("google", "a@gmail.com")
    assert Credenciales(ruta).resumen()["google"] == ["b@gmail.com"]


def test_archivo_corrupto_se_aparta(tmp_path):
    ruta = tmp_path / "credenciales.json"
    ruta.write_text("{roto", encoding="utf-8")
    assert not Credenciales(ruta).hay_pin
    assert list(tmp_path.glob("credenciales.json.corrupto-*"))


def test_si_no_se_puede_guardar_no_cambia_nada(tmp_path, monkeypatch):
    from dashboard import credenciales as C

    c = Credenciales(tmp_path / "credenciales.json")

    def roto(ruta, datos, **kw):
        raise OSError("disco lleno")

    monkeypatch.setattr(C, "guardar_json", roto)
    with pytest.raises(OSError):
        c.guardar_cuenta("google", "a@gmail.com", {"refresh_token": "r"})
    assert c.resumen()["google"] == []


@pytest.mark.parametrize("contenido", ['{"cuentas": null}', '{"pin": {}}', '{"clientes": {"google": 3}}',
                                       '{"cuentas": {"google": []}}'])
def test_forma_no_valida_se_aparta(tmp_path, contenido):
    ruta = tmp_path / "credenciales.json"
    ruta.write_text(contenido, encoding="utf-8")
    c = Credenciales(ruta)
    assert not c.hay_pin
    assert c.resumen() == {"google": [], "spotify": []}
    assert not ruta.exists()
    assert list(tmp_path.glob("credenciales.json.corrupto-*"))


def test_guardar_cuenta_servicio_desconocido_y_copia(tmp_path):
    c = Credenciales(tmp_path / "credenciales.json")
    with pytest.raises(ValueError):
        c.guardar_cuenta("twitter", "x", {})
    datos = {"refresh_token": "r"}
    c.guardar_cuenta("google", "a", datos)
    datos["refresh_token"] = "cambiado"
    assert c.cuenta("google", "a") == {"refresh_token": "r"}
