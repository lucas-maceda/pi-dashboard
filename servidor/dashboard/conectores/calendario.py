"""Google Calendar: eventos de hoy y de los próximos 7 días (permiso calendar.readonly).

Las horas se devuelven en la zona del sistema («2026-11-13T18:00+01:00») y los eventos
de todo el día como fecha («2026-11-14», con `fin` exclusivo, como los da Google).
"""
from __future__ import annotations

from datetime import datetime, time, timedelta, tzinfo
from urllib.parse import quote

import httpx

from ..fuentes import Espec

URL = "https://www.googleapis.com/calendar/v3"
INTERVALO = 300
DIAS = 7
COLOR_POR_DEFECTO = "#9aa1aa"


async def listar_calendarios(tokens, cuenta: str) -> list[dict]:
    j = (await tokens.pedir("google", cuenta, "GET", f"{URL}/users/me/calendarList")).json()
    return [{"id": c["id"], "nombre": c.get("summaryOverride") or c.get("summary") or c["id"],
             "color": c.get("backgroundColor", COLOR_POR_DEFECTO), "principal": bool(c.get("primary"))}
            for c in j.get("items", [])]


def _a_local(valor: dict, zona: tzinfo | None = None) -> tuple[str, bool] | None:
    if "date" in valor:
        return valor["date"], True
    if "dateTime" not in valor:
        return None  # evento sin inicio o fin que se pueda leer
    momento = datetime.fromisoformat(valor["dateTime"].replace("Z", "+00:00"))
    return momento.astimezone(zona).isoformat(timespec="minutes"), False


def _medianoche(dia, zona: tzinfo | None) -> datetime:
    """Las 00:00 de ese día en la zona (con el desfase que tenga ese día, también si cambia la hora)."""
    return datetime.combine(dia, time.min, tzinfo=zona) if zona else datetime.combine(dia, time.min).astimezone()


async def obtener_calendario(tokens, cuenta: str, calendarios: list[str], ahora: datetime | None = None,
                              zona: tzinfo | None = None) -> dict:
    ahora = ahora or datetime.now(zona).astimezone(zona)
    hoy = ahora.astimezone(zona).date()  # el día se toma en la zona pedida (con zona None, la del sistema)
    inicio = _medianoche(hoy, zona)
    fin = _medianoche(hoy + timedelta(days=DIAS + 1), zona)
    lista = await listar_calendarios(tokens, cuenta)
    colores = {c["id"]: c["color"] for c in lista}
    elegidos = calendarios or [c["id"] for c in lista if c["principal"]] or ["primary"]
    eventos = []
    for cal in elegidos:
        try:
            j = (await tokens.pedir("google", cuenta, "GET", f"{URL}/calendars/{quote(cal, safe='')}/events", params={
                "timeMin": inicio.isoformat(), "timeMax": fin.isoformat(),
                "singleEvents": "true", "orderBy": "startTime", "maxResults": 100,
            })).json()
        except httpx.HTTPStatusError as error:
            if error.response.status_code in (403, 404):
                continue  # calendario dado de baja o borrado: no rompe el widget
            raise
        for e in j.get("items", []):
            if e.get("status") == "cancelled":
                continue
            empieza = _a_local(e.get("start") or {}, zona)
            termina = _a_local(e.get("end") or {}, zona)
            if empieza is None or termina is None:
                continue
            empieza, todo_el_dia = empieza
            termina = termina[0]
            eventos.append({"titulo": e.get("summary") or "(sin título)", "inicio": empieza, "fin": termina,
                            "todo_el_dia": todo_el_dia, "color": colores.get(cal, COLOR_POR_DEFECTO)})
    eventos.sort(key=lambda e: (e["inicio"][:10], not e["todo_el_dia"], e["inicio"]))
    return {"eventos": eventos}


def espec_calendario(tokens):
    def crear(widget: dict) -> Espec | None:
        cuenta = widget["config"].get("cuenta")
        if not cuenta:
            return None
        calendarios = sorted(widget["config"].get("calendarios") or [])
        clave = ",".join(calendarios) or "principal"
        return Espec(id=f"calendario:{cuenta}:{clave}",
                     obtener=lambda: obtener_calendario(tokens, cuenta, calendarios), intervalo=INTERVALO)
    return crear
