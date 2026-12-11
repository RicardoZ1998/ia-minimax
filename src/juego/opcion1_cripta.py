"""Opción 1: La cripta del nigromante.

Duelo sin movimiento: el paladín (persona) contra el nigromante (PNJ).
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB dataclasses.dataclass: crea clases de datos; con frozen=True quedan inmutables y "hashable".
# LIB dataclasses.replace: copia un estado cambiando solo algunos campos, sin modificar el original.
from dataclasses import dataclass, replace
# LIB fractions.Fraction: probabilidades exactas (aquí Fraction(1) = acción sin dado).
from fractions import Fraction

# Importa las constantes y clases del contrato común.
from .contrato import (
    # Utilidad de empate (0).
    EMPATE,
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
# Importa las distribuciones exactas de los dados d4 y d6.
from .dados import d4, d6

# Puntos de vida iniciales del paladín.
# [C1] MODIFICABLE: si se requiere más o menos vida al paladín, cambia el 12.
PV_PALADIN = 12
# Puntos de vida iniciales del nigromante.
# [C2] MODIFICABLE: si se requiere más o menos vida al nigromante, cambia el 11.
PV_NIGROMANTE = 11
# Cuánto daño absorbe un escudo.
# [C3] MODIFICABLE: si se requiere un escudo más fuerte o débil, cambia el 3.
REDUCCION_ESCUDO = 3
# Valor mínimo del d6 para que Golpe sagrado / Maldición acierten.
# [C4] MODIFICABLE: si se requiere cambiar la dificultad (por ejemplo "5 o más"), cambia el 4.
MINIMO_GOLPE = 4
# Daño fijo de Golpe sagrado / Maldición cuando aciertan.
# [C5] MODIFICABLE: si se requiere más o menos daño en el golpe fuerte, cambia el 6.
DANO_GOLPE = 6
# Bono que se suma al d4 de la Poción (cura d4 + 2).
# [C6] MODIFICABLE: si se requiere otra curación (d4 + 3, por ejemplo), cambia el 2.
BONO_POCION = 2

# Nombre de la acción Espada del paladín (se usa como identificador y texto).
ESPADA = "Espada"
# Nombre de la acción Golpe sagrado del paladín.
GOLPE_SAGRADO = "Golpe sagrado"
# Nombre de la acción Escudo (la usan ambos).
ESCUDO = "Escudo"
# Nombre de la acción Poción del paladín.
POCION = "Poción"
# Nombre de la acción Rayo del nigromante.
RAYO = "Rayo"
# Nombre de la acción Maldición del nigromante.
MALDICION = "Maldición"
# Nombre de la acción Drenar vida del nigromante.
DRENAR_VIDA = "Drenar vida"


# LIB dataclasses.dataclass(frozen=True): estado inmutable y "hashable"; por eso sirve como clave de la caché.
@dataclass(frozen=True)
# Estado completo de la partida de la cripta.
class EstadoCripta:
    """``turno`` va de 1 a 6; vale 7 cuando ya se jugaron los 6 turnos."""

    # Turno actual (1 a 6; 7 = ya terminó).
    turno: int
    # Puntos de vida actuales del paladín.
    pv_paladin: int
    # Puntos de vida actuales del nigromante.
    pv_nigromante: int
    # ¿El paladín tiene el escudo activo?
    escudo_paladin: bool = False
    # ¿El nigromante tiene el escudo activo?
    escudo_nigromante: bool = False
    # ¿El paladín ya gastó su Poción (solo una vez)?
    pocion_usada: bool = False
    # ¿El nigromante ya gastó Drenar vida (solo una vez)?
    drenar_usado: bool = False


# Ventaja del paladín: diferencia de PV contando el escudo como PV extra (la usa el agente voraz).
def ventaja_del_paladin(estado: EstadoCripta) -> int:
    """PV del paladín menos PV del nigromante; un escudo activo cuenta como 3 PV."""
    # Devuelve (PV paladín + 3 si tiene escudo) - (PV nigromante + 3 si tiene escudo). Un bool vale 1 o 0.
    return (
        # Parte del paladín: PV + valor del escudo si está activo.
        estado.pv_paladin + REDUCCION_ESCUDO * estado.escudo_paladin
        # Parte del nigromante, restada.
        - estado.pv_nigromante - REDUCCION_ESCUDO * estado.escudo_nigromante
    )


# Aplica un daño a quien lo recibe, considerando su escudo.
def recibir_dano(pv: int, escudo: bool, dano: int) -> tuple[int, bool]:
    """PV y escudo que quedan tras recibir ``dano``.

    El escudo solo se gasta si llega daño (una Maldición fallida no lo gasta).
    """
    # Solo si llega daño real y hay escudo activo, el escudo actúa.
    # [C7] MODIFICABLE (regla "por confirmar"): si se adopta la lectura de que el escudo SÍ se gasta con un golpe
    #      fallido, se cambia la condición "dano > 0 and escudo" por solo "escudo".
    if dano > 0 and escudo:
        # El escudo resta REDUCCION_ESCUDO al daño; nunca baja de 0.
        dano = max(0, dano - REDUCCION_ESCUDO)
        # El escudo se gasta (queda inactivo).
        escudo = False
    # Devuelve los PV restantes (nunca menores que 0) y el estado del escudo.
    return max(0, pv - dano), escudo


# Implementación de las reglas de la Opción 1: hereda del contrato Juego con (tipo de estado, tipo de acción).
class Cripta(Juego[EstadoCripta, str]):
    # Nombre del juego.
    nombre = "La cripta del nigromante"
    # Personaje de la persona.
    nombre_persona = "Paladín"
    # Personaje del PNJ.
    nombre_pnj = "Nigromante"

    # Estado con el que empieza la partida.
    def estado_inicial(self) -> EstadoCripta:
        # Turno 1, PV completos de ambos; escudos y habilidades en su valor por defecto (False).
        return EstadoCripta(turno=1, pv_paladin=PV_PALADIN, pv_nigromante=PV_NIGROMANTE)

    # Dice quién juega: turnos impares la persona, pares el PNJ.
    def jugador_actual(self, estado: EstadoCripta) -> str:
        # Si el turno es impar (resto 1) juega la PERSONA; si no, el PNJ.
        # [C8] MODIFICABLE: si se requiere que empiece el PNJ, se invierte: "== 1" por "== 0".
        return PERSONA if estado.turno % 2 == 1 else PNJ

    # Lista de acciones legales; el ORDEN de la lista es el desempate de la IA.
    def acciones_legales(self, estado: EstadoCripta) -> list[str]:
        # Si la partida terminó, no hay acciones.
        if self.es_terminal(estado):
            # Lista vacía.
            return []
        # Si juega la persona (paladín)...
        if self.jugador_actual(estado) == PERSONA:
            # Siempre puede usar Espada y Golpe sagrado (en este orden).
            acciones = [ESPADA, GOLPE_SAGRADO]
            # Escudo solo si no tiene ya uno activo.
            if not estado.escudo_paladin:
                # Agrega Escudo.
                acciones.append(ESCUDO)
            # Poción solo si no la ha usado.
            if not estado.pocion_usada:
                # Agrega Poción.
                acciones.append(POCION)
        # Si juega el PNJ (nigromante)...
        else:
            # Siempre puede usar Rayo y Maldición (en este orden).
            acciones = [RAYO, MALDICION]
            # Escudo solo si no tiene ya uno activo.
            if not estado.escudo_nigromante:
                # Agrega Escudo.
                acciones.append(ESCUDO)
            # Drenar vida solo si no la ha usado.
            if not estado.drenar_usado:
                # Agrega Drenar vida.
                acciones.append(DRENAR_VIDA)
        # Devuelve la lista (su orden decide el desempate).
        return acciones

    # Calcula todas las ramas (una por cara del dado) de una acción.
    def resultados(self, estado: EstadoCripta, accion: str) -> list[Resultado[EstadoCripta]]:
        # Quién juega ahora.
        jugador = self.jugador_actual(estado)
        # LIB dataclasses.replace: copia el estado pasando al turno siguiente, sin modificar el original.
        siguiente = replace(estado, turno=estado.turno + 1)

        # Escudo: no usa dado.
        if accion == ESCUDO:
            # Si lo usa la persona...
            if jugador == PERSONA:
                # LIB replace: copia el estado con el escudo del paladín activo.
                siguiente = replace(siguiente, escudo_paladin=True)
            # Si lo usa el PNJ...
            else:
                # LIB replace: copia el estado con el escudo del nigromante activo.
                siguiente = replace(siguiente, escudo_nigromante=True)
            # Una sola rama con probabilidad 1 (Fraction exacta), texto "sin dado".
            return [Resultado(Fraction(1), siguiente, "sin dado")]

        # Espada (paladín) o Rayo (nigromante): hacen d4 de daño y siempre aciertan.
        # [C9] MODIFICABLE: al cambiar el daño de Espada/Rayo (otro dado), se cambia d4() por otro dado.
        if (jugador, accion) in ((PERSONA, ESPADA), (PNJ, RAYO)):
            # Devuelve una rama por cada cara del d4.
            return [
                # Probabilidad de la cara, estado tras golpear con "cara" de daño, texto de la tirada.
                Resultado(p, self._golpear(siguiente, jugador, cara), f"d4={cara}")
                # Recorre las 4 caras del d4 con su probabilidad 1/4.
                for cara, p in d4().items()
            ]

        # Golpe sagrado (paladín) o Maldición (nigromante): d6, daño fijo si sale el mínimo o más.
        if (jugador, accion) in ((PERSONA, GOLPE_SAGRADO), (PNJ, MALDICION)):
            # Devuelve una rama por cada cara del d6.
            return [
                # Construye cada rama.
                Resultado(
                    # Probabilidad de la cara (1/6).
                    p,
                    # Si la cara >= MINIMO_GOLPE hace DANO_GOLPE de daño; si no, 0 (falla).
                    self._golpear(siguiente, jugador, DANO_GOLPE if cara >= MINIMO_GOLPE else 0),
                    # Texto de la tirada.
                    f"d6={cara}",
                )
                # Recorre las 6 caras del d6.
                for cara, p in d6().items()
            ]

        # Poción (solo paladín): cura d4 + BONO_POCION sin pasar del máximo.
        if jugador == PERSONA and accion == POCION:
            # Devuelve una rama por cada cara del d4.
            return [
                # Construye cada rama.
                Resultado(
                    # Probabilidad de la cara (1/4).
                    p,
                    # LIB replace: copia el estado con los PV nuevos y la poción marcada como usada.
                    replace(
                        # Parte del estado ya avanzado de turno.
                        siguiente,
                        # PV nuevos: suma d4 + bono, pero nunca más del máximo (12).
                        pv_paladin=min(PV_PALADIN, estado.pv_paladin + cara + BONO_POCION),
                        # Marca la poción como gastada.
                        pocion_usada=True,
                    ),
                    # Texto de la tirada.
                    f"d4={cara}",
                )
                # Recorre las 4 caras del d4.
                for cara, p in d4().items()
            ]

        # Drenar vida (solo nigromante): d4 de daño al paladín y el nigromante se cura ese daño.
        if jugador == PNJ and accion == DRENAR_VIDA:
            # Devuelve una rama por cada cara del d4.
            return [
                # Probabilidad, estado tras drenar con "cara" de daño, texto de la tirada.
                Resultado(p, self._drenar(siguiente, cara), f"d4={cara}")
                # Recorre las 4 caras del d4.
                for cara, p in d4().items()
            ]

        # Si la acción no corresponde a ese jugador, es un error.
        raise AccionIlegal(f"«{accion}» no es una acción de {jugador}.")

    # La partida termina si alguien llega a 0 PV o se pasan los 6 turnos.
    def es_terminal(self, estado: EstadoCripta) -> bool:
        # Devuelve True si se cumple cualquiera de las tres condiciones.
        return (
            # El paladín murió.
            estado.pv_paladin <= 0
            # El nigromante murió.
            or estado.pv_nigromante <= 0
            # Ya se jugaron todos los turnos.
            or estado.turno > TURNOS_MAXIMOS
        )

    # Valor final: +1 gana PNJ, -1 gana persona, 0 empate.
    def utilidad(self, estado: EstadoCripta) -> int:
        # Solo se puede pedir la utilidad de un estado terminal.
        if not self.es_terminal(estado):
            # Error si la partida sigue.
            raise ValueError("La partida no ha terminado.")
        # Si el paladín murió, gana el PNJ.
        if estado.pv_paladin <= 0:
            # +1.
            return GANA_PNJ
        # Si el nigromante murió, gana la persona.
        if estado.pv_nigromante <= 0:
            # -1.
            return GANA_PERSONA
        # Fin por turnos: gana quien tenga más PV. Si el nigromante tiene más...
        if estado.pv_nigromante > estado.pv_paladin:
            # +1.
            return GANA_PNJ
        # Si el nigromante tiene menos...
        if estado.pv_nigromante < estado.pv_paladin:
            # -1.
            return GANA_PERSONA
        # Mismos PV: empate (0).
        return EMPATE

    # Mensaje final con el motivo exacto de la victoria.
    def describir_final(self, estado: EstadoCripta) -> str:
        # Si el paladín llegó a 0 PV...
        if estado.pv_paladin <= 0:
            # Mensaje de victoria del nigromante.
            return "Gana el nigromante: el paladín llegó a 0 PV."
        # Si el nigromante llegó a 0 PV...
        if estado.pv_nigromante <= 0:
            # Mensaje de victoria del paladín.
            return "Gana el paladín: el nigromante llegó a 0 PV."
        # Texto del marcador final, ej.: "8 PV contra 6 PV".
        marcador = f"{estado.pv_paladin} PV contra {estado.pv_nigromante} PV"
        # Utilidad final para saber quién ganó.
        utilidad = self.utilidad(estado)
        # Si ganó el PNJ por puntos...
        if utilidad == GANA_PNJ:
            # Mensaje con el marcador.
            return f"Gana el nigromante por tener más PV al final ({marcador})."
        # Si ganó la persona por puntos...
        if utilidad == GANA_PERSONA:
            # Mensaje con el marcador.
            return f"Gana el paladín por tener más PV al final ({marcador})."
        # Si no, empate.
        return f"Empate: ambos terminan con {estado.pv_paladin} PV."

    # Puntuación del efecto inmediato de una jugada (solo la usa el agente voraz).
    def efecto_inmediato(self, antes: EstadoCripta, despues: EstadoCripta) -> int:
        """Cuánto mejora la diferencia de PV (con escudos) a favor de quien jugó."""
        # Cambio en la ventaja del paladín tras la jugada.
        cambio = ventaja_del_paladin(despues) - ventaja_del_paladin(antes)
        # Si jugó la persona, el cambio le favorece tal cual; si jugó el PNJ, se invierte el signo.
        # [C10] MODIFICABLE: si se requiere otra puntuación para el voraz, se cambia esta fórmula.
        return cambio if self.jugador_actual(antes) == PERSONA else -cambio

    # Texto del estado para mostrar en consola.
    def describir(self, estado: EstadoCripta) -> str:
        # Turno a mostrar (nunca más de 6).
        turno = min(estado.turno, TURNOS_MAXIMOS)
        # Texto base del paladín con sus PV.
        paladin = f"Paladín {estado.pv_paladin}/{PV_PALADIN} PV"
        # Si tiene escudo...
        if estado.escudo_paladin:
            # ...lo anota.
            paladin += " [escudo]"
        # Anota si la poción está usada o disponible.
        paladin += " [poción usada]" if estado.pocion_usada else " [poción disponible]"
        # Texto base del nigromante con sus PV.
        nigromante = f"Nigromante {estado.pv_nigromante}/{PV_NIGROMANTE} PV"
        # Si tiene escudo...
        if estado.escudo_nigromante:
            # ...lo anota.
            nigromante += " [escudo]"
        # Anota si Drenar vida está usado o disponible.
        nigromante += " [drenar usado]" if estado.drenar_usado else " [drenar disponible]"
        # Línea final con turno, paladín y nigromante.
        return f"Turno {turno}/{TURNOS_MAXIMOS} | {paladin} | {nigromante}"

    # Método estático: no usa "self"; aplica un golpe del atacante al rival.
    @staticmethod
    def _golpear(estado: EstadoCripta, atacante: str, dano: int) -> EstadoCripta:
        # Si ataca la persona, el que recibe es el nigromante.
        if atacante == PERSONA:
            # Calcula PV y escudo del nigromante tras el daño.
            pv, escudo = recibir_dano(estado.pv_nigromante, estado.escudo_nigromante, dano)
            # LIB replace: copia el estado con los nuevos PV y escudo del nigromante.
            return replace(estado, pv_nigromante=pv, escudo_nigromante=escudo)
        # Si ataca el PNJ, el que recibe es el paladín: calcula sus PV y escudo.
        pv, escudo = recibir_dano(estado.pv_paladin, estado.escudo_paladin, dano)
        # LIB replace: copia el estado con los nuevos PV y escudo del paladín.
        return replace(estado, pv_paladin=pv, escudo_paladin=escudo)

    # Método estático: Drenar vida (daño al paladín + curación al nigromante).
    @staticmethod
    def _drenar(estado: EstadoCripta, dano: int) -> EstadoCripta:
        # Calcula PV y escudo del paladín tras el daño.
        pv, escudo = recibir_dano(estado.pv_paladin, estado.escudo_paladin, dano)
        # Daño REAL causado (después del escudo): PV antes menos PV después.
        causado = estado.pv_paladin - pv
        # LIB replace: copia el estado con todos los cambios a la vez.
        return replace(
            # Estado base.
            estado,
            # Nuevos PV del paladín.
            pv_paladin=pv,
            # Nuevo estado del escudo del paladín.
            escudo_paladin=escudo,
            # El nigromante se cura el daño real causado, sin pasar de su máximo (11).
            # [C11] MODIFICABLE (regla "por confirmar"): si se adopta la lectura de que cura el daño sin escudo,
            #       se usa "dano" en vez de "causado".
            pv_nigromante=min(PV_NIGROMANTE, estado.pv_nigromante + causado),
            # Marca Drenar vida como usado (solo una vez).
            drenar_usado=True,
        )
