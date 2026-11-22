import json

import pytest

from dashboard import layout as L


def test_sin_archivo_devuelve_layout_por_defecto(tmp_path):
    lay = L.cargar(tmp_path / "layout.json")
    assert lay["pantallas"][0]["id"] == "p1"
    assert {w["tipo"] for w in lay["pantallas"][0]["widgets"]} == {"reloj", "pomodoro", "tiempo"}
    assert lay["pomodoro"] == {"foco": 25, "descanso": 5, "largo": 15, "cada": 4}


def test_guardar_y_cargar_es_identico(tmp_path):
    ruta = tmp_path / "sub" / "layout.json"
    lay = L.layout_por_defecto()
    lay["pantallas"][0]["nombre"] = "Trabajo"
    L.guardar(ruta, lay)
    assert L.cargar(ruta) == lay
    assert not (ruta.parent / "layout.json.tmp").exists()


def test_archivo_corrupto_se_aparta_y_se_usa_el_por_defecto(tmp_path):
    ruta = tmp_path / "layout.json"
    ruta.write_text("{esto no es json", encoding="utf-8")
    lay = L.cargar(ruta)
    assert lay == L.layout_por_defecto()
    apartados = list(tmp_path.glob("layout.json.corrupto-*"))
    assert len(apartados) == 1
    assert apartados[0].read_text(encoding="utf-8") == "{esto no es json"


def test_layout_sin_pantallas_cuenta_como_corrupto(tmp_path):
    ruta = tmp_path / "layout.json"
    ruta.write_text(json.dumps({"pantallas": []}), encoding="utf-8")
    assert L.cargar(ruta) == L.layout_por_defecto()


import pytest


def _vacio():
    return {"version": 1, "pantallas": [{"id": "p1", "nombre": "Pantalla 1", "widgets": []}],
            "pomodoro": dict(L.POMODORO_POR_DEFECTO)}


def test_hueco_libre_busca_por_filas():
    widgets = [{"id": "a", "x": 0, "y": 0, "w": 2, "h": 2}]
    assert L.hueco_libre(widgets, 2, 2) == (2, 0)
    assert L.hueco_libre([], 6, 4) == (0, 0)
    lleno = [{"id": "a", "x": 0, "y": 0, "w": 6, "h": 4}]
    assert L.hueco_libre(lleno, 1, 1) is None


def test_anadir_widget_usa_el_catalogo_y_no_toca_el_original():
    original = _vacio()
    nuevo = L.anadir_widget(original, "p1", "reloj")
    assert original["pantallas"][0]["widgets"] == []
    w = nuevo["pantallas"][0]["widgets"][0]
    assert (w["tipo"], w["x"], w["y"], w["w"], w["h"]) == ("reloj", 0, 0, 2, 2)
    assert w["config"] == {"formato24": True, "segundos": False}
    assert len(w["id"]) == 8


def test_anadir_widget_desconocido_o_sin_sitio_falla():
    with pytest.raises(L.ErrorLayout, match="desconocido"):
        L.anadir_widget(_vacio(), "p1", "tostadora")
    lay = _vacio()
    lay["pantallas"][0]["widgets"] = [{"id": "a", "tipo": "reloj", "x": 0, "y": 0, "w": 6, "h": 4, "config": {}}]
    with pytest.raises(L.ErrorLayout, match="No cabe"):
        L.anadir_widget(lay, "p1", "reloj")
    with pytest.raises(L.ErrorLayout, match="pantalla no existe"):
        L.anadir_widget(_vacio(), "nada", "reloj")


def test_quitar_y_configurar_widget():
    lay = L.layout_por_defecto()
    lay = L.configurar_widget(lay, "w1", {"segundos": True})
    w1 = lay["pantallas"][0]["widgets"][0]
    assert w1["config"] == {"formato24": True, "segundos": True}
    lay = L.quitar_widget(lay, "w1")
    assert [w["id"] for w in lay["pantallas"][0]["widgets"]] == ["w2", "w3"]
    with pytest.raises(L.ErrorLayout, match="widget no existe"):
        L.quitar_widget(lay, "w1")
    with pytest.raises(L.ErrorLayout):
        L.configurar_widget(lay, "w2", ["no", "dict"])


def test_colocar_widgets_valida_limites_y_solapes():
    lay = L.layout_por_defecto()
    nuevo = L.colocar_widgets(lay, "p1", [{"id": "w3", "x": 3, "y": 2, "w": 3, "h": 2}])
    w3 = nuevo["pantallas"][0]["widgets"][2]
    assert (w3["x"], w3["y"], w3["w"], w3["h"]) == (3, 2, 3, 2)
    with pytest.raises(L.ErrorLayout, match="sale de la rejilla"):
        L.colocar_widgets(lay, "p1", [{"id": "w3", "x": 5, "y": 2, "w": 3, "h": 2}])
    with pytest.raises(L.ErrorLayout, match="solapados"):
        L.colocar_widgets(lay, "p1", [{"id": "w3", "x": 0, "y": 1, "w": 3, "h": 2}])
    with pytest.raises(L.ErrorLayout, match="no está en esta pantalla"):
        L.colocar_widgets(lay, "p1", [{"id": "zz", "x": 0, "y": 0, "w": 1, "h": 1}])


def test_anadir_pantalla_pone_nombre_libre():
    lay = L.anadir_pantalla(L.layout_por_defecto())
    assert [p["nombre"] for p in lay["pantallas"]] == ["Pantalla 1", "Pantalla 2"]
    assert lay["pantallas"][1]["widgets"] == []
    lay["pantallas"][1]["nombre"] = "Pantalla 3"
    lay = L.anadir_pantalla(lay)
    assert lay["pantallas"][2]["nombre"] == "Pantalla 4"


def test_quitar_pantalla_deja_al_menos_una():
    lay = L.layout_por_defecto()
    with pytest.raises(L.ErrorLayout, match="al menos una"):
        L.quitar_pantalla(lay, "p1")
    lay = L.anadir_pantalla(lay)
    segunda = lay["pantallas"][1]["id"]
    lay = L.quitar_pantalla(lay, "p1")
    assert [p["id"] for p in lay["pantallas"]] == [segunda]


def test_renombrar_pantalla_valida_longitud():
    lay = L.renombrar_pantalla(L.layout_por_defecto(), "p1", "  Trabajo  ")
    assert lay["pantallas"][0]["nombre"] == "Trabajo"
    with pytest.raises(L.ErrorLayout, match="entre 1 y 30"):
        L.renombrar_pantalla(lay, "p1", "   ")
    with pytest.raises(L.ErrorLayout, match="entre 1 y 30"):
        L.renombrar_pantalla(lay, "p1", "x" * 31)


def test_mover_pantalla_recoloca_y_acota_la_posicion():
    lay = L.anadir_pantalla(L.anadir_pantalla(L.layout_por_defecto()))
    ids = [p["id"] for p in lay["pantallas"]]
    movido = L.mover_pantalla(lay, ids[0], 2)
    assert [p["id"] for p in movido["pantallas"]] == [ids[1], ids[2], ids[0]]
    movido = L.mover_pantalla(lay, ids[2], -5)
    assert [p["id"] for p in movido["pantallas"]] == [ids[2], ids[0], ids[1]]


def test_configurar_pomodoro():
    lay = L.configurar_pomodoro(L.layout_por_defecto(), {"foco": 50, "cada": 3})
    assert lay["pomodoro"] == {"foco": 50, "descanso": 5, "largo": 15, "cada": 3}
    with pytest.raises(L.ErrorLayout, match="de 1 a 120"):
        L.configurar_pomodoro(lay, {"foco": 0})


def _escribir(ruta, datos):
    ruta.write_text(json.dumps(datos), encoding="utf-8")


@pytest.mark.parametrize("estropear", [
    lambda d: d["pantallas"][0].pop("id"),
    lambda d: d["pantallas"][0].update(nombre=3),
    lambda d: d["pantallas"][0].update(widgets={}),
    lambda d: d["pantallas"].append("no soy pantalla"),
    lambda d: d["pantallas"][0]["widgets"][0].pop("tipo"),
    lambda d: d["pantallas"][0]["widgets"][0].update(x="1"),
    lambda d: d["pantallas"][0]["widgets"][0].update(w=2.5),
    lambda d: d["pantallas"][0]["widgets"][0].update(config=None),
    lambda d: d["pantallas"][0]["widgets"].append(7),
    lambda d: d.update(pantallas="p1"),
    lambda d: d.update(pomodoro=[]),
])
def test_layout_con_estructura_mala_cuenta_como_corrupto(tmp_path, estropear):
    ruta = tmp_path / "layout.json"
    datos = L.layout_por_defecto()
    estropear(datos)
    _escribir(ruta, datos)
    assert L.cargar(ruta) == L.layout_por_defecto()
    assert len(list(tmp_path.glob("layout.json.corrupto-*"))) == 1


def test_cargar_completa_las_duraciones_del_pomodoro(tmp_path):
    ruta = tmp_path / "layout.json"
    datos = L.layout_por_defecto()
    datos["pomodoro"] = {"foco": 40}
    _escribir(ruta, datos)
    assert L.cargar(ruta)["pomodoro"] == {"foco": 40, "descanso": 5, "largo": 15, "cada": 4}
    del datos["pomodoro"]
    _escribir(ruta, datos)
    assert L.cargar(ruta)["pomodoro"] == L.POMODORO_POR_DEFECTO


def test_guardar_sincroniza_con_el_disco(tmp_path, monkeypatch):
    llamadas = []
    original = L.os.fsync
    monkeypatch.setattr(L.os, "fsync", lambda fd: (llamadas.append(fd), original(fd)))
    L.guardar(tmp_path / "layout.json", L.layout_por_defecto())
    assert len(llamadas) == 1


@pytest.mark.parametrize("ubicacion", [
    "Lisboa",
    {"nombre": "Lisboa", "lat": 38.7},
    {"nombre": 5, "lat": 38.7, "lon": -9.14},
    {"nombre": "Lisboa", "lat": "38.7", "lon": -9.14},
    {"nombre": "Lisboa", "lat": 38.7, "lon": True},
    None,
])
def test_configurar_widget_rechaza_ubicacion_mala(ubicacion):
    with pytest.raises(L.ErrorLayout, match="Ubicación no válida"):
        L.configurar_widget(L.layout_por_defecto(), "w3", {"ubicacion": ubicacion})


def test_configurar_widget_acepta_ubicacion_buena():
    ubicacion = {"nombre": "Lisboa", "lat": 38, "lon": -9.14, "region": "Portugal"}
    lay = L.configurar_widget(L.layout_por_defecto(), "w3", {"ubicacion": ubicacion})
    assert lay["pantallas"][0]["widgets"][2]["config"]["ubicacion"] == ubicacion


def test_colocar_widgets_rechaza_posiciones_que_no_son_objetos():
    with pytest.raises(L.ErrorLayout):
        L.colocar_widgets(L.layout_por_defecto(), "p1", ["w1"])


def test_catalogo_con_gmail_calendario_y_spotify():
    lay = L.anadir_widget(L.layout_por_defecto(), "p1", "gmail")
    nuevo = lay["pantallas"][0]["widgets"][-1]
    assert nuevo["tipo"] == "gmail" and nuevo["config"] == {"cuenta": None}
    assert (nuevo["x"], nuevo["y"]) == (3, 2)
    assert L.CATALOGO["calendario"]["config"] == {"cuenta": None, "calendarios": []}
    assert L.CATALOGO["spotify"]["config"] == {}


def test_configurar_cuenta_y_calendarios():
    lay = L.configurar_widget(L.layout_por_defecto(), "w1", {"cuenta": "a@gmail.com", "calendarios": ["c1"]})
    assert lay["pantallas"][0]["widgets"][0]["config"]["cuenta"] == "a@gmail.com"
    assert L.configurar_widget(lay, "w1", {"cuenta": None})["pantallas"][0]["widgets"][0]["config"]["cuenta"] is None
    for mala in ({"cuenta": 3}, {"calendarios": "c1"}, {"calendarios": [1]}):
        with pytest.raises(L.ErrorLayout):
            L.configurar_widget(L.layout_por_defecto(), "w1", mala)


def test_widget_de_tareas_y_su_lista():
    assert L.CATALOGO["tareas"]["config"] == {"cuenta": None, "lista": None}
    lay = L.configurar_widget(L.layout_por_defecto(), "w1", {"cuenta": "a@gmail.com", "lista": "L1"})
    assert lay["pantallas"][0]["widgets"][0]["config"]["lista"] == "L1"
    assert L.configurar_widget(lay, "w1", {"lista": None})["pantallas"][0]["widgets"][0]["config"]["lista"] is None
    for mala in ({"lista": 3}, {"nombreLista": 3}):
        with pytest.raises(L.ErrorLayout):
            L.configurar_widget(L.layout_por_defecto(), "w1", mala)


def test_widget_de_uso_en_el_catalogo():
    assert L.CATALOGO["uso"] == {"w": 2, "h": 2, "config": {}}


def test_layout_por_defecto_lleva_tema():
    assert L.layout_por_defecto()["tema"] == {"actual": "cristal", "auto": False, "dia": "bloques",
                                              "noche": "oled", "ubicacion": None}


def test_cargar_completa_el_tema(tmp_path):
    ruta = tmp_path / "layout.json"
    datos = L.layout_por_defecto()
    del datos["tema"]
    _escribir(ruta, datos)
    assert L.cargar(ruta)["tema"] == L.TEMA_POR_DEFECTO
    datos["tema"] = {"actual": "fosforo"}
    _escribir(ruta, datos)
    assert L.cargar(ruta)["tema"] == {**L.TEMA_POR_DEFECTO, "actual": "fosforo"}


def test_tema_que_no_es_objeto_cuenta_como_corrupto(tmp_path):
    ruta = tmp_path / "layout.json"
    datos = L.layout_por_defecto()
    datos["tema"] = "cristal"
    _escribir(ruta, datos)
    assert L.cargar(ruta) == L.layout_por_defecto()


def test_configurar_tema_cambia_solo_lo_pedido_y_no_toca_el_original():
    original = L.layout_por_defecto()
    lisboa = {"nombre": "Lisboa", "lat": 38.72, "lon": -9.14}
    lay = L.configurar_tema(original, {"auto": True, "noche": "fosforo", "ubicacion": lisboa})
    assert lay["tema"] == {"actual": "cristal", "auto": True, "dia": "bloques", "noche": "fosforo",
                           "ubicacion": lisboa}
    assert original["tema"]["auto"] is False
    assert L.configurar_tema(lay, {"ubicacion": None})["tema"]["ubicacion"] is None
    assert "otra" not in L.configurar_tema(lay, {"otra": 1})["tema"]


@pytest.mark.parametrize("valores", [
    "fosforo", {"actual": ""}, {"actual": 3}, {"dia": None}, {"noche": "x" * 41},
    {"auto": "si"}, {"auto": 1},
])
def test_configurar_tema_rechaza_valores_malos(valores):
    with pytest.raises(L.ErrorLayout, match="Tema no válido"):
        L.configurar_tema(L.layout_por_defecto(), valores)


@pytest.mark.parametrize("ubicacion", [{}, {"nombre": "X"}, {"nombre": "X", "lat": "1", "lon": 2}, "Lisboa",
    {"nombre": "X", "lat": float("nan"), "lon": 0}, {"nombre": "X", "lat": 0, "lon": float("inf")},
    {"nombre": "X", "lat": 91, "lon": 0}, {"nombre": " ", "lat": 0, "lon": 0}])
def test_configurar_tema_rechaza_ubicacion_mala(ubicacion):
    with pytest.raises(L.ErrorLayout, match="Ubicación no válida"):
        L.configurar_tema(L.layout_por_defecto(), {"ubicacion": ubicacion})


def test_cargar_tema_null_usa_los_valores_por_defecto(tmp_path):
    ruta = tmp_path / "layout.json"
    lay = L.layout_por_defecto()
    lay["tema"] = None
    ruta.write_text(json.dumps(lay), encoding="utf-8")
    assert L.cargar(ruta)["tema"] == L.TEMA_POR_DEFECTO
    assert not list(tmp_path.glob("*.corrupto-*"))


def test_cargar_tema_con_tipos_malos_restablece_esas_claves(tmp_path):
    ruta = tmp_path / "layout.json"
    lay = L.layout_por_defecto()
    lay["tema"] = {"auto": "false", "actual": 3, "dia": "oled"}
    ruta.write_text(json.dumps(lay), encoding="utf-8")
    tema = L.cargar(ruta)["tema"]
    assert tema["auto"] is False and tema["actual"] == L.TEMA_POR_DEFECTO["actual"]
    assert tema["dia"] == "oled"
