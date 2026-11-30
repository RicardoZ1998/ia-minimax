"""Opción 3: La guarida del dragón.

El pícaro (persona) roba tesoros mientras el guardián (PNJ) intenta atraparlo.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, replace
from fractions import Fraction

from .contrato import (
    GANA_PERSONA,
    GANA_PNJ,
    PERSONA,
    PNJ,
    TURNOS_MAXIMOS,
    AccionIlegal,
    Juego,
    Resultado,
)
from .dados import d6

MAPA: dict[int, tuple[int, ...]] = {
    1: (2, 3),
    2: (1, 4),
    3: (1, 4),
    4: (2, 3, 5),
    5: (4,),
}
TESOROS: dict[int, int] = {1: 0, 2: 2, 3: 1, 4: 1, 5: 1}

SALA_INICIAL_PICARO = 1
SALA_INICIAL_GUARDIAN = 3
RUIDO_DRAGON = 3
TESORO_PARA_GANAR = 3

MAXIMO_RUIDO_CAMINAR = 2
MINIMO_ATRAPAR = {False: 3, True: 5}
MINIMO_RED = {False: 4, True: 6}

CAMINAR = "Caminar"
CORRER = "Correr"
ESCONDERSE = "Esconderse"
PATRULLAR = "Patrullar"
ATRAPAR = "Atrapar"
LANZAR_RED = "Lanzar red"
ESPERAR = "Esperar"


def distancias_desde(mapa: dict[int, tuple[int, ...]], origen: int) -> dict[int, int]:
    """Largo del camino más corto desde ``origen`` hasta cada sala."""
    distancias = {origen: 0}
    pendientes = deque([origen])
    while pendientes:
        sala = pendientes.popleft()
        for vecina in mapa[sala]:
            if vecina not in distancias:
                distancias[vecina] = distancias[sala] + 1
                pendientes.append(vecina)
    return distancias


def salas_a_distancia(mapa: dict[int, tuple[int, ...]], origen: int, distancia: int) -> tuple[int, ...]:
    """Salas cuyo camino más corto desde ``origen`` mide exactamente ``distancia``."""
    return tuple(sorted(s for s, d in distancias_desde(mapa, origen).items() if d == distancia))


DISTANCIAS: dict[int, dict[int, int]] = {sala: distancias_desde(MAPA, sala) for sala in MAPA}
A_DOS_PASOS: dict[int, tuple[int, ...]] = {sala: salas_a_distancia(MAPA, sala, 2) for sala in MAPA}


@dataclass(frozen=True)
class AccionGuarida:
    nombre: str
    sala: int | None = None

    def __str__(self) -> str:
        return f"{self.nombre} a la sala {self.sala}" if self.sala is not None else self.nombre


@dataclass(frozen=True)
class EstadoGuarida:
    """``turno`` va de 1 a 6; vale 7 cuando ya se jugaron los 6 turnos."""

    turno: int
    sala_picaro: int
    sala_guardian: int
    ruido: int = 0
    tesoros_recogidos: frozenset[int] = frozenset()
    escondido: bool = False
    capturado: bool = False

    @property
    def puntos_tesoro(self) -> int:
        return sum(TESOROS[sala] for sala in self.tesoros_recogidos)


def llegar(estado: EstadoGuarida, sala: int) -> EstadoGuarida:
    """El pícaro entra a ``sala``: deja de estar escondido y recoge el tesoro si queda."""
    recogidos = estado.tesoros_recogidos
    if TESOROS[sala] > 0:
        recogidos = recogidos | {sala}
    return replace(estado, sala_picaro=sala, tesoros_recogidos=recogidos, escondido=False)


class Guarida(Juego[EstadoGuarida, AccionGuarida]):
    nombre = "La guarida del dragón"
    nombre_persona = "Pícaro"
    nombre_pnj = "Guardián"

    def estado_inicial(self) -> EstadoGuarida:
        return EstadoGuarida(turno=1, sala_picaro=SALA_INICIAL_PICARO,
                             sala_guardian=SALA_INICIAL_GUARDIAN)

    def jugador_actual(self, estado: EstadoGuarida) -> str:
        return PERSONA if estado.turno % 2 == 1 else PNJ

    def acciones_legales(self, estado: EstadoGuarida) -> list[AccionGuarida]:
        if self.es_terminal(estado):
            return []
        if self.jugador_actual(estado) == PERSONA:
            return (
                [AccionGuarida(CAMINAR, sala) for sala in MAPA[estado.sala_picaro]]
                + [AccionGuarida(CORRER, sala) for sala in A_DOS_PASOS[estado.sala_picaro]]
                + [AccionGuarida(ESCONDERSE)]
            )
        acciones = [AccionGuarida(PATRULLAR, sala) for sala in MAPA[estado.sala_guardian]]
        if estado.sala_picaro == estado.sala_guardian:
            acciones.append(AccionGuarida(ATRAPAR))
        if estado.sala_picaro in MAPA[estado.sala_guardian]:
            acciones.append(AccionGuarida(LANZAR_RED))
        acciones.append(AccionGuarida(ESPERAR))
        return acciones

    def resultados(self, estado: EstadoGuarida,
                   accion: AccionGuarida) -> list[Resultado[EstadoGuarida]]:
        jugador = self.jugador_actual(estado)
        siguiente = replace(estado, turno=estado.turno + 1)

        if jugador == PERSONA and accion.nombre == CAMINAR:
            destino = llegar(siguiente, accion.sala)
            return [
                Resultado(
                    p,
                    replace(destino, ruido=destino.ruido + 1)
                    if cara <= MAXIMO_RUIDO_CAMINAR else destino,
                    f"d6={cara}",
                )
                for cara, p in d6().items()
            ]

        if jugador == PERSONA and accion.nombre == CORRER:
            destino = llegar(siguiente, accion.sala)
            return [Resultado(Fraction(1), replace(destino, ruido=destino.ruido + 1), "sin dado")]

        if jugador == PERSONA and accion.nombre == ESCONDERSE:
            return [Resultado(Fraction(1), replace(siguiente, escondido=True), "sin dado")]

        if jugador == PNJ and accion.nombre == PATRULLAR:
            return [Resultado(Fraction(1), replace(siguiente, sala_guardian=accion.sala),
                              "sin dado")]

        if jugador == PNJ and accion.nombre in (ATRAPAR, LANZAR_RED):
            minimos = MINIMO_ATRAPAR if accion.nombre == ATRAPAR else MINIMO_RED
            minimo = minimos[estado.escondido]
            return [
                Resultado(p, replace(siguiente, capturado=True) if cara >= minimo else siguiente,
                          f"d6={cara}")
                for cara, p in d6().items()
            ]

        if jugador == PNJ and accion.nombre == ESPERAR:
            return [Resultado(Fraction(1), siguiente, "sin dado")]

        raise AccionIlegal(f"«{accion}» no es una acción de {jugador}.")

    def es_terminal(self, estado: EstadoGuarida) -> bool:
        return (
            estado.capturado
            or estado.ruido >= RUIDO_DRAGON
            or estado.turno > TURNOS_MAXIMOS
        )

    def utilidad(self, estado: EstadoGuarida) -> int:
        if not self.es_terminal(estado):
            raise ValueError("La partida no ha terminado.")
        if estado.capturado or estado.ruido >= RUIDO_DRAGON:
            return GANA_PNJ
        return GANA_PERSONA if estado.puntos_tesoro >= TESORO_PARA_GANAR else GANA_PNJ

    def describir_final(self, estado: EstadoGuarida) -> str:
        if estado.capturado:
            return "Gana el guardián: capturó al pícaro."
        if estado.ruido >= RUIDO_DRAGON:
            return f"Gana el guardián: el ruido llegó a {RUIDO_DRAGON} y despertó al dragón."
        puntos = estado.puntos_tesoro
        if puntos >= TESORO_PARA_GANAR:
            return f"Gana el pícaro: escapó con {puntos} puntos de tesoro."
        return (f"Gana el guardián: el pícaro solo juntó {puntos} puntos de tesoro"
                f" (necesitaba {TESORO_PARA_GANAR}).")

    def efecto_inmediato(self, antes: EstadoGuarida, despues: EstadoGuarida) -> int:
        """Pícaro: tesoro ganado menos ruido hecho. Guardián: cuánto se acercó al pícaro."""
        if self.jugador_actual(antes) == PERSONA:
            return (despues.puntos_tesoro - antes.puntos_tesoro) - (despues.ruido - antes.ruido)
        return (DISTANCIAS[antes.sala_guardian][antes.sala_picaro]
                - DISTANCIAS[despues.sala_guardian][despues.sala_picaro])

    def describir(self, estado: EstadoGuarida) -> str:
        turno = min(estado.turno, TURNOS_MAXIMOS)
        picaro = f"Pícaro en sala {estado.sala_picaro}"
        if estado.escondido:
            picaro += " [escondido]"
        if estado.capturado:
            picaro += " [capturado]"
        recogidos = ", ".join(str(s) for s in sorted(estado.tesoros_recogidos)) or "ninguno"
        return (
            f"Turno {turno}/{TURNOS_MAXIMOS} | {picaro} | Guardián en sala {estado.sala_guardian}"
            f" | Ruido {estado.ruido}/{RUIDO_DRAGON}"
            f" | Tesoro {estado.puntos_tesoro}/{TESORO_PARA_GANAR} (salas: {recogidos})"
        )
