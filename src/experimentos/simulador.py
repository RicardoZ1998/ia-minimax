"""Partidas automáticas entre dos agentes y resumen estadístico de los resultados."""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Callable, Hashable

from ..ia.agentes import Agente
from ..juego.contrato import EMPATE, GANA_PERSONA, GANA_PNJ, PERSONA, Juego
from ..juego.dados import Dado

Z_95 = 1.96


def jugar_partida(juego: Juego, persona: Agente, pnj: Agente, dado: Dado) -> int:
    """Juega una partida completa y devuelve la utilidad final (+1, 0 o −1)."""
    estado: Hashable = juego.estado_inicial()
    while not juego.es_terminal(estado):
        agente = persona if juego.jugador_actual(estado) == PERSONA else pnj
        estado = juego.aplicar(estado, agente.elegir_accion(juego, estado), dado).estado
    return juego.utilidad(estado)


def correr_partidas(
    juego: Juego,
    persona: Agente,
    pnj: Agente,
    partidas: int,
    semilla: int,
    al_avanzar: Callable[[int, int], None] | None = None,
) -> list[int]:
    """Juega ``partidas`` partidas seguidas con un mismo dado de semilla ``semilla``."""
    dado = Dado(semilla)
    resultados = []
    paso = max(1, partidas // 10)
    for numero in range(1, partidas + 1):
        resultados.append(jugar_partida(juego, persona, pnj, dado))
        if al_avanzar and (numero % paso == 0 or numero == partidas):
            al_avanzar(numero, partidas)
    return resultados


@dataclass(frozen=True)
class Resumen:
    partidas: int
    gana_pnj: int
    empates: int
    gana_persona: int
    promedio: float
    desviacion: float
    error_estandar: float
    ic95_inferior: float
    ic95_superior: float

    def como_dict(self) -> dict:
        return dict(self.__dict__)


def resumir(resultados: list[int]) -> Resumen:
    """Conteos, promedio, desviación estándar e intervalo de confianza del 95 %."""
    n = len(resultados)
    if n == 0:
        raise ValueError("No hay resultados para resumir.")
    promedio = statistics.fmean(resultados)
    desviacion = statistics.stdev(resultados) if n > 1 else 0.0
    error = desviacion / math.sqrt(n)
    return Resumen(
        partidas=n,
        gana_pnj=resultados.count(GANA_PNJ),
        empates=resultados.count(EMPATE),
        gana_persona=resultados.count(GANA_PERSONA),
        promedio=promedio,
        desviacion=desviacion,
        error_estandar=error,
        ic95_inferior=promedio - Z_95 * error,
        ic95_superior=promedio + Z_95 * error,
    )


def promedios_acumulados(resultados: list[int], cada: int = 100) -> list[tuple[int, float]]:
    """Promedio de las primeras k partidas, para k = cada, 2·cada, ... y el total."""
    puntos = []
    suma = 0
    for k, resultado in enumerate(resultados, start=1):
        suma += resultado
        if k % cada == 0 or k == len(resultados):
            puntos.append((k, suma / k))
    return puntos
