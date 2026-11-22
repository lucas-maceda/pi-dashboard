"""Clientes WebSocket conectados y último dato de cada fuente."""
from __future__ import annotations

from fastapi import WebSocket


class Hub:
    def __init__(self):
        self.clientes: set[WebSocket] = set()
        self.datos: dict[str, dict] = {}

    async def difundir(self, mensaje: dict) -> None:
        caidos = []
        for ws in list(self.clientes):
            try:
                await ws.send_json(mensaje)
            except Exception:  # cliente desconectado a medias
                caidos.append(ws)
        for ws in caidos:
            self.clientes.discard(ws)

    async def publicar_dato(self, fuente: str, valor: dict) -> None:
        self.datos[fuente] = valor
        await self.difundir({"tipo": "dato", "fuente": fuente, **valor})
