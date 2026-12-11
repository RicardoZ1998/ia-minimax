"""Partidas automáticas entre dos agentes y resumen estadístico de los resultados."""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB math: aquí se usa math.sqrt (raíz cuadrada) para el error estándar.
import math
# LIB statistics: aquí se usa statistics.fmean (promedio) y statistics.stdev (desviación estándar).
import statistics
# LIB dataclasses.dataclass: crea clases de datos (aquí, el resumen estadístico inmutable).
from dataclasses import dataclass
# LIB typing (Callable, Hashable): solo anotaciones de tipos, no cambian la ejecución.
from typing import Callable, Hashable

# Clase base de los agentes (minimax, voraz, azar).
from ..ia.agentes import Agente
# Del contrato: utilidades finales, nombre PERSONA y la clase Juego.
from ..juego.contrato import EMPATE, GANA_PERSONA, GANA_PNJ, PERSONA, Juego
# Generador de dados con semilla.
from ..juego.dados import Dado

# Valor Z del intervalo de confianza del 95 % (distribución normal).
# [C1] MODIFICABLE: si se requiere otro nivel de confianza, se cambia el 1.96 (90 % = 1.645, 99 % = 2.576).
Z_95 = 1.96


# Juega UNA partida completa entre dos agentes y devuelve la utilidad final.
def jugar_partida(juego: Juego, persona: Agente, pnj: Agente, dado: Dado) -> int:
    """Juega una partida completa y devuelve la utilidad final (+1, 0 o −1)."""
    # Parte del estado inicial del juego.
    estado: Hashable = juego.estado_inicial()
    # Mientras la partida no termine...
    while not juego.es_terminal(estado):
        # Escoge qué agente juega según el turno.
        agente = persona if juego.jugador_actual(estado) == PERSONA else pnj
        # El agente elige acción, se aplica con el dado y se toma el nuevo estado (.estado).
        estado = juego.aplicar(estado, agente.elegir_accion(juego, estado), dado).estado
    # Devuelve +1, 0 o -1 según quién ganó.
    return juego.utilidad(estado)


# Juega muchas partidas seguidas con el mismo dado.
def correr_partidas(
    # Juego a simular.
    juego: Juego,
    # Agente que juega como persona.
    persona: Agente,
    # Agente que juega como PNJ.
    pnj: Agente,
    # Cantidad de partidas.
    partidas: int,
    # Semilla del dado.
    semilla: int,
    # Función opcional para mostrar el avance.
    al_avanzar: Callable[[int, int], None] | None = None,
) -> list[int]:
    """Juega ``partidas`` partidas seguidas con un mismo dado de semilla ``semilla``."""
    # Un solo dado para todas las partidas: todo el experimento es reproducible con la misma semilla.
    dado = Dado(semilla)
    # Lista de utilidades de cada partida.
    resultados = []
    # Cada cuántas partidas se avisa el avance (10 avisos en total; mínimo 1).
    # [C2] MODIFICABLE: si se requieren avisos más o menos frecuentes, se cambia el "// 10".
    paso = max(1, partidas // 10)
    # Recorre las partidas numeradas desde 1.
    for numero in range(1, partidas + 1):
        # Juega una partida y guarda su resultado.
        resultados.append(jugar_partida(juego, persona, pnj, dado))
        # Si hay función de avance y toca avisar (o es la última partida)...
        if al_avanzar and (numero % paso == 0 or numero == partidas):
            # ...avisa cuántas van de cuántas.
            al_avanzar(numero, partidas)
    # Devuelve la lista de resultados.
    return resultados


# LIB dataclasses.dataclass(frozen=True): resumen inmutable de un conjunto de partidas.
@dataclass(frozen=True)
# Resumen estadístico.
class Resumen:
    # Número de partidas.
    partidas: int
    # Partidas ganadas por el PNJ.
    gana_pnj: int
    # Partidas empatadas.
    empates: int
    # Partidas ganadas por la persona.
    gana_persona: int
    # Promedio de las utilidades.
    promedio: float
    # Desviación estándar de las utilidades.
    desviacion: float
    # Error estándar del promedio.
    error_estandar: float
    # Límite inferior del intervalo de confianza del 95 %.
    ic95_inferior: float
    # Límite superior del intervalo de confianza del 95 %.
    ic95_superior: float

    # Convierte el resumen en diccionario (para guardarlo en JSON).
    def como_dict(self) -> dict:
        # Copia los atributos del objeto a un diccionario.
        return dict(self.__dict__)


# Calcula el resumen estadístico de una lista de resultados.
def resumir(resultados: list[int]) -> Resumen:
    """Conteos, promedio, desviación estándar e intervalo de confianza del 95 %."""
    # Número de partidas.
    n = len(resultados)
    # Sin resultados no se puede resumir.
    if n == 0:
        # Error.
        raise ValueError("No hay resultados para resumir.")
    # LIB statistics.fmean: promedio rápido de los resultados.
    promedio = statistics.fmean(resultados)
    # LIB statistics.stdev: desviación estándar muestral (necesita al menos 2 datos; con 1 dato vale 0.0).
    desviacion = statistics.stdev(resultados) if n > 1 else 0.0
    # LIB math.sqrt: error estándar = desviación / raíz de n.
    error = desviacion / math.sqrt(n)
    # Construye y devuelve el resumen.
    return Resumen(
        # Número de partidas.
        partidas=n,
        # Cuenta cuántas veces salió +1 (ganó el PNJ).
        gana_pnj=resultados.count(GANA_PNJ),
        # Cuenta los empates (0).
        empates=resultados.count(EMPATE),
        # Cuenta cuántas veces salió -1 (ganó la persona).
        gana_persona=resultados.count(GANA_PERSONA),
        # Promedio.
        promedio=promedio,
        # Desviación estándar.
        desviacion=desviacion,
        # Error estándar.
        error_estandar=error,
        # Límite inferior: promedio - 1.96 * error.
        ic95_inferior=promedio - Z_95 * error,
        # Límite superior: promedio + 1.96 * error.
        ic95_superior=promedio + Z_95 * error,
    )


# Calcula el promedio acumulado cada cierto número de partidas (para la gráfica de convergencia).
# [C3] MODIFICABLE: el valor por defecto cada=100 define cada cuántas partidas se anota un punto de la gráfica.
def promedios_acumulados(resultados: list[int], cada: int = 100) -> list[tuple[int, float]]:
    """Promedio de las primeras k partidas, para k = cada, 2·cada, ... y el total."""
    # Lista de puntos (k, promedio).
    puntos = []
    # Suma acumulada de resultados.
    suma = 0
    # Recorre los resultados numerados desde 1.
    for k, resultado in enumerate(resultados, start=1):
        # Suma el resultado actual.
        suma += resultado
        # Si k es múltiplo de "cada" o es la última partida...
        if k % cada == 0 or k == len(resultados):
            # ...guarda el punto (k, promedio de las primeras k partidas).
            puntos.append((k, suma / k))
    # Devuelve los puntos.
    return puntos
