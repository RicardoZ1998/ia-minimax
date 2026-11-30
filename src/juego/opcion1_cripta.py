"""Opción 1: La cripta del nigromante.

Duelo sin movimiento: el paladín (persona) contra el nigromante (PNJ).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction

from .contrato import (
    EMPATE,
    GANA_PERSONA,
    GANA_PNJ,
    PERSONA,
    PNJ,
    TURNOS_MAXIMOS,
    AccionIlegal,
    Juego,
    Resultado,
)
from .dados import d4, d6

PV_PALADIN = 12
PV_NIGROMANTE = 11
REDUCCION_ESCUDO = 3
MINIMO_GOLPE = 4
DANO_GOLPE = 6
BONO_POCION = 2

ESPADA = "Espada"
GOLPE_SAGRADO = "Golpe sagrado"
ESCUDO = "Escudo"
POCION = "Poción"
RAYO = "Rayo"
MALDICION = "Maldición"
DRENAR_VIDA = "Drenar vida"


@dataclass(frozen=True)
class EstadoCripta:
    """``turno`` va de 1 a 6; vale 7 cuando ya se jugaron los 6 turnos."""

    turno: int
    pv_paladin: int
    pv_nigromante: int
    escudo_paladin: bool = False
    escudo_nigromante: bool = False
    pocion_usada: bool = False
    drenar_usado: bool = False


def ventaja_del_paladin(estado: EstadoCripta) -> int:
    """PV del paladín menos PV del nigromante; un escudo activo cuenta como 3 PV."""
    return (
        estado.pv_paladin + REDUCCION_ESCUDO * estado.escudo_paladin
        - estado.pv_nigromante - REDUCCION_ESCUDO * estado.escudo_nigromante
    )


def recibir_dano(pv: int, escudo: bool, dano: int) -> tuple[int, bool]:
    """PV y escudo que quedan tras recibir ``dano``.

    El escudo solo se gasta si llega daño (una Maldición fallida no lo gasta).
    """
    if dano > 0 and escudo:
        dano = max(0, dano - REDUCCION_ESCUDO)
        escudo = False
    return max(0, pv - dano), escudo


class Cripta(Juego[EstadoCripta, str]):
    nombre = "La cripta del nigromante"
    nombre_persona = "Paladín"
    nombre_pnj = "Nigromante"

    def estado_inicial(self) -> EstadoCripta:
        return EstadoCripta(turno=1, pv_paladin=PV_PALADIN, pv_nigromante=PV_NIGROMANTE)

    def jugador_actual(self, estado: EstadoCripta) -> str:
        return PERSONA if estado.turno % 2 == 1 else PNJ

    def acciones_legales(self, estado: EstadoCripta) -> list[str]:
        if self.es_terminal(estado):
            return []
        if self.jugador_actual(estado) == PERSONA:
            acciones = [ESPADA, GOLPE_SAGRADO]
            if not estado.escudo_paladin:
                acciones.append(ESCUDO)
            if not estado.pocion_usada:
                acciones.append(POCION)
        else:
            acciones = [RAYO, MALDICION]
            if not estado.escudo_nigromante:
                acciones.append(ESCUDO)
            if not estado.drenar_usado:
                acciones.append(DRENAR_VIDA)
        return acciones

    def resultados(self, estado: EstadoCripta, accion: str) -> list[Resultado[EstadoCripta]]:
        jugador = self.jugador_actual(estado)
        siguiente = replace(estado, turno=estado.turno + 1)

        if accion == ESCUDO:
            if jugador == PERSONA:
                siguiente = replace(siguiente, escudo_paladin=True)
            else:
                siguiente = replace(siguiente, escudo_nigromante=True)
            return [Resultado(Fraction(1), siguiente, "sin dado")]

        if (jugador, accion) in ((PERSONA, ESPADA), (PNJ, RAYO)):
            return [
                Resultado(p, self._golpear(siguiente, jugador, cara), f"d4={cara}")
                for cara, p in d4().items()
            ]

        if (jugador, accion) in ((PERSONA, GOLPE_SAGRADO), (PNJ, MALDICION)):
            return [
                Resultado(
                    p,
                    self._golpear(siguiente, jugador, DANO_GOLPE if cara >= MINIMO_GOLPE else 0),
                    f"d6={cara}",
                )
                for cara, p in d6().items()
            ]

        if jugador == PERSONA and accion == POCION:
            return [
                Resultado(
                    p,
                    replace(
                        siguiente,
                        pv_paladin=min(PV_PALADIN, estado.pv_paladin + cara + BONO_POCION),
                        pocion_usada=True,
                    ),
                    f"d4={cara}",
                )
                for cara, p in d4().items()
            ]

        if jugador == PNJ and accion == DRENAR_VIDA:
            return [
                Resultado(p, self._drenar(siguiente, cara), f"d4={cara}")
                for cara, p in d4().items()
            ]

        raise AccionIlegal(f"«{accion}» no es una acción de {jugador}.")

    def es_terminal(self, estado: EstadoCripta) -> bool:
        return (
            estado.pv_paladin <= 0
            or estado.pv_nigromante <= 0
            or estado.turno > TURNOS_MAXIMOS
        )

    def utilidad(self, estado: EstadoCripta) -> int:
        if not self.es_terminal(estado):
            raise ValueError("La partida no ha terminado.")
        if estado.pv_paladin <= 0:
            return GANA_PNJ
        if estado.pv_nigromante <= 0:
            return GANA_PERSONA
        if estado.pv_nigromante > estado.pv_paladin:
            return GANA_PNJ
        if estado.pv_nigromante < estado.pv_paladin:
            return GANA_PERSONA
        return EMPATE

    def describir_final(self, estado: EstadoCripta) -> str:
        if estado.pv_paladin <= 0:
            return "Gana el nigromante: el paladín llegó a 0 PV."
        if estado.pv_nigromante <= 0:
            return "Gana el paladín: el nigromante llegó a 0 PV."
        marcador = f"{estado.pv_paladin} PV contra {estado.pv_nigromante} PV"
        utilidad = self.utilidad(estado)
        if utilidad == GANA_PNJ:
            return f"Gana el nigromante por tener más PV al final ({marcador})."
        if utilidad == GANA_PERSONA:
            return f"Gana el paladín por tener más PV al final ({marcador})."
        return f"Empate: ambos terminan con {estado.pv_paladin} PV."

    def efecto_inmediato(self, antes: EstadoCripta, despues: EstadoCripta) -> int:
        """Cuánto mejora la diferencia de PV (con escudos) a favor de quien jugó."""
        cambio = ventaja_del_paladin(despues) - ventaja_del_paladin(antes)
        return cambio if self.jugador_actual(antes) == PERSONA else -cambio

    def describir(self, estado: EstadoCripta) -> str:
        turno = min(estado.turno, TURNOS_MAXIMOS)
        paladin = f"Paladín {estado.pv_paladin}/{PV_PALADIN} PV"
        if estado.escudo_paladin:
            paladin += " [escudo]"
        paladin += " [poción usada]" if estado.pocion_usada else " [poción disponible]"
        nigromante = f"Nigromante {estado.pv_nigromante}/{PV_NIGROMANTE} PV"
        if estado.escudo_nigromante:
            nigromante += " [escudo]"
        nigromante += " [drenar usado]" if estado.drenar_usado else " [drenar disponible]"
        return f"Turno {turno}/{TURNOS_MAXIMOS} | {paladin} | {nigromante}"

    @staticmethod
    def _golpear(estado: EstadoCripta, atacante: str, dano: int) -> EstadoCripta:
        if atacante == PERSONA:
            pv, escudo = recibir_dano(estado.pv_nigromante, estado.escudo_nigromante, dano)
            return replace(estado, pv_nigromante=pv, escudo_nigromante=escudo)
        pv, escudo = recibir_dano(estado.pv_paladin, estado.escudo_paladin, dano)
        return replace(estado, pv_paladin=pv, escudo_paladin=escudo)

    @staticmethod
    def _drenar(estado: EstadoCripta, dano: int) -> EstadoCripta:
        pv, escudo = recibir_dano(estado.pv_paladin, estado.escudo_paladin, dano)
        causado = estado.pv_paladin - pv
        return replace(
            estado,
            pv_paladin=pv,
            escudo_paladin=escudo,
            pv_nigromante=min(PV_NIGROMANTE, estado.pv_nigromante + causado),
            drenar_usado=True,
        )
