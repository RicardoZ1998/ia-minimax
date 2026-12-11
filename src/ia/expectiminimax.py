"""Minimax con decisiones aleatorias (Expectiminimax).

Recorre el árbol completo hasta el final de la partida: sin poda, sin corte por
profundidad y sin función de evaluación. Los valores son ``Fraction`` exactas.

    V(s) = utilidad(s)                              si la partida terminó
    V(s) = max_a  sum_r P(r) * V(s')                si juega el PNJ (MAX)
    V(s) = min_a  sum_r P(r) * V(s')                si juega la persona (MIN)
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB time: aquí se usa time.perf_counter para medir cuánto tarda el PNJ en decidir.
import time
# LIB dataclasses.dataclass: crea clases de datos (con __init__ automático).
# LIB dataclasses.field: permite dar un valor por defecto "fabricado" (default_factory) en un campo.
from dataclasses import dataclass, field
# LIB fractions.Fraction: valores exactos del árbol (1/2, -3/8) sin errores de decimales.
from fractions import Fraction
# LIB typing (Generic, Hashable, TypeVar): solo anotaciones de tipos, no cambian la ejecución.
from typing import Generic, Hashable, TypeVar

# Importa solo del contrato: el nombre PNJ y la clase base Juego (la IA no conoce reglas concretas).
from ..juego.contrato import PNJ, Juego

# LIB typing.TypeVar: "E" = tipo de estado (Hashable para poder usarlo como clave de la caché). Solo anotación.
E = TypeVar("E", bound=Hashable)
# LIB typing.TypeVar: "A" = tipo de acción. Solo anotación.
A = TypeVar("A", bound=Hashable)


# LIB dataclasses.dataclass: clase de datos mutable (sus números se van sumando durante la búsqueda).
@dataclass
# Cuenta los nodos recorridos por tipo.
class ContadorNodos:
    # Nodos MAX (juega el PNJ).
    max: int = 0
    # Nodos MIN (juega la persona).
    min: int = 0
    # Nodos de AZAR (después de escoger una acción).
    azar: int = 0
    # Nodos terminales (hojas: la partida terminó).
    terminal: int = 0

    # Propiedad calculada: total de nodos.
    @property
    def total(self) -> int:
        # Suma los cuatro tipos de nodo.
        return self.max + self.min + self.azar + self.terminal


# LIB dataclasses.dataclass(frozen=True): resultado inmutable de una decisión.
@dataclass(frozen=True)
# Resultado de decidir en un estado. Generic[A] = la acción puede ser de cualquier tipo A.
class Decision(Generic[A]):
    """Resultado de decidir en un estado.

    ``valores`` trae el valor de cada acción legal en el orden de las tablas.
    ``hubo_empate`` indica que otra acción tenía el mismo valor y se escogió la
    primera según ese orden.
    """

    # Acción escogida.
    accion: A
    # Valor exacto de la acción escogida.
    valor: Fraction
    # Lista (acción, valor) de todas las acciones legales.
    valores: list[tuple[A, Fraction]]
    # True si otra acción tenía el mismo mejor valor.
    hubo_empate: bool
    # LIB dataclasses.field(default_factory=...): crea un ContadorNodos nuevo para cada Decision.
    nodos: ContadorNodos = field(default_factory=ContadorNodos)
    # Tiempo en segundos que tardó la decisión.
    segundos: float = 0.0


# Motor de búsqueda completa. Generic[E, A] = funciona con cualquier juego que cumpla el contrato.
class Expectiminimax(Generic[E, A]):
    """Motor de búsqueda completa sobre cualquier juego que cumpla el contrato.

    Con ``usar_cache=True`` guarda el valor exacto de cada estado ya calculado.
    No cambia ningún valor (el valor de un estado no depende de cómo se llegó a
    él), pero los nodos de un estado ya guardado no se vuelven a recorrer ni a
    contar.
    """

    # Constructor: recibe el juego y si se usa caché.
    # [C1] MODIFICABLE: el valor por defecto usar_cache=False decide si el motor usa caché; ponerlo en True la activa.
    def __init__(self, juego: Juego[E, A], usar_cache: bool = False) -> None:
        # Guarda el juego con el que se va a razonar.
        self.juego = juego
        # Guarda si se usa caché.
        self.usar_cache = usar_cache
        # Caché: diccionario estado -> valor ya calculado (el estado es "hashable", por eso sirve de clave).
        self._cache: dict[E, Fraction] = {}
        # Contador de nodos recorridos.
        self.nodos = ContadorNodos()

    # Calcula el valor exacto de un estado (nodos MAX, MIN y terminales).
    def valor(self, estado: E) -> Fraction:
        # Si hay caché y el estado ya se calculó, devuelve el valor guardado sin recorrer nada.
        if self.usar_cache and estado in self._cache:
            # Valor guardado.
            return self._cache[estado]

        # Si la partida terminó, es un nodo terminal (hoja).
        if self.juego.es_terminal(estado):
            # Cuenta un nodo terminal.
            self.nodos.terminal += 1
            # El valor es la utilidad del juego (+1, 0 o -1) convertida a Fraction.
            resultado = Fraction(self.juego.utilidad(estado))
        # Si no terminó, es un nodo MAX o MIN.
        else:
            # Juega el PNJ -> nodo MAX; juega la persona -> nodo MIN.
            es_max = self.juego.jugador_actual(estado) == PNJ
            # Si es MAX...
            if es_max:
                # Cuenta un nodo MAX.
                self.nodos.max += 1
            # Si es MIN...
            else:
                # Cuenta un nodo MIN.
                self.nodos.min += 1
            # Calcula el valor de cada acción legal (cada una es un nodo de azar).
            valores = [self.valor_de_accion(estado, accion)
                       for accion in self.juego.acciones_legales(estado)]
            # MAX escoge el mayor valor; MIN escoge el menor.
            resultado = max(valores) if es_max else min(valores)

        # Si hay caché, guarda el valor de este estado.
        if self.usar_cache:
            # Guarda estado -> valor.
            self._cache[estado] = resultado
        # Devuelve el valor del estado.
        return resultado

    # Calcula el valor de una acción (nodo de AZAR): promedio ponderado de sus ramas.
    def valor_de_accion(self, estado: E, accion: A) -> Fraction:
        """Valor del nodo de AZAR: suma de cada rama por su probabilidad."""
        # Cuenta un nodo de azar.
        self.nodos.azar += 1
        # Suma de probabilidad * valor de cada rama.
        return sum(
            # Probabilidad de la rama por el valor recursivo del estado al que lleva.
            (rama.probabilidad * self.valor(rama.estado)
             # Ramas agrupadas y validadas del juego.
             for rama in self.juego.ramas(estado, accion)),
            # Valor inicial de la suma: Fraction(0), para que el resultado siga siendo Fraction exacta.
            Fraction(0),
        )

    # Decide la mejor acción en un estado de la partida real (la usa la consola, la GUI y los agentes).
    def decidir(self, estado: E) -> Decision[A]:
        """Valor de cada acción y la mejor para quien juega en ``estado``.

        El PNJ escoge el mayor valor y la persona el menor. Ante empate gana la
        primera acción en el orden de las tablas.
        """
        # No se decide en un estado terminal.
        if self.juego.es_terminal(estado):
            # Error si la partida ya terminó.
            raise ValueError("No hay decisión en un estado terminal.")

        # Reinicia el contador de nodos para esta decisión.
        self.nodos = ContadorNodos()
        # LIB time.perf_counter: reloj de alta precisión; marca el instante de inicio.
        inicio = time.perf_counter()

        # ¿Es nodo MAX (juega el PNJ)?
        es_max = self.juego.jugador_actual(estado) == PNJ
        # Si es MAX...
        if es_max:
            # Cuenta el nodo raíz como MAX.
            self.nodos.max += 1
        # Si es MIN...
        else:
            # Cuenta el nodo raíz como MIN.
            self.nodos.min += 1
        # Lista de pares (acción, valor) de todas las acciones legales, en el orden de las tablas.
        valores = [(accion, self.valor_de_accion(estado, accion))
                   for accion in self.juego.acciones_legales(estado)]

        # Mejor valor: el mayor si es MAX, el menor si es MIN.
        mejor = max(v for _, v in valores) if es_max else min(v for _, v in valores)
        # DESEMPATE: toma la PRIMERA acción de la lista que alcanza el mejor valor.
        # [C2] MODIFICABLE: aquí se cambia el criterio de desempate (por ejemplo tomar la última acción).
        accion = next(a for a, v in valores if v == mejor)
        # Hay empate si más de una acción alcanza el mejor valor.
        hubo_empate = sum(1 for _, v in valores if v == mejor) > 1

        # LIB time.perf_counter: segundos transcurridos desde "inicio".
        segundos = time.perf_counter() - inicio
        # Si hay caché, guarda también el valor del estado raíz.
        if self.usar_cache:
            # Guarda estado -> mejor valor.
            self._cache[estado] = mejor
        # Devuelve la decisión completa: acción, valor, todos los valores, empate, nodos y tiempo.
        return Decision(accion, mejor, valores, hubo_empate, self.nodos, segundos)
