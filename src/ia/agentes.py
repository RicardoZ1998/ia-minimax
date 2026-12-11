"""Agentes que eligen acciones: minimax, voraz y al azar.

Todos sirven para cualquiera de los dos roles (persona o PNJ) y para cualquier
juego que cumpla el contrato.
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB random: aquí se usa random.Random, generador con semilla propia (misma semilla = mismas elecciones).
import random
# LIB secrets: aquí se usa secrets.randbelow para inventar una semilla cuando no se da ninguna.
import secrets
# LIB abc (ABC, abstractmethod): clase base que obliga a cada agente a implementar elegir_accion.
from abc import ABC, abstractmethod
# LIB fractions.Fraction: puntuaciones exactas del agente voraz.
from fractions import Fraction
# LIB typing.Hashable: solo anotación de tipos.
from typing import Hashable

# Importa solo del contrato: el nombre PNJ y la clase Juego.
from ..juego.contrato import PNJ, Juego
# Importa el motor Expectiminimax y el tipo de su resultado.
from .expectiminimax import Decision, Expectiminimax

# Valor que el agente voraz da a una rama que termina la partida (ganar +1000, perder -1000).
# [C1] MODIFICABLE: si se requiere otro peso para las jugadas que terminan la partida, se cambia el 1000.
PESO_FINAL = 1000


# LIB abc.ABC: clase abstracta; no se usa directamente, hay que heredarla (Minimax, Voraz, Azar).
class Agente(ABC):
    # Nombre del agente (cada uno lo redefine).
    nombre: str = ""

    # LIB abc.abstractmethod: cada agente debe escribir este método.
    @abstractmethod
    # Devuelve la acción que juega el agente en un estado.
    def elegir_accion(self, juego: Juego, estado: Hashable) -> Hashable:
        """Acción legal que juega este agente en ``estado``."""


# Agente que usa Expectiminimax (hereda de Agente).
class AgenteMinimax(Agente):
    """Usa Expectiminimax: como PNJ maximiza y como persona minimiza el valor.

    ``ultima_decision`` guarda los valores, nodos y tiempo de la última jugada.
    """

    # Nombre del agente.
    nombre = "Minimax"

    # Constructor: indica si usa caché (aquí por defecto True).
    # [C2] MODIFICABLE: el valor por defecto usar_cache=True hace al agente más rápido; en False recorre todo el árbol.
    def __init__(self, usar_cache: bool = True) -> None:
        # Guarda si usa caché.
        self.usar_cache = usar_cache
        # Un motor por juego (diccionario juego -> motor) para reutilizar la caché entre partidas.
        self._motores: dict[Juego, Expectiminimax] = {}
        # Última decisión calculada (para mostrar valores, nodos y tiempo).
        self.ultima_decision: Decision | None = None

    # Devuelve el motor de ese juego, creándolo si no existe.
    def motor(self, juego: Juego) -> Expectiminimax:
        # Si aún no hay motor para ese juego...
        if juego not in self._motores:
            # ...lo crea con la opción de caché del agente.
            self._motores[juego] = Expectiminimax(juego, usar_cache=self.usar_cache)
        # Devuelve el motor del juego.
        return self._motores[juego]

    # Escoge la acción usando Expectiminimax.
    def elegir_accion(self, juego: Juego, estado: Hashable) -> Hashable:
        # Decide y guarda la decisión completa (valores, nodos, tiempo).
        self.ultima_decision = self.motor(juego).decidir(estado)
        # Devuelve solo la acción escogida.
        return self.ultima_decision.accion


# Agente voraz: solo mira el efecto inmediato de su jugada.
class AgenteVoraz(Agente):
    """Solo mira el efecto inmediato de su acción, sin pensar en la respuesta del rival.

    Puntúa cada acción con el valor esperado exacto sobre las ramas del dado:
    si la rama termina la partida vale ±``PESO_FINAL`` según quién gane; si no,
    vale ``juego.efecto_inmediato``. Ante empate escoge la primera de la tabla.
    """

    # Nombre del agente.
    nombre = "Voraz"

    # Calcula la puntuación esperada de cada acción legal.
    def puntuaciones(self, juego: Juego, estado: Hashable) -> list[tuple[Hashable, Fraction]]:
        # Signo: +1 si juega el PNJ (le conviene utilidad positiva), -1 si juega la persona.
        signo = 1 if juego.jugador_actual(estado) == PNJ else -1
        # Lista donde se guardan los pares (acción, puntuación).
        puntuaciones = []
        # Recorre cada acción legal.
        for accion in juego.acciones_legales(estado):
            # Puntuación esperada de esta acción, en Fraction exacta.
            total = Fraction(0)
            # Recorre cada rama (resultado posible del dado).
            for rama in juego.ramas(estado, accion):
                # Si la rama termina la partida...
                if juego.es_terminal(rama.estado):
                    # ...vale +/- PESO_FINAL según gane o pierda quien juega.
                    puntos = signo * juego.utilidad(rama.estado) * PESO_FINAL
                # Si la partida sigue...
                else:
                    # ...vale el efecto inmediato definido en cada opción.
                    puntos = juego.efecto_inmediato(estado, rama.estado)
                # Suma probabilidad * puntos (valor esperado).
                total += rama.probabilidad * puntos
            # Guarda el par (acción, puntuación esperada).
            puntuaciones.append((accion, total))
        # Devuelve todas las puntuaciones.
        return puntuaciones

    # Escoge la acción de mayor puntuación.
    def elegir_accion(self, juego: Juego, estado: Hashable) -> Hashable:
        # Calcula la puntuación de cada acción.
        puntuaciones = self.puntuaciones(juego, estado)
        # Mejor puntuación.
        mejor = max(p for _, p in puntuaciones)
        # DESEMPATE: toma la primera acción de la tabla con la mejor puntuación.
        return next(a for a, p in puntuaciones if p == mejor)


# Agente que juega al azar.
class AgenteAzar(Agente):
    """Elige una acción legal al azar, con la misma probabilidad para todas."""

    # Nombre del agente.
    nombre = "Azar"

    # Constructor: semilla opcional.
    def __init__(self, semilla: int | None = None) -> None:
        # Si no hay semilla, inventa una de 32 bits con secrets.randbelow; si hay, la usa.
        self.semilla = secrets.randbelow(2**32) if semilla is None else semilla
        # LIB random.Random: generador propio con esa semilla (misma semilla = mismas elecciones).
        self._rng = random.Random(self.semilla)

    # Escoge una acción legal al azar.
    def elegir_accion(self, juego: Juego, estado: Hashable) -> Hashable:
        # LIB random.Random.choice: elige un elemento de la lista con igual probabilidad.
        return self._rng.choice(juego.acciones_legales(estado))
