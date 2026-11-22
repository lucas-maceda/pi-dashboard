import json
import os

import pytest

from dashboard.fuentes import SinConectar
from dashboard.uso import SIN_DATOS, UsoIA, espec_uso

BUENO = {"sesion": {"usado": 23.5, "reinicio": 1763049600}, "semana": {"usado": 41, "reinicio": 1763481600}}


def test_el_token_se_crea_una_vez_y_persiste(tmp_path):
    uno = UsoIA(tmp_path).token()
    assert len(uno) >= 20
    assert UsoIA(tmp_path).token() == uno


@pytest.mark.skipif(os.name == "nt", reason="Windows no tiene modos POSIX")
def test_el_archivo_del_token_es_privado(tmp_path):
    UsoIA(tmp_path).token()
    assert (tmp_path / "uso_token").stat().st_mode & 0o777 == 0o600


def test_token_valido(tmp_path):
    uso = UsoIA(tmp_path)
    assert uso.token_valido(uso.token())
    assert not uso.token_valido("otro")
    assert not uso.token_valido(None)
    assert not uso.token_valido("")


def test_guardar_y_leer_en_otra_instancia(tmp_path):
    guardado = UsoIA(tmp_path).guardar({**BUENO, "extra": 1})
    assert guardado["sesion"] == BUENO["sesion"] and guardado["recibido"].endswith("+00:00")
    assert "extra" not in guardado
    assert UsoIA(tmp_path).leer() == guardado


def test_ventanas_nulas(tmp_path):
    uso = UsoIA(tmp_path)
    uso.guardar({"sesion": None, "semana": None})
    assert uso.leer()["sesion"] is None and uso.leer()["semana"] is None


@pytest.mark.parametrize("cuerpo", [
    {"sesion": {"usado": "23", "reinicio": 5}, "semana": None},
    {"sesion": {"usado": -1, "reinicio": 5}, "semana": None},
    {"sesion": {"usado": 1001, "reinicio": 5}, "semana": None},
    {"sesion": {"usado": True, "reinicio": 5}, "semana": None},
    {"sesion": {"usado": 1, "reinicio": 0}, "semana": None},
    {"sesion": {"usado": 1, "reinicio": 1.5}, "semana": None},
    {"sesion": {"usado": 1, "reinicio": 2 ** 32}, "semana": None},
    {"sesion": {"usado": 1, "reinicio": True}, "semana": None},
    {"sesion": {"usado": 1}, "semana": None},
    {"sesion": {"usado": 1, "reinicio": 5, "otro": 1}, "semana": None},
    {"sesion": None},
    [], "x", None,
])
def test_cuerpos_malos(tmp_path, cuerpo):
    uso = UsoIA(tmp_path)
    with pytest.raises(ValueError):
        uso.guardar(cuerpo)
    assert uso.leer() is None


def test_archivo_corrupto(tmp_path):
    (tmp_path / "uso.json").write_text("{no", encoding="utf-8")
    assert UsoIA(tmp_path).leer() is None
    (tmp_path / "uso.json").write_text(json.dumps([1]), encoding="utf-8")
    assert UsoIA(tmp_path).leer() is None


@pytest.mark.anyio
async def test_obtener(tmp_path):
    uso = UsoIA(tmp_path)
    with pytest.raises(SinConectar, match=SIN_DATOS):
        await uso.obtener()
    guardado = uso.guardar(BUENO)
    assert await uso.obtener() == guardado


def test_espec(tmp_path):
    espec = espec_uso(UsoIA(tmp_path))({"id": "w1"})
    assert espec.id == "uso" and espec.intervalo == 3600


def test_no_se_pisa_un_dato_mas_nuevo_con_uno_viejo(tmp_path):
    uso = UsoIA(tmp_path)
    uso.guardar({"sesion": {"usado": 50, "reinicio": 100}, "semana": {"usado": 10, "reinicio": 900}})
    guardado = uso.guardar({"sesion": {"usado": 30, "reinicio": 100}, "semana": {"usado": 12, "reinicio": 900}})
    assert guardado["sesion"] == {"usado": 50, "reinicio": 100}
    assert guardado["semana"] == {"usado": 12, "reinicio": 900}
    # otro reinicio (ventana nueva) sí se acepta aunque baje
    assert uso.guardar({"sesion": {"usado": 1, "reinicio": 200}, "semana": None})["sesion"]["usado"] == 1


def test_token_invalido_se_regenera_pero_un_error_de_disco_se_propaga(tmp_path, monkeypatch):
    (tmp_path / "uso_token").write_text("no es json", encoding="utf-8")
    assert UsoIA(tmp_path).token()
    uso = UsoIA(tmp_path / "otra")
    def falla(self, *a, **k):
        raise PermissionError("denegado")
    monkeypatch.setattr("pathlib.Path.read_text", falla)
    with pytest.raises(PermissionError):
        uso.token()
