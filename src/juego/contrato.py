"""Contrato común que implementa cada opción del juego.

El motor de IA solo conoce este contrato, nunca las reglas concretas de una opción.
Todas las probabilidades son ``Fraction`` exactas.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from fractions import Fraction
from typing import TYPE_CHECKING, Generic, Hashable, Iterable, Sequence, TypeVar

if TYPE_CHECKING:
    from .dados import Dado

PERSONA = "PERSONA"
PNJ = "PNJ"

TURNOS_MAXIMOS = 6

GANA_PNJ = 1
EMPATE = 0
GANA_PERSONA = -1

E = TypeVar("E", bound=Hashable)
A = TypeVar("A", bound=Hashable)


class ErrorDeProbabilidad(ValueError):
    """La distribución de resultados de una acción no es exacta o no suma 1."""


class AccionIlegal(ValueError):
    """Se intentó jugar una acción que no está en ``acciones_legales``."""


@dataclass(frozen=True)
class Resultado(Generic[E]):
    """Una rama de un nodo de azar.

    ``tirada`` describe lo que salió en el dado (por ejemplo ``"d4=3"``) y solo
    sirve para mostrarlo en consola; no forma parte del estado.
    """

    probabilidad: Fraction
    estado: E
    tirada: str = ""


def validar_distribucion(resultados: Sequence[Resultado]) -> None:
    if not resultados:
        raise ErrorDeProbabilidad("Una acción debe tener al menos un resultado.")
    total = Fraction(0)
    for resultado in resultados:
        p = resultado.probabilidad
        if type(p) is not Fraction:
            raise ErrorDeProbabilidad(f"La probabilidad {p!r} no es Fraction.")
        if p <= 0:
            raise ErrorDeProbabilidad(f"La probabilidad {p} debe ser mayor que 0.")
        total += p
    if total != 1:
        raise ErrorDeProbabilidad(f"Las probabilidades suman {total}, no 1.")


def agrupar(resultados: Iterable[Resultado[E]]) -> list[Resultado[E]]:
    """Junta los resultados que dejan el mismo estado sumando sus probabilidades.

    Conserva el orden de primera aparición de cada estado.
    """
    probabilidades: dict[E, Fraction] = {}
    tiradas: dict[E, list[str]] = {}
    for resultado in resultados:
        if resultado.estado in probabilidades:
            probabilidades[resultado.estado] += resultado.probabilidad
        else:
            probabilidades[resultado.estado] = resultado.probabilidad
            tiradas[resultado.estado] = []
        if resultado.tirada:
            tiradas[resultado.estado].append(resultado.tirada)
    return [
        Resultado(probabilidad, estado, ", ".join(tiradas[estado]))
        for estado, probabilidad in probabilidades.items()
    ]


class Juego(ABC, Generic[E, A]):
    """Interfaz que implementa cada opción (cripta, puente, guarida).

    Los estados deben ser inmutables y comparables (``dataclass(frozen=True)``)
    e incluir el número de turno.
    """

    nombre: str = ""
    nombre_persona: str = "Persona"
    nombre_pnj: str = "PNJ"

    @abstractmethod
    def estado_inicial(self) -> E:
        """Estado al comienzo de la partida (turno 1, juega la persona)."""

    @abstractmethod
    def jugador_actual(self, estado: E) -> str:
        """``PERSONA`` (nodo MIN) o ``PNJ`` (nodo MAX)."""

    @abstractmethod
    def acciones_legales(self, estado: E) -> list[A]:
        """Acciones legales en el orden de las tablas del enunciado.

        Ese orden es la regla de desempate: ante valores iguales gana la primera.
        """

    @abstractmethod
    def resultados(self, estado: E, accion: A) -> list[Resultado[E]]:
        """Resultados posibles de la acción con probabilidades exactas.

        Pueden venir sin agrupar (una entrada por cara del dado); ``ramas`` los
        agrupa para la IA. Una acción sin dado devuelve un solo resultado con
        probabilidad ``Fraction(1)``.
        """

    @abstractmethod
    def es_terminal(self, estado: E) -> bool:
        """Alguien ganó, hubo empate o se completaron los 6 turnos."""

    @abstractmethod
    def utilidad(self, estado: E) -> int:
        """``GANA_PNJ`` (+1), ``EMPATE`` (0) o ``GANA_PERSONA`` (-1)."""

    @abstractmethod
    def describir(self, estado: E) -> str:
        """Texto legible del estado para la consola."""

    def describir_accion(self, accion: A) -> str:
        return str(accion)

    def nombre_de(self, jugador: str) -> str:
        return self.nombre_pnj if jugador == PNJ else self.nombre_persona

    def describir_final(self, estado: E) -> str:
        """Quién ganó y por qué. Cada opción puede dar un motivo más preciso."""
        utilidad = self.utilidad(estado)
        if utilidad == GANA_PNJ:
            return f"Gana {self.nombre_pnj}."
        if utilidad == GANA_PERSONA:
            return f"Gana {self.nombre_persona}."
        return "Empate."

    def efecto_inmediato(self, antes: E, despues: E) -> Fraction | int:
        """Puntuación del efecto inmediato de una jugada para quien la hizo.

        Solo la usa el agente voraz. El motor Expectiminimax nunca la llama: no
        usa función de evaluación.
        """
        raise NotImplementedError(f"{type(self).__name__} no define efecto_inmediato.")

    def ramas(self, estado: E, accion: A) -> list[Resultado[E]]:
        """Ramas del nodo de azar que usa la IA: agrupadas y validadas."""
        grupos = agrupar(self.resultados(estado, accion))
        validar_distribucion(grupos)
        return grupos

    def aplicar(self, estado: E, accion: A, dado: Dado) -> Resultado[E]:
        """Juega la acción en una partida real tirando el dado una vez."""
        if self.es_terminal(estado):
            raise AccionIlegal("La partida ya terminó.")
        if accion not in self.acciones_legales(estado):
            raise AccionIlegal(f"La acción {accion!r} no es legal en este estado.")
        posibles = self.resultados(estado, accion)
        validar_distribucion(posibles)
        return dado.elegir(posibles)
