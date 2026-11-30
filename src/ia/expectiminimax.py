"""Minimax con decisiones aleatorias (Expectiminimax).

Recorre el árbol completo hasta el final de la partida: sin poda, sin corte por
profundidad y sin función de evaluación. Los valores son ``Fraction`` exactas.

    V(s) = utilidad(s)                              si la partida terminó
    V(s) = max_a  sum_r P(r) * V(s')                si juega el PNJ (MAX)
    V(s) = min_a  sum_r P(r) * V(s')                si juega la persona (MIN)
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Generic, Hashable, TypeVar

from ..juego.contrato import PNJ, Juego

E = TypeVar("E", bound=Hashable)
A = TypeVar("A", bound=Hashable)


@dataclass
class ContadorNodos:
    max: int = 0
    min: int = 0
    azar: int = 0
    terminal: int = 0

    @property
    def total(self) -> int:
        return self.max + self.min + self.azar + self.terminal


@dataclass(frozen=True)
class Decision(Generic[A]):
    """Resultado de decidir en un estado.

    ``valores`` trae el valor de cada acción legal en el orden de las tablas.
    ``hubo_empate`` indica que otra acción tenía el mismo valor y se escogió la
    primera según ese orden.
    """

    accion: A
    valor: Fraction
    valores: list[tuple[A, Fraction]]
    hubo_empate: bool
    nodos: ContadorNodos = field(default_factory=ContadorNodos)
    segundos: float = 0.0


class Expectiminimax(Generic[E, A]):
    """Motor de búsqueda completa sobre cualquier juego que cumpla el contrato.

    Con ``usar_cache=True`` guarda el valor exacto de cada estado ya calculado.
    No cambia ningún valor (el valor de un estado no depende de cómo se llegó a
    él), pero los nodos de un estado ya guardado no se vuelven a recorrer ni a
    contar.
    """

    def __init__(self, juego: Juego[E, A], usar_cache: bool = False) -> None:
        self.juego = juego
        self.usar_cache = usar_cache
        self._cache: dict[E, Fraction] = {}
        self.nodos = ContadorNodos()

    def valor(self, estado: E) -> Fraction:
        if self.usar_cache and estado in self._cache:
            return self._cache[estado]

        if self.juego.es_terminal(estado):
            self.nodos.terminal += 1
            resultado = Fraction(self.juego.utilidad(estado))
        else:
            es_max = self.juego.jugador_actual(estado) == PNJ
            if es_max:
                self.nodos.max += 1
            else:
                self.nodos.min += 1
            valores = [self.valor_de_accion(estado, accion)
                       for accion in self.juego.acciones_legales(estado)]
            resultado = max(valores) if es_max else min(valores)

        if self.usar_cache:
            self._cache[estado] = resultado
        return resultado

    def valor_de_accion(self, estado: E, accion: A) -> Fraction:
        """Valor del nodo de AZAR: suma de cada rama por su probabilidad."""
        self.nodos.azar += 1
        return sum(
            (rama.probabilidad * self.valor(rama.estado)
             for rama in self.juego.ramas(estado, accion)),
            Fraction(0),
        )

    def decidir(self, estado: E) -> Decision[A]:
        """Valor de cada acción y la mejor para quien juega en ``estado``.

        El PNJ escoge el mayor valor y la persona el menor. Ante empate gana la
        primera acción en el orden de las tablas.
        """
        if self.juego.es_terminal(estado):
            raise ValueError("No hay decisión en un estado terminal.")

        self.nodos = ContadorNodos()
        inicio = time.perf_counter()

        es_max = self.juego.jugador_actual(estado) == PNJ
        if es_max:
            self.nodos.max += 1
        else:
            self.nodos.min += 1
        valores = [(accion, self.valor_de_accion(estado, accion))
                   for accion in self.juego.acciones_legales(estado)]

        mejor = max(v for _, v in valores) if es_max else min(v for _, v in valores)
        accion = next(a for a, v in valores if v == mejor)
        hubo_empate = sum(1 for _, v in valores if v == mejor) > 1

        segundos = time.perf_counter() - inicio
        if self.usar_cache:
            self._cache[estado] = mejor
        return Decision(accion, mejor, valores, hubo_empate, self.nodos, segundos)
