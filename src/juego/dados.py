"""Distribuciones exactas de los dados y generador con semilla para partidas reales.

Las distribuciones son las que usa la IA. ``Dado`` solo se usa para tirar el dado
en una partida real o simulada; la IA nunca muestrea.
"""

# LIB __future__.annotations: permite usar tipos modernos ("int | None", "dict[int, Fraction]") sin problemas;
# solo afecta a las anotaciones, no cambia la ejecución.
from __future__ import annotations

# LIB math: módulo de matemáticas; aquí se usa math.lcm (mínimo común múltiplo) en Dado.elegir.
import math
# LIB random: aquí se usa random.Random, un generador de números con semilla propia (misma semilla = mismas tiradas).
import random
# LIB secrets: generador seguro del sistema operativo; aquí se usa secrets.randbelow para inventar una semilla.
import secrets
# LIB fractions.Fraction: guarda probabilidades exactas (1/4, 1/6) sin errores de decimales.
from fractions import Fraction
# LIB typing (Protocol, Sequence, TypeVar): solo anotaciones de tipos, no cambian la ejecución.
from typing import Protocol, Sequence, TypeVar


# Crea la distribución exacta de un dado de "caras" caras: {cara: probabilidad}.
def distribucion(caras: int) -> dict[int, Fraction]:
    # Un dado sin caras no existe: si caras es menor que 1 se avisa con un error.
    if caras < 1:
        # Lanza el error con un mensaje claro.
        raise ValueError("Un dado necesita al menos una cara.")
    # Probabilidad de cada cara: 1/caras como Fraction exacta (d6 -> 1/6).
    p = Fraction(1, caras)
    # Devuelve un diccionario {1: p, 2: p, ..., caras: p}.
    return {cara: p for cara in range(1, caras + 1)}


# Dado de 4 caras (d4): lo usan Espada, Rayo, Poción y Drenar vida.
# [C1] MODIFICABLE: si se requiere otro dado (d8, d10...), se cambia el 4 por el número de caras.
def d4() -> dict[int, Fraction]:
    # Cada cara 1..4 con probabilidad 1/4.
    return distribucion(4)


# Dado de 6 caras (d6): lo usan Golpe sagrado, Maldición, Caminar, Atrapar y Lanzar red.
# [C2] MODIFICABLE: si se requiere cambiar el dado de 6 caras, se cambia el 6 por otro valor.
def d6() -> dict[int, Fraction]:
    # Cada cara 1..6 con probabilidad 1/6.
    return distribucion(6)


# Dado "d4 + bono": un d4 al que se le suma un número fijo (la Poción usa d4 + 2).
def d4_mas(bono: int) -> dict[int, Fraction]:
    """«d4 + bono»: por ejemplo ``d4_mas(2)`` da 3, 4, 5 o 6 con 1/4 cada uno."""
    # Recorre cada cara del d4 y le suma el bono; la probabilidad (1/4) no cambia.
    return {cara + bono: p for cara, p in d4().items()}


# Probabilidad de sacar un número mínimo o más en un dado.
def probabilidad_n_o_mas(caras: int, minimo: int) -> Fraction:
    """Probabilidad de sacar ``minimo`` o más en un dado de ``caras`` caras."""
    # Valida que el mínimo esté entre 1 y el número de caras.
    if not 1 <= minimo <= caras:
        # Si no es válido, lanza un error con el rango permitido.
        raise ValueError(f"El mínimo debe estar entre 1 y {caras}.")
    # Casos favorables / casos totales. Ej.: d6 con 4 o más -> (6-4+1)/6 = 3/6 = 1/2.
    return Fraction(caras - minimo + 1, caras)


# Probabilidad de sacar un número máximo o menos en un dado.
def probabilidad_n_o_menos(caras: int, maximo: int) -> Fraction:
    """Probabilidad de sacar ``maximo`` o menos en un dado de ``caras`` caras."""
    # Valida que el máximo esté entre 1 y el número de caras.
    if not 1 <= maximo <= caras:
        # Si no es válido, lanza un error con el rango permitido.
        raise ValueError(f"El máximo debe estar entre 1 y {caras}.")
    # Casos favorables / casos totales. Ej.: d6 con 2 o menos -> 2/6 = 1/3.
    return Fraction(maximo, caras)


# Devuelve (probabilidad de éxito, probabilidad de fallo) para "d6: N o más".
def d6_n_o_mas(minimo: int) -> tuple[Fraction, Fraction]:
    """«d6: N o más» como ``(probabilidad de éxito, probabilidad de fallo)``."""
    # Probabilidad de que el d6 saque "minimo" o más.
    exito = probabilidad_n_o_mas(6, minimo)
    # El fallo es el complemento: 1 - éxito (sigue siendo Fraction exacta).
    return exito, 1 - exito


# Define un "molde" (Protocol): cualquier objeto que tenga el atributo "probabilidad" sirve.
class _ConProbabilidad(Protocol):
    # LIB typing.Protocol: solo tipado; dice que el objeto debe tener una probabilidad de tipo Fraction.
    probabilidad: Fraction


# LIB typing.TypeVar: variable de tipo; "T" es "cualquier objeto con probabilidad". Solo anotación.
T = TypeVar("T", bound=_ConProbabilidad)


# Clase que tira los dados de las partidas reales (consola, GUI y experimentos). La IA NO la usa.
class Dado:
    """Generador de tiradas reproducible a partir de una semilla."""

    # Constructor: recibe una semilla opcional.
    def __init__(self, semilla: int | None = None) -> None:
        # Si no hay semilla, se inventa una de 32 bits con secrets.randbelow; si hay, se usa la dada.
        self.semilla = secrets.randbelow(2**32) if semilla is None else semilla
        # LIB random.Random: generador propio con esa semilla; misma semilla -> mismas tiradas.
        self._rng = random.Random(self.semilla)

    # Tira un dado de "caras" caras y devuelve el número que salió.
    def tirar(self, caras: int) -> int:
        # Entero al azar entre 1 y caras (ambos incluidos).
        return self._rng.randint(1, caras)

    # Elige UN resultado de una lista según sus probabilidades exactas.
    def elegir(self, resultados: Sequence[T]) -> T:
        """Elige un resultado según sus probabilidades exactas.

        Usa aritmética entera sobre el denominador común, así que cada resultado
        sale exactamente con su probabilidad.
        """
        # Si la lista está vacía no hay nada que elegir.
        if not resultados:
            # Lanza el error.
            raise ValueError("No hay resultados para elegir.")
        # LIB math.lcm: mínimo común múltiplo de todos los denominadores (ej.: 1/4 y 1/6 -> 12).
        denominador = math.lcm(*(r.probabilidad.denominator for r in resultados))
        # Sortea un entero entre 0 y denominador-1 (cada entero es un "pedazo" igual de probable).
        objetivo = self._rng.randrange(denominador)
        # Contador de pedazos acumulados.
        acumulado = 0
        # Recorre los resultados en orden.
        for resultado in resultados:
            # Probabilidad exacta de este resultado.
            p = resultado.probabilidad
            # Suma cuántos pedazos le tocan a este resultado (probabilidad expresada sobre el denominador común).
            acumulado += p.numerator * (denominador // p.denominator)
            # Si el número sorteado cae dentro de los pedazos acumulados, este es el resultado elegido.
            if objetivo < acumulado:
                # Devuelve el resultado elegido.
                return resultado
        # Solo se llega aquí si las probabilidades no sumaban 1.
        raise ValueError("Las probabilidades no suman 1.")
