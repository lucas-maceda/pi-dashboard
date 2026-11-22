"""Gmail: no leídos de «Principal» con el permiso mínimo gmail.metadata (sin asunto ni texto)."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from email.header import decode_header, make_header
from email.utils import parseaddr

import httpx

from ..fuentes import Espec

URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
ETIQUETAS = ("INBOX", "UNREAD", "CATEGORY_PERSONAL")
INTERVALO = 60
PALABRA_CODIFICADA = re.compile(r"=\?[^?\s]+\?[bBqQ]\?[^?\s]*\?=")
MAX_LISTA = 20  # remitentes que se piden; el contador llega hasta 100 (luego «100+»)


def _nombre_y_direccion(valor: str) -> tuple[str, str]:
    # Las palabras codificadas (RFC 2047) pueden llevar comas: se tapan para que parseaddr no
    # parta el nombre, y después se restauran y se decodifican solo en el nombre.
    palabras: list[str] = []

    def tapar(m):
        palabras.append(m.group(0))
        return f"\x00{len(palabras) - 1}\x00"

    def restaurar(m):
        n = int(m.group(1))
        return palabras[n] if n < len(palabras) else m.group(0)

    nombre, direccion = parseaddr(PALABRA_CODIFICADA.sub(tapar, valor.replace("\x00", "")))
    nombre = re.sub(r"\x00(\d+)\x00", restaurar, nombre)
    try:
        nombre = str(make_header(decode_header(nombre)))
    except Exception:
        pass
    return nombre, direccion


def remitente(mensaje: dict) -> str:
    """Nombre (o dirección) del remitente; nunca lanza: un correo ajeno no debe romper la fuente."""
    try:
        for cabecera in mensaje.get("payload", {}).get("headers", []):
            if cabecera.get("name", "").lower() == "from":
                valor = cabecera.get("value", "")
                try:
                    nombre, direccion = _nombre_y_direccion(valor)
                except Exception:
                    return valor or "(desconocido)"
                return nombre or direccion or valor or "(desconocido)"
    except Exception:
        pass
    return "(desconocido)"


async def obtener_gmail(tokens, cuenta: str, cache: dict) -> dict:
    """`cache` (id → {de, fecha}) evita volver a pedir los mensajes que ya se conocen."""
    params = [("labelIds", e) for e in ETIQUETAS] + [("maxResults", 100)]
    lista = (await tokens.pedir("google", cuenta, "GET", URL, params=params)).json()
    ids = [m["id"] for m in lista.get("messages", [])]
    mostrar = ids[:MAX_LISTA]
    for mid in mostrar:
        if mid not in cache:
            try:
                m = (await tokens.pedir("google", cuenta, "GET", f"{URL}/{mid}",
                                        params=[("format", "metadata"), ("metadataHeaders", "From")])).json()
            except httpx.HTTPStatusError as error:
                if error.response.status_code == 404:
                    continue  # borrado entre la lista y la consulta
                raise
            fecha = datetime.fromtimestamp(int(m["internalDate"]) / 1000, timezone.utc).isoformat()
            cache[mid] = {"de": remitente(m), "fecha": fecha}
    for mid in set(cache) - set(mostrar):
        del cache[mid]
    return {"no_leidos": len(ids), "hay_mas": "nextPageToken" in lista,
            "mensajes": [cache[m] for m in mostrar if m in cache]}


def espec_gmail(tokens):
    def crear(widget: dict) -> Espec | None:
        cuenta = widget["config"].get("cuenta")
        if not cuenta:
            return None
        cache: dict = {}
        return Espec(id=f"gmail:{cuenta}", obtener=lambda: obtener_gmail(tokens, cuenta, cache), intervalo=INTERVALO)
    return crear
