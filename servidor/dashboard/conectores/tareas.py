"""Google Tasks: tareas pendientes de una lista (permiso tasks, opcional al conectar Google).

Publica las tareas en el orden de Google, con cada subtarea justo detrás de su padre.
`vence` es una fecha «AAAA-MM-DD»: Google Tasks solo guarda el día.
"""
from __future__ import annotations

from urllib.parse import quote

import httpx

from ..fuentes import Espec, SinConectar

URL = "https://tasks.googleapis.com/tasks/v1"
INTERVALO = 60
SIN_PERMISO = "Reconecta la cuenta en ⚙ → Cuentas para dar permiso a Tareas"
API_SIN_ACTIVAR = "Activa la Google Tasks API en Google Cloud (ver docs/cuentas.md)"
LISTA_BORRADA = "La lista ya no existe: elige otra en ajustes ⚙"


def _sin_permiso(error: httpx.HTTPStatusError) -> bool:
    texto = error.response.text
    return error.response.status_code == 403 and ("SCOPE_INSUFFICIENT" in texto or "insufficientPermissions" in texto)


def _api_sin_activar(error: httpx.HTTPStatusError) -> bool:
    texto = error.response.text
    return error.response.status_code == 403 and ("SERVICE_DISABLED" in texto or "accessNotConfigured" in texto)


async def _pedir(tokens, cuenta: str, metodo: str, url: str, **kwargs) -> httpx.Response:
    """Petición a Tasks que traduce «falta el permiso» y «lista borrada» en avisos para el widget."""
    try:
        return await tokens.pedir("google", cuenta, metodo, url, **kwargs)
    except httpx.HTTPStatusError as error:
        if _sin_permiso(error):
            raise SinConectar(SIN_PERMISO) from error
        if _api_sin_activar(error):
            raise SinConectar(API_SIN_ACTIVAR) from error
        if error.response.status_code == 404:
            raise SinConectar(LISTA_BORRADA) from error
        raise


async def listar_listas(tokens, cuenta: str) -> list[dict]:
    j = (await _pedir(tokens, cuenta, "GET", f"{URL}/users/@me/lists", params={"maxResults": 100})).json()
    return [{"id": l["id"], "nombre": l.get("title") or "(sin nombre)"} for l in j.get("items", [])]


def _ordenar(crudas: list[dict]) -> list[dict]:
    ids = {t["id"] for t in crudas}
    por_posicion = sorted(crudas, key=lambda t: t.get("position", ""))
    # Una subtarea cuyo padre no está (completado o borrado) se enseña como tarea normal.
    padre_de = {t["id"]: (t.get("parent") if t.get("parent") in ids else None) for t in crudas}
    hijas: dict[str, list[dict]] = {}
    for t in por_posicion:
        if padre_de[t["id"]]:
            hijas.setdefault(padre_de[t["id"]], []).append(t)
    resultado = []
    for t in por_posicion:
        if padre_de[t["id"]] is None:
            resultado.append(t)
            resultado.extend(hijas.get(t["id"], []))
    return [{"id": t["id"], "titulo": t.get("title") or "(sin título)", "notas": t.get("notes") or "",
             "vence": t["due"][:10] if t.get("due") else None, "padre": padre_de[t["id"]]} for t in resultado]


async def obtener_tareas(tokens, cuenta: str, lista: str) -> dict:
    crudas, pagina = [], None
    while True:
        params = {"showCompleted": "false", "showHidden": "false", "maxResults": 100}
        if pagina:
            params["pageToken"] = pagina
        j = (await _pedir(tokens, cuenta, "GET", f"{URL}/lists/{quote(lista, safe='')}/tasks", params=params)).json()
        crudas.extend(t for t in j.get("items", []) if t.get("id"))
        pagina = j.get("nextPageToken")
        if not pagina:
            break
    return {"tareas": _ordenar(crudas)}


async def completar_tarea(tokens, cuenta: str, lista: str, tarea: str) -> None:
    """Marca la tarea como hecha; antes, sus subtareas pendientes (si no, quedarían sueltas)."""
    pendientes = (await obtener_tareas(tokens, cuenta, lista))["tareas"]
    hijas = [t["id"] for t in pendientes if t["padre"] == tarea]
    base = f"{URL}/lists/{quote(lista, safe='')}/tasks"
    for id_ in [*hijas, tarea]:
        try:
            await tokens.pedir("google", cuenta, "PATCH", f"{base}/{quote(id_, safe='')}", json={"status": "completed"})
        except httpx.HTTPStatusError as error:
            if _sin_permiso(error):
                raise SinConectar(SIN_PERMISO) from error
            if _api_sin_activar(error):
                raise SinConectar(API_SIN_ACTIVAR) from error
            if error.response.status_code != 404:  # 404: la tarea ya no está (borrada desde el móvil): vale
                raise


def espec_tareas(tokens):
    def crear(widget: dict) -> Espec | None:
        cuenta, lista = widget["config"].get("cuenta"), widget["config"].get("lista")
        if not cuenta or not lista:
            return None
        return Espec(id=f"tareas:{cuenta}:{lista}", obtener=lambda: obtener_tareas(tokens, cuenta, lista),
                     intervalo=INTERVALO)
    return crear
