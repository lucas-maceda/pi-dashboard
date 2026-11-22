"""Spotify: lo que suena (en el PC u otro dispositivo) y sus controles. Los controles piden Premium."""
from __future__ import annotations

import math
from io import BytesIO

from PIL import Image

from ..fuentes import Espec

URL = "https://api.spotify.com/v1/me/player"
SONANDO = 3
EN_PAUSA = 15
MAX_BYTES_CARATULA = 2_000_000
MAX_PIXELES_CARATULA = 1_000_000
ORDENES = {
    "reproducir": ("PUT", "/play"),
    "pausar": ("PUT", "/pause"),
    "siguiente": ("POST", "/next"),
    "anterior": ("POST", "/previous"),
}


async def color_medio(http, url: str | None, cache: dict) -> str | None:
    """Color medio de la carátula (#rrggbb) para el resplandor de la tarjeta. Se guarda el último acierto; un fallo no se guarda (se reintenta)."""
    if not url:
        return None
    if url not in cache:
        try:
            respuesta = await http.get(url)
            respuesta.raise_for_status()
            if len(respuesta.content) > MAX_BYTES_CARATULA:
                raise ValueError("carátula demasiado grande")
            imagen = Image.open(BytesIO(respuesta.content))
            if imagen.width * imagen.height > MAX_PIXELES_CARATULA:
                raise ValueError("carátula con demasiados píxeles")
            r, g, b = imagen.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
        except Exception:  # sin color la tarjeta queda neutra; no es motivo para fallar
            return None
        cache.clear()
        cache[url] = f"#{r:02x}{g:02x}{b:02x}"
    return cache[url]


def _normalizar(j: dict) -> dict:
    item = j.get("item") or {}
    imagenes = (item.get("album") or {}).get("images") or item.get("images") or []
    artistas = [a["name"] for a in item.get("artists", [])]
    if not artistas and item.get("show"):
        artistas = [item["show"]["name"]]  # episodios de pódcast
    dispositivo = j.get("device") or {}
    return {
        "activo": True,
        "sonando": bool(j.get("is_playing")),
        "titulo": item.get("name"),
        "artista": ", ".join(artistas),
        "caratula": imagenes[0]["url"] if imagenes else None,
        "caratula_pequena": imagenes[-1]["url"] if imagenes else None,
        "progreso_ms": j.get("progress_ms") or 0,
        "duracion_ms": item.get("duration_ms") or 0,
        "volumen": dispositivo.get("volume_percent"),
        "dispositivo": dispositivo.get("name"),
        "permite_volumen": bool(dispositivo.get("supports_volume", True)),
    }


async def obtener_spotify(tokens, cache_color: dict) -> dict:
    cuenta = tokens.cuenta_unica("spotify")
    respuesta = await tokens.pedir("spotify", cuenta, "GET", URL, params={"additional_types": "episode"})
    if respuesta.status_code == 204 or not respuesta.content:
        return {"activo": False}
    dato = _normalizar(respuesta.json())
    dato["color"] = await color_medio(tokens.http, dato.pop("caratula_pequena"), cache_color)
    return dato


async def controlar(tokens, orden: str, valor=None) -> None:
    if orden == "volumen":
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
            raise ValueError("El volumen debe ser un número")
        volumen = int(valor)
        if not 0 <= volumen <= 100:
            raise ValueError("El volumen va de 0 a 100")
        await tokens.pedir("spotify", tokens.cuenta_unica("spotify"), "PUT", f"{URL}/volume",
                           params={"volume_percent": volumen})
    elif orden in ORDENES:
        metodo, ruta = ORDENES[orden]
        await tokens.pedir("spotify", tokens.cuenta_unica("spotify"), metodo, URL + ruta)
    else:
        raise ValueError(f"Orden desconocida: {orden}")


def espec_spotify(tokens):
    cache_color: dict = {}

    def crear(widget: dict) -> Espec:
        return Espec(id="spotify", obtener=lambda: obtener_spotify(tokens, cache_color), intervalo=EN_PAUSA,
                     intervalo_de=lambda d: SONANDO if d.get("sonando") else EN_PAUSA)
    return crear
