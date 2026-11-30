"""Distribuciones exactas de los dados y generador con semilla para partidas reales.

Las distribuciones son las que usa la IA. ``Dado`` solo se usa para tirar el dado
en una partida real o simulada; la IA nunca muestrea.
"""

from __future__ import annotations

import math
import random
import secrets
from fractions import Fraction
from typing import Protocol, Sequence, TypeVar


def distribucion(caras: int) -> dict[int, Fraction]:
    if caras < 1:
        raise ValueError("Un dado necesita al menos una cara.")
    p = Fraction(1, caras)
    return {cara: p for cara in range(1, caras + 1)}


def d4() -> dict[int, Fraction]:
    return distribucion(4)


def d6() -> dict[int, Fraction]:
    return distribucion(6)


def d4_mas(bono: int) -> dict[int, Fraction]:
    """«d4 + bono»: por ejemplo ``d4_mas(2)`` da 3, 4, 5 o 6 con 1/4 cada uno."""
    return {cara + bono: p for cara, p in d4().items()}


def probabilidad_n_o_mas(caras: int, minimo: int) -> Fraction:
    """Probabilidad de sacar ``minimo`` o más en un dado de ``caras`` caras."""
    if not 1 <= minimo <= caras:
        raise ValueError(f"El mínimo debe estar entre 1 y {caras}.")
    return Fraction(caras - minimo + 1, caras)


def probabilidad_n_o_menos(caras: int, maximo: int) -> Fraction:
    """Probabilidad de sacar ``maximo`` o menos en un dado de ``caras`` caras."""
    if not 1 <= maximo <= caras:
        raise ValueError(f"El máximo debe estar entre 1 y {caras}.")
    return Fraction(maximo, caras)


def d6_n_o_mas(minimo: int) -> tuple[Fraction, Fraction]:
    """«d6: N o más» como ``(probabilidad de éxito, probabilidad de fallo)``."""
    exito = probabilidad_n_o_mas(6, minimo)
    return exito, 1 - exito


class _ConProbabilidad(Protocol):
    probabilidad: Fraction


T = TypeVar("T", bound=_ConProbabilidad)


class Dado:
    """Generador de tiradas reproducible a partir de una semilla."""

    def __init__(self, semilla: int | None = None) -> None:
        self.semilla = secrets.randbelow(2**32) if semilla is None else semilla
        self._rng = random.Random(self.semilla)

    def tirar(self, caras: int) -> int:
        return self._rng.randint(1, caras)

    def elegir(self, resultados: Sequence[T]) -> T:
        """Elige un resultado según sus probabilidades exactas.

        Usa aritmética entera sobre el denominador común, así que cada resultado
        sale exactamente con su probabilidad.
        """
        if not resultados:
            raise ValueError("No hay resultados para elegir.")
        denominador = math.lcm(*(r.probabilidad.denominator for r in resultados))
        objetivo = self._rng.randrange(denominador)
        acumulado = 0
        for resultado in resultados:
            p = resultado.probabilidad
            acumulado += p.numerator * (denominador // p.denominator)
            if objetivo < acumulado:
                return resultado
        raise ValueError("Las probabilidades no suman 1.")
