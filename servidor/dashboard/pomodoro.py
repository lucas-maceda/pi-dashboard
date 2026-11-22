"""Temporizador pomodoro compartido por todos los clientes.

El reloj se inyecta para poder probarlo sin esperar. Por defecto es monótono
(no salta si cambia la hora del sistema); el cliente solo usa la diferencia
entre `fin` y `ahora`, así que vale cualquier reloj coherente. Las fases son
"foco", "descanso" y "largo"; las duraciones van en minutos.
"""
from __future__ import annotations

import time
from typing import Callable


class Pomodoro:
    def __init__(self, duraciones: dict, reloj: Callable[[], float] = time.monotonic):
        self._reloj = reloj
        self.duraciones = dict(duraciones)
        self.fase = "foco"
        self.ciclos = 0
        self.corriendo = False
        self._fin: float | None = None
        self._restante = self._duracion()

    def _duracion(self) -> float:
        return self.duraciones[self.fase] * 60

    def restante(self) -> float:
        if self.corriendo:
            return max(0.0, self._fin - self._reloj())
        return self._restante

    def iniciar(self) -> None:
        if not self.corriendo:
            self._fin = self._reloj() + self._restante
            self.corriendo = True

    def pausar(self) -> None:
        if self.corriendo:
            self._restante = self.restante()
            self.corriendo = False
            self._fin = None

    def reiniciar(self) -> None:
        self.fase = "foco"
        self.ciclos = 0
        self.corriendo = False
        self._fin = None
        self._restante = self._duracion()

    def saltar(self) -> None:
        if self.fase == "foco":
            self.ciclos += 1
            self.fase = "largo" if self.ciclos % self.duraciones["cada"] == 0 else "descanso"
        else:
            self.fase = "foco"
        self.corriendo = False
        self._fin = None
        self._restante = self._duracion()

    def tick(self) -> bool:
        """Devuelve True si la fase ha terminado y se ha pasado a la siguiente."""
        if self.corriendo and self._reloj() >= self._fin:
            self.saltar()
            return True
        return False

    def cambiar_duraciones(self, duraciones: dict) -> None:
        """Solo reajusta la fase actual si está parada y sin empezar; si no, conserva lo que queda."""
        sin_empezar = not self.corriendo and self._restante == self._duracion()
        self.duraciones = dict(duraciones)
        if sin_empezar:
            self._restante = self._duracion()

    def estado(self) -> dict:
        return {
            "fase": self.fase,
            "corriendo": self.corriendo,
            "restante": round(self.restante(), 1),
            "fin": self._fin,
            "ciclos": self.ciclos,
            "duraciones": self.duraciones,
            "ahora": self._reloj(),
        }
