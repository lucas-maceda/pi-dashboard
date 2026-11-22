"""Credenciales del dashboard: PIN de «Cuentas», clientes OAuth y cuentas conectadas.

Viven en datos/credenciales.json, fuera de git. Se guardan igual que el layout
(temporal + rename) y cada cambio se hace sobre una copia: si no se puede guardar,
lo que hay en memoria no cambia.
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import json
import secrets
import threading
import time
from pathlib import Path

from .layout import guardar as guardar_json

SERVICIOS = ("google", "spotify")


def pin_valido(pin) -> bool:
    return isinstance(pin, str) and pin.isascii() and pin.isdigit() and 4 <= len(pin) <= 8


def _hash_pin(pin: str, sal: bytes) -> str:
    return hashlib.scrypt(pin.encode(), salt=sal, n=2 ** 14, r=8, p=1).hex()


def _vacio() -> dict:
    return {"pin": None, "clientes": {}, "cuentas": {s: {} for s in SERVICIOS}}


def _forma_valida(datos) -> bool:
    if not isinstance(datos, dict):
        return False
    pin = datos.get("pin")
    if pin is not None and not (isinstance(pin, dict) and isinstance(pin.get("sal"), str)
                                and isinstance(pin.get("hash"), str)):
        return False
    clientes = datos.get("clientes", {})
    if not isinstance(clientes, dict) or not all(
            isinstance(c, dict) and isinstance(c.get("id"), str) for c in clientes.values()):
        return False
    cuentas = datos.get("cuentas", {})
    if not isinstance(cuentas, dict):
        return False
    return all(isinstance(por_servicio, dict) and all(isinstance(c, dict) for c in por_servicio.values())
               for por_servicio in cuentas.values())


class Credenciales:
    def __init__(self, ruta: Path):
        self._ruta = ruta
        self._candado = threading.Lock()  # no reentrante: _cambiar no se llama a sí mismo
        self._datos = self._cargar()

    def _cargar(self) -> dict:
        vacio = _vacio()
        if not self._ruta.exists():
            return vacio
        try:
            datos = json.loads(self._ruta.read_text(encoding="utf-8"))
            if not _forma_valida(datos):
                raise ValueError("forma no válida")
        except ValueError:
            self._ruta.replace(self._ruta.with_name(f"{self._ruta.name}.corrupto-{int(time.time())}"))
            return vacio
        return {**vacio, **datos, "cuentas": {**vacio["cuentas"], **datos.get("cuentas", {})}}

    def _cambiar(self, cambio) -> None:
        with self._candado:
            nuevo = copy.deepcopy(self._datos)
            cambio(nuevo)
            guardar_json(self._ruta, nuevo, modo=0o600)
            self._datos = nuevo

    # PIN
    @property
    def hay_pin(self) -> bool:
        return self._datos["pin"] is not None

    def fijar_pin(self, pin: str) -> None:
        if not pin_valido(pin):
            raise ValueError("El PIN son de 4 a 8 cifras")
        sal = secrets.token_bytes(16)
        guardado = {"sal": sal.hex(), "hash": _hash_pin(pin, sal)}
        self._cambiar(lambda d: d.update(pin=guardado))

    def comprobar_pin(self, pin) -> bool:
        guardado = self._datos["pin"]
        if not guardado or not isinstance(pin, str):
            return False
        return hmac.compare_digest(_hash_pin(pin, bytes.fromhex(guardado["sal"])), guardado["hash"])

    # Clientes OAuth (se crean en Google Cloud y en el panel de Spotify)
    def cliente(self, servicio: str) -> dict | None:
        return self._datos["clientes"].get(servicio)

    def fijar_cliente(self, servicio: str, cliente_id, secreto=None) -> None:
        if servicio not in SERVICIOS:
            raise ValueError("Servicio desconocido")
        cliente_id = str(cliente_id or "").strip()
        if not cliente_id:
            raise ValueError("Falta el ID de cliente")
        secreto = str(secreto or "").strip() or None
        anterior = self.cliente(servicio)
        if secreto is None and anterior and anterior["id"] == cliente_id:
            secreto = anterior.get("secreto")  # el campo vacío significa «no lo cambies»
        self._cambiar(lambda d: d["clientes"].update({servicio: {"id": cliente_id, "secreto": secreto}}))

    # Cuentas conectadas: {servicio: {nombre de cuenta: {"refresh_token": …, …}}}
    def cuentas(self, servicio: str) -> dict[str, dict]:
        return self._datos["cuentas"][servicio]

    def cuenta(self, servicio: str, nombre: str) -> dict | None:
        return self._datos["cuentas"][servicio].get(nombre)

    def guardar_cuenta(self, servicio: str, nombre: str, datos: dict, unica: bool = False) -> None:
        if servicio not in SERVICIOS:
            raise ValueError("Servicio desconocido")
        datos = copy.deepcopy(datos)

        def cambio(d):
            if unica:
                d["cuentas"][servicio] = {}
            d["cuentas"][servicio][nombre] = datos
        self._cambiar(cambio)

    def quitar_cuenta(self, servicio: str, nombre: str) -> bool:
        if nombre not in self._datos["cuentas"].get(servicio, {}):
            return False
        self._cambiar(lambda d: d["cuentas"][servicio].pop(nombre))
        return True

    def resumen(self) -> dict:
        """Lo que pueden ver todos los clientes: solo los nombres de las cuentas."""
        return {s: sorted(self._datos["cuentas"][s]) for s in SERVICIOS}

    def resumen_privado(self) -> dict:
        """Para la sección «Cuentas»: además, qué clientes OAuth hay (sin el secreto)."""
        clientes = {s: ({"id": c["id"], "con_secreto": bool(c.get("secreto"))} if c else None)
                    for s, c in ((s, self.cliente(s)) for s in SERVICIOS)}
        return {"clientes": clientes, "cuentas": self.resumen()}
