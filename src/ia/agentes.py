"""Agentes que eligen acciones: minimax, voraz y al azar.

Todos sirven para cualquiera de los dos roles (persona o PNJ) y para cualquier
juego que cumpla el contrato.
"""

from __future__ import annotations

import random
import secrets
from abc import ABC, abstractmethod
from fractions import Fraction
from typing import Hashable

from ..juego.contrato import PNJ, Juego
from .expectiminimax import Decision, Expectiminimax

PESO_FINAL = 1000


class Agente(ABC):
    nombre: str = ""

    @abstractmethod
    def elegir_accion(self, juego: Juego, estado: Hashable) -> Hashable:
        """Acción legal que juega este agente en ``estado``."""


class AgenteMinimax(Agente):
    """Usa Expectiminimax: como PNJ maximiza y como persona minimiza el valor.

    ``ultima_decision`` guarda los valores, nodos y tiempo de la última jugada.
    """

    nombre = "Minimax"

    def __init__(self, usar_cache: bool = True) -> None:
        self.usar_cache = usar_cache
        self._motores: dict[Juego, Expectiminimax] = {}
        self.ultima_decision: Decision | None = None

    def motor(self, juego: Juego) -> Expectiminimax:
        if juego not in self._motores:
            self._motores[juego] = Expectiminimax(juego, usar_cache=self.usar_cache)
        return self._motores[juego]

    def elegir_accion(self, juego: Juego, estado: Hashable) -> Hashable:
        self.ultima_decision = self.motor(juego).decidir(estado)
        return self.ultima_decision.accion


class AgenteVoraz(Agente):
    """Solo mira el efecto inmediato de su acción, sin pensar en la respuesta del rival.

    Puntúa cada acción con el valor esperado exacto sobre las ramas del dado:
    si la rama termina la partida vale ±``PESO_FINAL`` según quién gane; si no,
    vale ``juego.efecto_inmediato``. Ante empate escoge la primera de la tabla.
    """

    nombre = "Voraz"

    def puntuaciones(self, juego: Juego, estado: Hashable) -> list[tuple[Hashable, Fraction]]:
        signo = 1 if juego.jugador_actual(estado) == PNJ else -1
        puntuaciones = []
        for accion in juego.acciones_legales(estado):
            total = Fraction(0)
            for rama in juego.ramas(estado, accion):
                if juego.es_terminal(rama.estado):
                    puntos = signo * juego.utilidad(rama.estado) * PESO_FINAL
                else:
                    puntos = juego.efecto_inmediato(estado, rama.estado)
                total += rama.probabilidad * puntos
            puntuaciones.append((accion, total))
        return puntuaciones

    def elegir_accion(self, juego: Juego, estado: Hashable) -> Hashable:
        puntuaciones = self.puntuaciones(juego, estado)
        mejor = max(p for _, p in puntuaciones)
        return next(a for a, p in puntuaciones if p == mejor)


class AgenteAzar(Agente):
    """Elige una acción legal al azar, con la misma probabilidad para todas."""

    nombre = "Azar"

    def __init__(self, semilla: int | None = None) -> None:
        self.semilla = secrets.randbelow(2**32) if semilla is None else semilla
        self._rng = random.Random(self.semilla)

    def elegir_accion(self, juego: Juego, estado: Hashable) -> Hashable:
        return self._rng.choice(juego.acciones_legales(estado))
