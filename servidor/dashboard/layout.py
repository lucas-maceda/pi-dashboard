"""Distribución de pantallas y widgets: carga, guardado atómico y operaciones puras.

Las operaciones nunca modifican el layout recibido: devuelven una copia nueva
o lanzan ErrorLayout con un mensaje que se le enseña al usuario.
"""
from __future__ import annotations

import copy
import json
import math
import os
import time
import uuid
from pathlib import Path

COLUMNAS = 6
FILAS = 4

CATALOGO = {
    "reloj": {"w": 2, "h": 2, "config": {"formato24": True, "segundos": False}},
    "tiempo": {"w": 2, "h": 2, "config": {}},
    "pomodoro": {"w": 2, "h": 2, "config": {}},
    "gmail": {"w": 2, "h": 2, "config": {"cuenta": None}},
    "calendario": {"w": 2, "h": 2, "config": {"cuenta": None, "calendarios": []}},
    "spotify": {"w": 2, "h": 2, "config": {}},
    "tareas": {"w": 2, "h": 2, "config": {"cuenta": None, "lista": None}},
    "uso": {"w": 2, "h": 2, "config": {}},
}

POMODORO_POR_DEFECTO = {"foco": 25, "descanso": 5, "largo": 15, "cada": 4}
TEMA_POR_DEFECTO = {"actual": "cristal", "auto": False, "dia": "bloques", "noche": "oled", "ubicacion": None}
MAX_ID_TEMA = 40


class ErrorLayout(ValueError):
    """Operación no válida sobre el layout."""


def nuevo_id() -> str:
    return uuid.uuid4().hex[:8]


def layout_por_defecto() -> dict:
    return {
        "version": 1,
        "pantallas": [
            {
                "id": "p1",
                "nombre": "Pantalla 1",
                "widgets": [
                    {"id": "w1", "tipo": "reloj", "x": 0, "y": 0, "w": 3, "h": 2,
                     "config": {"formato24": True, "segundos": False}},
                    {"id": "w2", "tipo": "pomodoro", "x": 3, "y": 0, "w": 3, "h": 2, "config": {}},
                    {"id": "w3", "tipo": "tiempo", "x": 0, "y": 2, "w": 3, "h": 2, "config": {}},
                ],
            }
        ],
        "pomodoro": dict(POMODORO_POR_DEFECTO),
        "tema": dict(TEMA_POR_DEFECTO),
    }


def _es_entero(valor) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def _es_numero(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _ubicacion_valida(ubicacion) -> bool:
    if not (isinstance(ubicacion, dict) and isinstance(ubicacion.get("nombre"), str)
            and ubicacion["nombre"].strip()
            and _es_numero(ubicacion.get("lat")) and _es_numero(ubicacion.get("lon"))):
        return False
    lat, lon = ubicacion["lat"], ubicacion["lon"]
    return math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180


def _widget_valido(widget) -> bool:
    return (isinstance(widget, dict)
            and isinstance(widget.get("id"), str) and isinstance(widget.get("tipo"), str)
            and all(_es_entero(widget.get(k)) for k in ("x", "y", "w", "h"))
            and isinstance(widget.get("config"), dict))


def _pantalla_valida(pantalla) -> bool:
    return (isinstance(pantalla, dict)
            and isinstance(pantalla.get("id"), str) and isinstance(pantalla.get("nombre"), str)
            and isinstance(pantalla.get("widgets"), list)
            and all(_widget_valido(w) for w in pantalla["widgets"]))


def _validar(datos) -> None:
    if not isinstance(datos, dict):
        raise ValueError("el layout no es un objeto")
    pantallas = datos.get("pantallas")
    if not isinstance(pantallas, list) or not pantallas:
        raise ValueError("layout sin pantallas")
    if not all(_pantalla_valida(p) for p in pantallas):
        raise ValueError("pantalla o widget mal formado")
    if not isinstance(datos.get("pomodoro", {}), dict):
        raise ValueError("pomodoro mal formado")
    if not isinstance(datos.get("tema") or {}, dict):
        raise ValueError("tema mal formado")


def _tema_sano(tema: dict) -> dict:
    """Quita del tema guardado las claves con tipo equivocado, para que valgan los valores por defecto."""
    def texto_ok(v):
        return isinstance(v, str) and bool(v.strip())
    reglas = {
        "actual": texto_ok, "dia": texto_ok, "noche": texto_ok,
        "auto": lambda v: isinstance(v, bool),
        "ubicacion": lambda v: v is None or _ubicacion_valida(v),
    }
    return {k: v for k, v in tema.items() if k not in reglas or reglas[k](v)}


def cargar(ruta: Path) -> dict:
    if not ruta.exists():
        return layout_por_defecto()
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        _validar(datos)
    except ValueError:
        ruta.replace(ruta.with_name(f"{ruta.name}.corrupto-{int(time.time())}"))
        return layout_por_defecto()
    datos["pomodoro"] = {**POMODORO_POR_DEFECTO, **datos.get("pomodoro", {})}
    datos["tema"] = {**TEMA_POR_DEFECTO, **_tema_sano(datos.get("tema") or {})}
    return datos


def guardar(ruta: Path, layout: dict, modo: int | None = None) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.name + ".tmp")
    if modo is None:
        archivo = open(temporal, "w", encoding="utf-8")
    else:
        # El temporal nace ya con el modo pedido (nunca hay secretos en un archivo más abierto).
        try:
            os.chmod(temporal, modo)  # por si el temporal ya existía con otro modo
        except OSError:  # no existe aún, o Windows no admite todos los modos
            pass
        archivo = os.fdopen(os.open(temporal, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, modo), "w", encoding="utf-8")
    with archivo:
        archivo.write(json.dumps(layout, ensure_ascii=False, indent=2))
        archivo.flush()
        os.fsync(archivo.fileno())
    os.replace(temporal, ruta)


def _pantalla(layout: dict, pantalla_id: str) -> dict:
    for pantalla in layout["pantallas"]:
        if pantalla["id"] == pantalla_id:
            return pantalla
    raise ErrorLayout("Esa pantalla no existe")


def buscar_widget(layout: dict, widget_id: str) -> tuple[dict, dict]:
    for pantalla in layout["pantallas"]:
        for widget in pantalla["widgets"]:
            if widget["id"] == widget_id:
                return pantalla, widget
    raise ErrorLayout("Ese widget no existe")


def _celdas(widget: dict) -> set[tuple[int, int]]:
    return {(widget["x"] + dx, widget["y"] + dy) for dx in range(widget["w"]) for dy in range(widget["h"])}


def hueco_libre(widgets: list[dict], ancho: int, alto: int) -> tuple[int, int] | None:
    ocupadas = set().union(*(_celdas(w) for w in widgets)) if widgets else set()
    for y in range(FILAS - alto + 1):
        for x in range(COLUMNAS - ancho + 1):
            if not _celdas({"x": x, "y": y, "w": ancho, "h": alto}) & ocupadas:
                return x, y
    return None


def anadir_widget(layout: dict, pantalla_id: str, tipo: str) -> dict:
    if tipo not in CATALOGO:
        raise ErrorLayout(f"Widget desconocido: {tipo}")
    nuevo = copy.deepcopy(layout)
    pantalla = _pantalla(nuevo, pantalla_id)
    base = CATALOGO[tipo]
    sitio = hueco_libre(pantalla["widgets"], base["w"], base["h"])
    if sitio is None:
        raise ErrorLayout("No cabe en esta pantalla")
    pantalla["widgets"].append({
        "id": nuevo_id(), "tipo": tipo, "x": sitio[0], "y": sitio[1],
        "w": base["w"], "h": base["h"], "config": copy.deepcopy(base["config"]),
    })
    return nuevo


def quitar_widget(layout: dict, widget_id: str) -> dict:
    nuevo = copy.deepcopy(layout)
    pantalla, widget = buscar_widget(nuevo, widget_id)
    pantalla["widgets"].remove(widget)
    return nuevo


def configurar_widget(layout: dict, widget_id: str, config: dict) -> dict:
    if not isinstance(config, dict):
        raise ErrorLayout("Configuración no válida")
    if "ubicacion" in config and not _ubicacion_valida(config["ubicacion"]):
        raise ErrorLayout("Ubicación no válida")
    if "cuenta" in config and not (config["cuenta"] is None or isinstance(config["cuenta"], str)):
        raise ErrorLayout("Cuenta no válida")
    if "calendarios" in config and not (isinstance(config["calendarios"], list)
                                        and all(isinstance(c, str) for c in config["calendarios"])):
        raise ErrorLayout("Calendarios no válidos")
    for clave in ("lista", "nombreLista"):  # id de la lista y su nombre (para el título del widget)
        if clave in config and not (config[clave] is None or isinstance(config[clave], str)):
            raise ErrorLayout("Lista no válida")
    nuevo = copy.deepcopy(layout)
    _, widget = buscar_widget(nuevo, widget_id)
    widget["config"] = {**widget["config"], **config}
    return nuevo


def colocar_widgets(layout: dict, pantalla_id: str, posiciones: list[dict]) -> dict:
    nuevo = copy.deepcopy(layout)
    pantalla = _pantalla(nuevo, pantalla_id)
    por_id = {w["id"]: w for w in pantalla["widgets"]}
    for pos in posiciones:
        if not isinstance(pos, dict):
            raise ErrorLayout("Posición no válida")
        widget = por_id.get(pos.get("id"))
        if widget is None:
            raise ErrorLayout("Ese widget no está en esta pantalla")
        x, y, ancho, alto = (int(pos[k]) for k in ("x", "y", "w", "h"))
        if ancho < 1 or alto < 1 or x < 0 or y < 0 or x + ancho > COLUMNAS or y + alto > FILAS:
            raise ErrorLayout("El widget se sale de la rejilla")
        widget.update(x=x, y=y, w=ancho, h=alto)
    vistas: set[tuple[int, int]] = set()
    for widget in pantalla["widgets"]:
        celdas = _celdas(widget)
        if celdas & vistas:
            raise ErrorLayout("Hay widgets solapados")
        vistas |= celdas
    return nuevo


def anadir_pantalla(layout: dict) -> dict:
    nuevo = copy.deepcopy(layout)
    usados = {p["nombre"] for p in nuevo["pantallas"]}
    n = len(nuevo["pantallas"]) + 1
    while f"Pantalla {n}" in usados:
        n += 1
    nuevo["pantallas"].append({"id": nuevo_id(), "nombre": f"Pantalla {n}", "widgets": []})
    return nuevo


def quitar_pantalla(layout: dict, pantalla_id: str) -> dict:
    if len(layout["pantallas"]) == 1:
        raise ErrorLayout("Tiene que quedar al menos una pantalla")
    nuevo = copy.deepcopy(layout)
    nuevo["pantallas"].remove(_pantalla(nuevo, pantalla_id))
    return nuevo


def renombrar_pantalla(layout: dict, pantalla_id: str, nombre: str) -> dict:
    nombre = str(nombre).strip()
    if not 1 <= len(nombre) <= 30:
        raise ErrorLayout("El nombre debe tener entre 1 y 30 caracteres")
    nuevo = copy.deepcopy(layout)
    _pantalla(nuevo, pantalla_id)["nombre"] = nombre
    return nuevo


def mover_pantalla(layout: dict, pantalla_id: str, posicion: int) -> dict:
    nuevo = copy.deepcopy(layout)
    pantalla = _pantalla(nuevo, pantalla_id)
    nuevo["pantallas"].remove(pantalla)
    posicion = max(0, min(int(posicion), len(nuevo["pantallas"])))
    nuevo["pantallas"].insert(posicion, pantalla)
    return nuevo


def configurar_pomodoro(layout: dict, valores: dict) -> dict:
    nuevo = copy.deepcopy(layout)
    actual = nuevo.setdefault("pomodoro", dict(POMODORO_POR_DEFECTO))
    for clave in POMODORO_POR_DEFECTO:
        if clave in valores:
            valor = int(valores[clave])
            if not 1 <= valor <= 120:
                raise ErrorLayout("Las duraciones van de 1 a 120")
            actual[clave] = valor
    return nuevo


def configurar_tema(layout: dict, valores: dict) -> dict:
    """Cambia el tema elegido, el modo automático, los temas de día y noche o la ciudad del sol."""
    if not isinstance(valores, dict):
        raise ErrorLayout("Tema no válido")
    for clave in ("actual", "dia", "noche"):
        if clave in valores:
            valor = valores[clave]
            if not (isinstance(valor, str) and 1 <= len(valor.strip()) and len(valor) <= MAX_ID_TEMA):
                raise ErrorLayout("Tema no válido")
    if "auto" in valores and not isinstance(valores["auto"], bool):
        raise ErrorLayout("Tema no válido")
    if "ubicacion" in valores and not (valores["ubicacion"] is None or _ubicacion_valida(valores["ubicacion"])):
        raise ErrorLayout("Ubicación no válida")
    nuevo = copy.deepcopy(layout)
    tema = {**TEMA_POR_DEFECTO, **nuevo.get("tema", {})}
    tema.update({clave: copy.deepcopy(valores[clave]) for clave in TEMA_POR_DEFECTO if clave in valores})
    nuevo["tema"] = tema
    return nuevo
