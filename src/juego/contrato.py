"""Contrato común que implementa cada opción del juego.

El motor de IA solo conoce este contrato, nunca las reglas concretas de una opción.
Todas las probabilidades son ``Fraction`` exactas.
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB abc (ABC, abstractmethod): clase base que obliga a cada juego a implementar ciertos métodos.
from abc import ABC, abstractmethod
# LIB dataclasses.dataclass: genera automáticamente __init__, __eq__ y __hash__ de una clase de datos.
from dataclasses import dataclass
# LIB fractions.Fraction: probabilidades y valores exactos (1/4, 27/1024) sin errores de decimales.
from fractions import Fraction
# LIB typing: solo anotaciones de tipos (TYPE_CHECKING, Generic, Hashable, Iterable, Sequence, TypeVar).
from typing import TYPE_CHECKING, Generic, Hashable, Iterable, Sequence, TypeVar

# TYPE_CHECKING es False al ejecutar: este import solo lo usan los verificadores de tipos (evita imports circulares).
if TYPE_CHECKING:
    # Importa Dado solo para poder anotar el tipo del parámetro "dado" en Juego.aplicar.
    from .dados import Dado

# Nombre del jugador humano (nodo MIN).
PERSONA = "PERSONA"
# Nombre del jugador de la IA (nodo MAX).
PNJ = "PNJ"

# Número máximo de turnos de una partida (3 de la persona y 3 del PNJ).
# [C1] MODIFICABLE: si se requieren partidas más largas o cortas, se cambia este 6.
TURNOS_MAXIMOS = 6

# Valor de la utilidad cuando gana el PNJ.
# [C2] MODIFICABLE: si se requiere otra escala de utilidades (por ejemplo +10 / 0 / -10), se cambian estos tres.
GANA_PNJ = 1
# Valor de la utilidad en caso de empate.
EMPATE = 0
# Valor de la utilidad cuando gana la persona.
GANA_PERSONA = -1

# LIB typing.TypeVar: "E" representa el tipo de estado del juego (debe ser Hashable). Solo anotación.
E = TypeVar("E", bound=Hashable)
# LIB typing.TypeVar: "A" representa el tipo de acción del juego (debe ser Hashable). Solo anotación.
A = TypeVar("A", bound=Hashable)


# Error propio para distribuciones de probabilidad mal formadas.
class ErrorDeProbabilidad(ValueError):
    """La distribución de resultados de una acción no es exacta o no suma 1."""


# Error propio para acciones que no se pueden jugar.
class AccionIlegal(ValueError):
    """Se intentó jugar una acción que no está en ``acciones_legales``."""


# LIB dataclasses.dataclass(frozen=True): clase de datos inmutable y "hashable" (sirve como clave de la caché).
@dataclass(frozen=True)
# Una rama del nodo de azar. Generic[E] significa que el estado puede ser de cualquier tipo E.
class Resultado(Generic[E]):
    """Una rama de un nodo de azar.

    ``tirada`` describe lo que salió en el dado (por ejemplo ``"d4=3"``) y solo
    sirve para mostrarlo en consola; no forma parte del estado.
    """

    # Probabilidad exacta de esta rama.
    probabilidad: Fraction
    # Estado al que se llega si ocurre esta rama.
    estado: E
    # Texto que dice qué salió en el dado (solo para mostrar).
    tirada: str = ""


# Comprueba que una lista de resultados sea una distribución de probabilidad válida.
def validar_distribucion(resultados: Sequence[Resultado]) -> None:
    # Una acción debe tener al menos un resultado.
    if not resultados:
        # Si la lista está vacía, lanza error.
        raise ErrorDeProbabilidad("Una acción debe tener al menos un resultado.")
    # Acumulador de la suma de probabilidades, en Fraction exacta.
    total = Fraction(0)
    # Revisa cada resultado.
    for resultado in resultados:
        # Probabilidad de este resultado.
        p = resultado.probabilidad
        # Exige que sea Fraction (no float ni int) para garantizar exactitud.
        if type(p) is not Fraction:
            # Error si no es Fraction.
            raise ErrorDeProbabilidad(f"La probabilidad {p!r} no es Fraction.")
        # Una rama con probabilidad 0 o negativa no tiene sentido.
        if p <= 0:
            # Error si no es positiva.
            raise ErrorDeProbabilidad(f"La probabilidad {p} debe ser mayor que 0.")
        # Suma la probabilidad al total.
        total += p
    # Las probabilidades de todas las ramas deben sumar exactamente 1.
    if total != 1:
        # Error si no suman 1.
        raise ErrorDeProbabilidad(f"Las probabilidades suman {total}, no 1.")


# Junta las ramas que dejan el mismo estado (suma sus probabilidades).
def agrupar(resultados: Iterable[Resultado[E]]) -> list[Resultado[E]]:
    """Junta los resultados que dejan el mismo estado sumando sus probabilidades.

    Conserva el orden de primera aparición de cada estado.
    """
    # Diccionario estado -> probabilidad acumulada.
    probabilidades: dict[E, Fraction] = {}
    # Diccionario estado -> lista de textos de tirada (para mostrar "d6=4, d6=5, d6=6").
    tiradas: dict[E, list[str]] = {}
    # Recorre cada resultado sin agrupar.
    for resultado in resultados:
        # Si ya se vio ese estado...
        if resultado.estado in probabilidades:
            # ...suma su probabilidad a la que ya había.
            probabilidades[resultado.estado] += resultado.probabilidad
        # Si es la primera vez que aparece ese estado...
        else:
            # ...guarda su probabilidad inicial.
            probabilidades[resultado.estado] = resultado.probabilidad
            # ...y crea su lista de tiradas vacía.
            tiradas[resultado.estado] = []
        # Si el resultado trae texto de tirada...
        if resultado.tirada:
            # ...lo agrega a la lista de tiradas de ese estado.
            tiradas[resultado.estado].append(resultado.tirada)
    # Construye la lista final de resultados agrupados (un Resultado por estado distinto).
    return [
        # Probabilidad sumada, el estado, y las tiradas unidas por comas.
        Resultado(probabilidad, estado, ", ".join(tiradas[estado]))
        # Recorre cada estado con su probabilidad acumulada, en orden de primera aparición.
        for estado, probabilidad in probabilidades.items()
    ]


# LIB abc.ABC + typing.Generic: clase abstracta; no se puede usar directamente, hay que heredarla (Cripta, Guarida).
class Juego(ABC, Generic[E, A]):
    """Interfaz que implementa cada opción (cripta, puente, guarida).

    Los estados deben ser inmutables y comparables (``dataclass(frozen=True)``)
    e incluir el número de turno.
    """

    # Nombre del juego (cada opción lo redefine).
    nombre: str = ""
    # Nombre del personaje que controla la persona.
    nombre_persona: str = "Persona"
    # Nombre del personaje que controla el PNJ.
    nombre_pnj: str = "PNJ"

    # LIB abc.abstractmethod: obliga a cada opción a escribir este método (si no, Python da error al crearla).
    @abstractmethod
    # Devuelve el estado con el que empieza la partida.
    def estado_inicial(self) -> E:
        """Estado al comienzo de la partida (turno 1, juega la persona)."""

    # LIB abc.abstractmethod: método obligatorio.
    @abstractmethod
    # Dice a quién le toca jugar en un estado.
    def jugador_actual(self, estado: E) -> str:
        """``PERSONA`` (nodo MIN) o ``PNJ`` (nodo MAX)."""

    # LIB abc.abstractmethod: método obligatorio.
    @abstractmethod
    # Lista las acciones que se pueden jugar en un estado.
    def acciones_legales(self, estado: E) -> list[A]:
        """Acciones legales en el orden de las tablas del enunciado.

        Ese orden es la regla de desempate: ante valores iguales gana la primera.
        """

    # LIB abc.abstractmethod: método obligatorio.
    @abstractmethod
    # Devuelve todas las ramas del dado para una acción.
    def resultados(self, estado: E, accion: A) -> list[Resultado[E]]:
        """Resultados posibles de la acción con probabilidades exactas.

        Pueden venir sin agrupar (una entrada por cara del dado); ``ramas`` los
        agrupa para la IA. Una acción sin dado devuelve un solo resultado con
        probabilidad ``Fraction(1)``.
        """

    # LIB abc.abstractmethod: método obligatorio.
    @abstractmethod
    # Dice si la partida terminó.
    def es_terminal(self, estado: E) -> bool:
        """Alguien ganó, hubo empate o se completaron los 6 turnos."""

    # LIB abc.abstractmethod: método obligatorio.
    @abstractmethod
    # Valor final de un estado terminal (+1, 0 o -1).
    def utilidad(self, estado: E) -> int:
        """``GANA_PNJ`` (+1), ``EMPATE`` (0) o ``GANA_PERSONA`` (-1)."""

    # LIB abc.abstractmethod: método obligatorio.
    @abstractmethod
    # Convierte un estado en texto para mostrarlo.
    def describir(self, estado: E) -> str:
        """Texto legible del estado para la consola."""

    # Texto de una acción (por defecto, su str); una opción puede sobrescribirlo.
    def describir_accion(self, accion: A) -> str:
        # Convierte la acción en texto.
        return str(accion)

    # Devuelve el nombre del personaje según quién juega.
    def nombre_de(self, jugador: str) -> str:
        # Si es el PNJ devuelve el nombre del PNJ; si no, el de la persona.
        return self.nombre_pnj if jugador == PNJ else self.nombre_persona

    # Mensaje final de la partida (quién ganó).
    def describir_final(self, estado: E) -> str:
        """Quién ganó y por qué. Cada opción puede dar un motivo más preciso."""
        # Calcula la utilidad final.
        utilidad = self.utilidad(estado)
        # Si es +1, gana el PNJ.
        if utilidad == GANA_PNJ:
            # Mensaje de victoria del PNJ.
            return f"Gana {self.nombre_pnj}."
        # Si es -1, gana la persona.
        if utilidad == GANA_PERSONA:
            # Mensaje de victoria de la persona.
            return f"Gana {self.nombre_persona}."
        # Si no es ni +1 ni -1, es empate.
        return "Empate."

    # Puntuación del efecto inmediato de una jugada (solo para el agente voraz).
    def efecto_inmediato(self, antes: E, despues: E) -> Fraction | int:
        """Puntuación del efecto inmediato de una jugada para quien la hizo.

        Solo la usa el agente voraz. El motor Expectiminimax nunca la llama: no
        usa función de evaluación.
        """
        # Si una opción no la define, avisa con este error.
        raise NotImplementedError(f"{type(self).__name__} no define efecto_inmediato.")

    # Ramas del nodo de azar que usa la IA.
    def ramas(self, estado: E, accion: A) -> list[Resultado[E]]:
        """Ramas del nodo de azar que usa la IA: agrupadas y validadas."""
        # Agrupa los resultados que dejan el mismo estado.
        grupos = agrupar(self.resultados(estado, accion))
        # Verifica que las probabilidades sean Fraction, positivas y sumen 1.
        validar_distribucion(grupos)
        # Devuelve las ramas ya agrupadas.
        return grupos

    # Juega una acción en una partida real: tira el dado UNA vez.
    def aplicar(self, estado: E, accion: A, dado: Dado) -> Resultado[E]:
        """Juega la acción en una partida real tirando el dado una vez."""
        # No se puede jugar si la partida ya terminó.
        if self.es_terminal(estado):
            # Error: partida terminada.
            raise AccionIlegal("La partida ya terminó.")
        # La acción debe estar entre las legales.
        if accion not in self.acciones_legales(estado):
            # Error: acción no permitida.
            raise AccionIlegal(f"La acción {accion!r} no es legal en este estado.")
        # Obtiene todas las ramas posibles del dado.
        posibles = self.resultados(estado, accion)
        # Valida que las probabilidades sumen 1.
        validar_distribucion(posibles)
        # Sortea una rama con su probabilidad exacta y la devuelve.
        return dado.elegir(posibles)
