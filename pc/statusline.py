"""Status line para el PC: le manda a la Pi el uso del asistente de IA (en la terminal no pinta nada).

La herramienta de terminal le pasa por stdin un JSON con `rate_limits`
(`five_hour` y `seven_day`, cada uno con `used_percentage` y `resets_at`). Solo usa la librería estándar
y nunca falla: ante cualquier error sale con 0.

Configuración: ~/.dashboard-uso.json -> {"url": "http://pi:8000", "token": "…"}
"""
from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def _ruta_config() -> Path:
    return Path(os.environ.get("DASHBOARD_USO_CONFIG") or Path.home() / ".dashboard-uso.json")


def _ruta_ultimo() -> Path:
    return Path(os.environ.get("DASHBOARD_USO_ULTIMO") or Path(tempfile.gettempdir()) / "dashboard-uso-ultimo.json")


def _ruta_fallo() -> Path:
    return Path(os.environ.get("DASHBOARD_USO_FALLO") or Path(tempfile.gettempdir()) / "dashboard-uso-fallo")


PAUSA_TRAS_FALLO = 60


def _ventana(v) -> dict | None:
    try:
        usado, reinicio = v["used_percentage"], v["resets_at"]
        if isinstance(usado, bool) or isinstance(reinicio, bool):
            return None
        if not isinstance(usado, (int, float)) or not isinstance(reinicio, (int, float)):
            return None
        if not math.isfinite(usado) or usado < 0 or not math.isfinite(reinicio):
            return None
        reinicio = int(reinicio)
        return {"usado": usado, "reinicio": reinicio} if reinicio > 0 else None
    except (TypeError, KeyError, ValueError, OverflowError):
        return None


def ventanas(datos) -> dict:
    limites = datos.get("rate_limits") if isinstance(datos, dict) else None
    if not isinstance(limites, dict):
        limites = {}
    return {"sesion": _ventana(limites.get("five_hour")), "semana": _ventana(limites.get("seven_day"))}


def cargar_config() -> dict | None:
    try:
        config = json.loads(_ruta_config().read_text(encoding="utf-8"))
        if isinstance(config, dict) and isinstance(config.get("url"), str) and config["url"] \
                and isinstance(config.get("token"), str) and config["token"]:
            return {"url": config["url"], "token": config["token"]}
    except (OSError, ValueError):
        pass
    return None


def enviar_si_cambia(cuerpo: dict, config: dict | None, abrir=None, ahora=time.time) -> bool:
    """Manda el dato a la Pi si hay algo y es distinto del último enviado. True si lo mandó."""
    try:
        if not config or not any(cuerpo.values()):
            return False
        try:  # si la Pi acaba de fallar, no se vuelve a intentar enseguida (la status line no puede esperar)
            if 0 <= ahora() - float(_ruta_fallo().read_text(encoding="utf-8")) < PAUSA_TRAS_FALLO:
                return False
        except (OSError, ValueError):
            pass
        texto = json.dumps(cuerpo, sort_keys=True)
        ultimo = _ruta_ultimo()
        try:
            if ultimo.read_text(encoding="utf-8") == texto:
                return False
        except OSError:
            pass
        peticion = urllib.request.Request(
            config["url"].rstrip("/") + "/api/uso", data=texto.encode(), method="POST",
            headers={"X-Token": config["token"], "Content-Type": "application/json"})
        try:
            respuesta = (abrir or urllib.request.urlopen)(peticion, timeout=1)
            estado = getattr(respuesta, "status", 200)
            if hasattr(respuesta, "close"):
                respuesta.close()
            if not 200 <= estado < 300:
                raise OSError(estado)
        except Exception:
            _ruta_fallo().write_text(str(ahora()), encoding="utf-8")
            return False
        ultimo.write_text(texto, encoding="utf-8")
        try:
            _ruta_fallo().unlink()
        except OSError:
            pass
        return True
    except Exception:  # la status line no se puede romper por la red ni por el disco
        return False


def main(entrada: bytes | None = None) -> int:
    try:
        if entrada is None:
            entrada = sys.stdin.buffer.read()
        datos = json.loads(entrada.decode("utf-8"))
    except Exception:
        return 0
    try:
        v = ventanas(datos)
        if isinstance(datos, dict):
            enviar_si_cambia(v, cargar_config())
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
