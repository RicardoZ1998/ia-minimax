"""Opción 3: La guarida del dragón.

El pícaro (persona) roba tesoros mientras el guardián (PNJ) intenta atraparlo.
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB collections.deque: cola eficiente (sacar por el frente); aquí se usa para calcular distancias entre salas (BFS).
from collections import deque
# LIB dataclasses.dataclass: crea clases de datos; con frozen=True quedan inmutables y "hashable".
# LIB dataclasses.replace: copia un estado cambiando solo algunos campos, sin modificar el original.
from dataclasses import dataclass, replace
# LIB fractions.Fraction: probabilidades exactas (aquí Fraction(1) = acción sin dado).
from fractions import Fraction

# Importa las constantes y clases del contrato común.
from .contrato import (
    # Utilidad cuando gana la persona (-1).
    GANA_PERSONA,
    # Utilidad cuando gana el PNJ (+1).
    GANA_PNJ,
    # Nombre del jugador humano.
    PERSONA,
    # Nombre del jugador IA.
    PNJ,
    # Número máximo de turnos (6).
    TURNOS_MAXIMOS,
    # Error para acciones ilegales.
    AccionIlegal,
    # Clase base abstracta que esta opción implementa.
    Juego,
    # Una rama del nodo de azar.
    Resultado,
)
# Importa la distribución exacta del d6.
from .dados import d6

# Mapa de la guarida: cada sala con la tupla de salas vecinas.
# [C1] MODIFICABLE: al cambiar el mapa (conexiones o más salas), se edita este diccionario.
#      Las distancias y las salas "a 2 pasos" se recalculan solas más abajo.
MAPA: dict[int, tuple[int, ...]] = {
    # Sala 1 conecta con 2 y 3.
    1: (2, 3),
    # Sala 2 conecta con 1 y 4.
    2: (1, 4),
    # Sala 3 conecta con 1 y 4.
    3: (1, 4),
    # Sala 4 conecta con 2, 3 y 5.
    4: (2, 3, 5),
    # Sala 5 conecta solo con 4.
    5: (4,),
}
# Puntos de tesoro de cada sala.
# [C2] MODIFICABLE: al cambiar los tesoros de las salas, se editan estos valores.
TESOROS: dict[int, int] = {1: 0, 2: 2, 3: 1, 4: 1, 5: 1}

# Sala donde empieza el pícaro.
# [C3] MODIFICABLE: al cambiar la posición inicial del pícaro, se cambia el 1.
SALA_INICIAL_PICARO = 1
# Sala donde empieza el guardián.
# [C4] MODIFICABLE: al cambiar la posición inicial del guardián, se cambia el 3.
SALA_INICIAL_GUARDIAN = 3
# Ruido con el que se despierta el dragón (el pícaro pierde).
# [C5] MODIFICABLE: al cambiar el límite de ruido, se cambia el 3.
RUIDO_DRAGON = 3
# Puntos de tesoro necesarios para que el pícaro gane.
# [C6] MODIFICABLE: al cambiar el tesoro necesario, se cambia el 3.
TESORO_PARA_GANAR = 3

# Al Caminar, el ruido sube si el d6 saca este valor o menos.
# [C7] MODIFICABLE: al cambiar la probabilidad de hacer ruido al caminar, se cambia el 2.
MAXIMO_RUIDO_CAMINAR = 2
# Mínimo del d6 para que Atrapar funcione: False = pícaro visible (3), True = pícaro escondido (5).
# [C8] MODIFICABLE: al cambiar la dificultad de atrapar, se cambian estos números.
MINIMO_ATRAPAR = {False: 3, True: 5}
# Mínimo del d6 para que Lanzar red funcione: visible (4) o escondido (6).
# [C9] MODIFICABLE: al cambiar la dificultad de la red, se cambian estos números.
MINIMO_RED = {False: 4, True: 6}

# Nombre de la acción Caminar del pícaro.
CAMINAR = "Caminar"
# Nombre de la acción Correr del pícaro.
CORRER = "Correr"
# Nombre de la acción Esconderse del pícaro.
ESCONDERSE = "Esconderse"
# Nombre de la acción Patrullar del guardián.
PATRULLAR = "Patrullar"
# Nombre de la acción Atrapar del guardián.
ATRAPAR = "Atrapar"
# Nombre de la acción Lanzar red del guardián.
LANZAR_RED = "Lanzar red"
# Nombre de la acción Esperar del guardián.
ESPERAR = "Esperar"


# Calcula la distancia más corta desde una sala origen hasta todas las demás.
def distancias_desde(mapa: dict[int, tuple[int, ...]], origen: int) -> dict[int, int]:
    """Largo del camino más corto desde ``origen`` hasta cada sala."""
    # Diccionario de distancias; el origen está a 0.
    distancias = {origen: 0}
    # LIB collections.deque: cola de salas pendientes por visitar, empieza con el origen.
    pendientes = deque([origen])
    # Mientras queden salas pendientes (búsqueda en anchura, BFS).
    while pendientes:
        # LIB deque.popleft: saca la sala más antigua de la cola.
        sala = pendientes.popleft()
        # Recorre las vecinas de esa sala.
        for vecina in mapa[sala]:
            # Si aún no se le calculó distancia...
            if vecina not in distancias:
                # ...su distancia es la de la sala actual + 1.
                distancias[vecina] = distancias[sala] + 1
                # La agrega al final de la cola para explorar sus vecinas después.
                pendientes.append(vecina)
    # Devuelve {sala: distancia mínima}.
    return distancias


# Devuelve las salas que están EXACTAMENTE a "distancia" pasos de una sala.
def salas_a_distancia(mapa: dict[int, tuple[int, ...]], origen: int, distancia: int) -> tuple[int, ...]:
    """Salas cuyo camino más corto desde ``origen`` mide exactamente ``distancia``."""
    # Filtra las salas con esa distancia y las devuelve ordenadas por número, como tupla.
    return tuple(sorted(s for s, d in distancias_desde(mapa, origen).items() if d == distancia))


# Tabla precalculada: distancias de cada sala a todas las demás (la usa el guardián en efecto_inmediato).
DISTANCIAS: dict[int, dict[int, int]] = {sala: distancias_desde(MAPA, sala) for sala in MAPA}
# Tabla precalculada: salas a exactamente 2 pasos de cada sala (destinos válidos de Correr).
# [C10] MODIFICABLE: al cambiar Correr a "3 pasos" o "1 a 2 pasos", se cambia el 2 de esta línea.
A_DOS_PASOS: dict[int, tuple[int, ...]] = {sala: salas_a_distancia(MAPA, sala, 2) for sala in MAPA}


# LIB dataclasses.dataclass(frozen=True): acción inmutable y "hashable" (puede ir en listas y diccionarios).
@dataclass(frozen=True)
# Una acción de la guarida: un nombre y, si se mueve, la sala de destino.
class AccionGuarida:
    # Nombre de la acción (Caminar, Correr, Patrullar...).
    nombre: str
    # Sala de destino (None si la acción no tiene destino, como Esconderse).
    sala: int | None = None

    # Texto que se muestra al jugador.
    def __str__(self) -> str:
        # Con destino: "Caminar a la sala 2"; sin destino: solo el nombre.
        return f"{self.nombre} a la sala {self.sala}" if self.sala is not None else self.nombre


# LIB dataclasses.dataclass(frozen=True): estado inmutable y "hashable"; por eso sirve como clave de la caché.
@dataclass(frozen=True)
# Estado completo de la partida de la guarida.
class EstadoGuarida:
    """``turno`` va de 1 a 6; vale 7 cuando ya se jugaron los 6 turnos."""

    # Turno actual (1 a 6; 7 = ya terminó).
    turno: int
    # Sala donde está el pícaro.
    sala_picaro: int
    # Sala donde está el guardián.
    sala_guardian: int
    # Ruido acumulado.
    ruido: int = 0
    # Salas cuyo tesoro ya fue recogido (frozenset = conjunto inmutable).
    tesoros_recogidos: frozenset[int] = frozenset()
    # ¿El pícaro está escondido?
    escondido: bool = False
    # ¿El pícaro fue capturado?
    capturado: bool = False

    # Propiedad calculada: se usa como atributo (estado.puntos_tesoro), sin paréntesis.
    @property
    def puntos_tesoro(self) -> int:
        # Suma los puntos de las salas cuyo tesoro ya se recogió.
        return sum(TESOROS[sala] for sala in self.tesoros_recogidos)


# El pícaro entra a una sala: se descubre y recoge el tesoro.
def llegar(estado: EstadoGuarida, sala: int) -> EstadoGuarida:
    """El pícaro entra a ``sala``: deja de estar escondido y recoge el tesoro si queda."""
    # Conjunto de tesoros recogidos hasta ahora.
    recogidos = estado.tesoros_recogidos
    # Si la sala tiene tesoro...
    if TESOROS[sala] > 0:
        # ...la agrega al conjunto (si ya estaba, no pasa nada: no se cuenta dos veces).
        recogidos = recogidos | {sala}
    # LIB replace: copia el estado con la nueva sala, los tesoros y escondido=False (moverse lo descubre).
    return replace(estado, sala_picaro=sala, tesoros_recogidos=recogidos, escondido=False)


# Implementación de las reglas de la Opción 3: hereda del contrato Juego con (tipo de estado, tipo de acción).
class Guarida(Juego[EstadoGuarida, AccionGuarida]):
    # Nombre del juego.
    nombre = "La guarida del dragón"
    # Personaje de la persona.
    nombre_persona = "Pícaro"
    # Personaje del PNJ.
    nombre_pnj = "Guardián"

    # Estado con el que empieza la partida.
    def estado_inicial(self) -> EstadoGuarida:
        # Turno 1, cada personaje en su sala inicial; el resto en valores por defecto.
        return EstadoGuarida(turno=1, sala_picaro=SALA_INICIAL_PICARO,
                             sala_guardian=SALA_INICIAL_GUARDIAN)

    # Dice quién juega: turnos impares la persona, pares el PNJ.
    def jugador_actual(self, estado: EstadoGuarida) -> str:
        # Si el turno es impar juega la PERSONA; si no, el PNJ.
        # [C11] MODIFICABLE: si se requiere que empiece el PNJ, se invierte: "== 1" por "== 0".
        return PERSONA if estado.turno % 2 == 1 else PNJ

    # Lista de acciones legales; el ORDEN de la lista es el desempate de la IA.
    def acciones_legales(self, estado: EstadoGuarida) -> list[AccionGuarida]:
        # Si la partida terminó, no hay acciones.
        if self.es_terminal(estado):
            # Lista vacía.
            return []
        # Si juega la persona (pícaro)...
        if self.jugador_actual(estado) == PERSONA:
            # Devuelve Caminar, luego Correr, luego Esconderse (orden de la tabla = desempate).
            return (
                # Caminar a cada sala vecina de la sala actual del pícaro.
                [AccionGuarida(CAMINAR, sala) for sala in MAPA[estado.sala_picaro]]
                # Correr a cada sala que está exactamente a 2 pasos.
                + [AccionGuarida(CORRER, sala) for sala in A_DOS_PASOS[estado.sala_picaro]]
                # Esconderse (siempre legal, no tiene destino).
                + [AccionGuarida(ESCONDERSE)]
            )
        # Si juega el guardián: Patrullar a cada sala vecina de la suya.
        acciones = [AccionGuarida(PATRULLAR, sala) for sala in MAPA[estado.sala_guardian]]
        # Atrapar solo si el pícaro está en su misma sala.
        if estado.sala_picaro == estado.sala_guardian:
            # Agrega Atrapar.
            acciones.append(AccionGuarida(ATRAPAR))
        # Lanzar red solo si el pícaro está en una sala vecina.
        if estado.sala_picaro in MAPA[estado.sala_guardian]:
            # Agrega Lanzar red.
            acciones.append(AccionGuarida(LANZAR_RED))
        # Esperar siempre es legal.
        acciones.append(AccionGuarida(ESPERAR))
        # Devuelve la lista (su orden decide el desempate).
        return acciones

    # Calcula todas las ramas (una por cara del dado) de una acción.
    def resultados(self, estado: EstadoGuarida,
                   accion: AccionGuarida) -> list[Resultado[EstadoGuarida]]:
        # Quién juega ahora.
        jugador = self.jugador_actual(estado)
        # LIB dataclasses.replace: copia el estado pasando al turno siguiente, sin modificar el original.
        siguiente = replace(estado, turno=estado.turno + 1)

        # Caminar (pícaro): se mueve a una sala vecina y con d6 bajo hace ruido.
        if jugador == PERSONA and accion.nombre == CAMINAR:
            # Estado tras llegar a la sala destino (recoge tesoro, se descubre).
            destino = llegar(siguiente, accion.sala)
            # Una rama por cada cara del d6.
            return [
                # Construye cada rama.
                Resultado(
                    # Probabilidad de la cara (1/6).
                    p,
                    # LIB replace: si la cara es <= MAXIMO_RUIDO_CAMINAR, copia el estado con ruido + 1...
                    replace(destino, ruido=destino.ruido + 1)
                    # ...si no, el estado queda igual (sin ruido).
                    if cara <= MAXIMO_RUIDO_CAMINAR else destino,
                    # Texto de la tirada.
                    f"d6={cara}",
                )
                # Recorre las 6 caras del d6.
                for cara, p in d6().items()
            ]

        # Correr (pícaro): se mueve a 2 pasos y SIEMPRE hace +1 de ruido (sin dado).
        if jugador == PERSONA and accion.nombre == CORRER:
            # Estado tras llegar a la sala destino.
            destino = llegar(siguiente, accion.sala)
            # Una sola rama (probabilidad 1) con ruido + 1.
            # [C12] MODIFICABLE: al cambiar el ruido de Correr, se cambia el "+ 1" de esta línea.
            return [Resultado(Fraction(1), replace(destino, ruido=destino.ruido + 1), "sin dado")]

        # Esconderse (pícaro): no se mueve y queda escondido.
        if jugador == PERSONA and accion.nombre == ESCONDERSE:
            # Una sola rama con escondido=True.
            return [Resultado(Fraction(1), replace(siguiente, escondido=True), "sin dado")]

        # Patrullar (guardián): se mueve a una sala vecina, sin dado.
        if jugador == PNJ and accion.nombre == PATRULLAR:
            # Una sola rama con la nueva sala del guardián.
            return [Resultado(Fraction(1), replace(siguiente, sala_guardian=accion.sala),
                              "sin dado")]

        # Atrapar o Lanzar red (guardián): usan d6 y dependen de si el pícaro está escondido.
        if jugador == PNJ and accion.nombre in (ATRAPAR, LANZAR_RED):
            # Escoge la tabla de mínimos según la acción.
            minimos = MINIMO_ATRAPAR if accion.nombre == ATRAPAR else MINIMO_RED
            # Mínimo del d6 según el pícaro esté escondido o no.
            minimo = minimos[estado.escondido]
            # Una rama por cada cara del d6.
            return [
                # Si cara >= mínimo, el pícaro queda capturado; si no, el estado sigue igual.
                Resultado(p, replace(siguiente, capturado=True) if cara >= minimo else siguiente,
                          # Texto de la tirada.
                          f"d6={cara}")
                # Recorre las 6 caras del d6.
                for cara, p in d6().items()
            ]

        # Esperar (guardián): no hace nada, solo pasa el turno.
        if jugador == PNJ and accion.nombre == ESPERAR:
            # Una sola rama con el estado en el turno siguiente.
            return [Resultado(Fraction(1), siguiente, "sin dado")]

        # Si la acción no corresponde a ese jugador, es un error.
        raise AccionIlegal(f"«{accion}» no es una acción de {jugador}.")

    # La partida termina si capturan al pícaro, despierta el dragón o se pasan los 6 turnos.
    def es_terminal(self, estado: EstadoGuarida) -> bool:
        # Devuelve True si se cumple cualquiera de las tres condiciones.
        return (
            # Pícaro capturado.
            estado.capturado
            # Ruido suficiente para despertar al dragón.
            or estado.ruido >= RUIDO_DRAGON
            # Ya se jugaron todos los turnos.
            or estado.turno > TURNOS_MAXIMOS
        )

    # Valor final: +1 gana PNJ, -1 gana persona.
    def utilidad(self, estado: EstadoGuarida) -> int:
        # Solo se puede pedir la utilidad de un estado terminal.
        if not self.es_terminal(estado):
            # Error si la partida sigue.
            raise ValueError("La partida no ha terminado.")
        # Si lo capturaron o despertó al dragón, gana el PNJ.
        if estado.capturado or estado.ruido >= RUIDO_DRAGON:
            # +1.
            return GANA_PNJ
        # Si no, gana el pícaro solo si juntó el tesoro necesario; si no, gana el guardián.
        return GANA_PERSONA if estado.puntos_tesoro >= TESORO_PARA_GANAR else GANA_PNJ

    # Mensaje final con el motivo exacto de la victoria.
    def describir_final(self, estado: EstadoGuarida) -> str:
        # Si lo capturaron...
        if estado.capturado:
            # Mensaje de victoria del guardián.
            return "Gana el guardián: capturó al pícaro."
        # Si despertó al dragón...
        if estado.ruido >= RUIDO_DRAGON:
            # Mensaje con el límite de ruido.
            return f"Gana el guardián: el ruido llegó a {RUIDO_DRAGON} y despertó al dragón."
        # Puntos de tesoro del pícaro.
        puntos = estado.puntos_tesoro
        # Si alcanzó el tesoro necesario...
        if puntos >= TESORO_PARA_GANAR:
            # Mensaje de victoria del pícaro.
            return f"Gana el pícaro: escapó con {puntos} puntos de tesoro."
        # Si no, gana el guardián por falta de tesoro.
        return (f"Gana el guardián: el pícaro solo juntó {puntos} puntos de tesoro"
                f" (necesitaba {TESORO_PARA_GANAR}).")

    # Puntuación del efecto inmediato de una jugada (solo la usa el agente voraz).
    def efecto_inmediato(self, antes: EstadoGuarida, despues: EstadoGuarida) -> int:
        """Pícaro: tesoro ganado menos ruido hecho. Guardián: cuánto se acercó al pícaro."""
        # Si jugó la persona (pícaro)...
        if self.jugador_actual(antes) == PERSONA:
            # Puntos: tesoro ganado menos ruido generado.
            # [C13] MODIFICABLE: si se requiere otra puntuación para el voraz, se cambia esta fórmula.
            return (despues.puntos_tesoro - antes.puntos_tesoro) - (despues.ruido - antes.ruido)
        # Si jugó el guardián: distancia al pícaro antes menos distancia después (positivo = se acercó).
        return (DISTANCIAS[antes.sala_guardian][antes.sala_picaro]
                - DISTANCIAS[despues.sala_guardian][despues.sala_picaro])

    # Texto del estado para mostrar en consola.
    def describir(self, estado: EstadoGuarida) -> str:
        # Turno a mostrar (nunca más de 6).
        turno = min(estado.turno, TURNOS_MAXIMOS)
        # Texto base del pícaro con su sala.
        picaro = f"Pícaro en sala {estado.sala_picaro}"
        # Si está escondido...
        if estado.escondido:
            # ...lo anota.
            picaro += " [escondido]"
        # Si fue capturado...
        if estado.capturado:
            # ...lo anota.
            picaro += " [capturado]"
        # Lista de salas con tesoro recogido separadas por comas, o "ninguno" si no hay.
        recogidos = ", ".join(str(s) for s in sorted(estado.tesoros_recogidos)) or "ninguno"
        # Línea final con turno, posiciones, ruido y tesoro.
        return (
            # Turno, pícaro y guardián.
            f"Turno {turno}/{TURNOS_MAXIMOS} | {picaro} | Guardián en sala {estado.sala_guardian}"
            # Ruido actual sobre el límite.
            f" | Ruido {estado.ruido}/{RUIDO_DRAGON}"
            # Tesoro actual sobre el necesario y salas recogidas.
            f" | Tesoro {estado.puntos_tesoro}/{TESORO_PARA_GANAR} (salas: {recogidos})"
        )
