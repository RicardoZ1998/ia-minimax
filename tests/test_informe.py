"""Verifica que el árbol manual del informe coincide con las partidas reales y con el motor."""

# LIB json: convierte texto JSON a diccionarios (para leer las partidas guardadas del informe).
import json
# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB fractions.Fraction: valores exactos con los que se comparan los resultados del motor.
from fractions import Fraction
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path

# El motor que se prueba.
from src.ia.expectiminimax import Expectiminimax
# Dado con semilla (para repetir las partidas guardadas).
from src.juego.dados import Dado
# Elementos de la Opción 1.
from src.juego.opcion1_cripta import ESCUDO, ESPADA, GOLPE_SAGRADO, MALDICION, RAYO, EstadoCripta
# Elementos de la Opción 3.
from src.juego.opcion3_guarida import (
    # Nombre de Caminar.
    CAMINAR,
    # Nombre de Correr.
    CORRER,
    # Nombre de Esconderse.
    ESCONDERSE,
    # Nombre de Esperar.
    ESPERAR,
    # Nombre de Lanzar red.
    LANZAR_RED,
    # Nombre de Patrullar.
    PATRULLAR,
    # Nombre de Atrapar.
    ATRAPAR,
    # Clase de acción.
    AccionGuarida,
    # Clase del estado.
    EstadoGuarida,
)
# Diccionario de opciones disponibles (1 y 3).
from src.juego.opciones import OPCIONES

# Atajo para escribir fracciones: F(1, 4) en vez de Fraction(1, 4).
F = Fraction
# Carpeta donde están las partidas guardadas del informe: <raíz>/resultados/partidas.
# [C1] MODIFICABLE: estas pruebas dependen de los archivos partida_informe_*.json; si se requiere otra partida de ejemplo, se cambian esos archivos y los valores esperados.
PARTIDAS = Path(__file__).resolve().parents[1] / "resultados" / "partidas"


# Vuelve a jugar una partida guardada, con su semilla y sus acciones.
def repetir_partida(nombre):
    """Vuelve a jugar un registro con su semilla y sus acciones; devuelve los estados al inicio de cada turno."""
    # LIB json.loads: lee el archivo JSON de la partida como diccionario.
    registro = json.loads((PARTIDAS / nombre).read_text(encoding="utf-8"))
    # Crea el juego de la opción guardada.
    juego = OPCIONES[registro["opcion"]]()
    # Dado con la misma semilla de la partida original.
    dado = Dado(registro["semilla"])
    # Estado inicial.
    estado = juego.estado_inicial()
    # Diccionario turno -> estado al inicio de ese turno.
    estados = {}
    # Recorre cada turno guardado.
    for turno in registro["turnos"]:
        # Guarda el estado antes de jugar ese turno.
        estados[turno["turno"]] = estado
        # Busca la acción legal cuyo texto coincide con la guardada (debe haber exactamente una).
        (accion,) = [a for a in juego.acciones_legales(estado)
                     if juego.describir_accion(a) == turno["accion"]]
        # Aplica la acción con el dado.
        resultado = juego.aplicar(estado, accion, dado)
        # LIB assert: si la tirada no coincide con la guardada, falla.
        assert resultado.tirada == turno["tirada"], (turno, resultado.tirada)
        # Avanza al nuevo estado.
        estado = resultado.estado
    # Devuelve el juego, el registro, los estados por turno y el estado final.
    return juego, registro, estados, estado


# Pruebas del árbol manual de la cripta.
class PruebasArbolCripta(unittest.TestCase):
    """Partida real: opción 1, semilla 5."""

    # LIB classmethod setUpClass: se ejecuta una sola vez antes de las pruebas de la clase.
    @classmethod
    def setUpClass(cls):
        # Repite la partida guardada de la cripta.
        cls.juego, cls.registro, cls.estados, cls.final = repetir_partida(
            "partida_informe_opcion1_semilla5.json")
        # Motor para la cripta.
        cls.motor = Expectiminimax(cls.juego)

    # Estado al inicio del turno 5.
    def test_estado_al_inicio_del_turno_5(self):
        # [C2] MODIFICABLE: si cambian las reglas o la partida, cambian estos valores (8 PV paladín, 6 PV nigromante).
        self.assertEqual(self.estados[5], EstadoCripta(5, 8, 6, pocion_usada=True, drenar_usado=True))

    # Valores del turno 5 (nodo MIN).
    def test_turno_5_min(self):
        # Decisión en el estado del turno 5.
        decision = self.motor.decidir(self.estados[5])
        # Valores esperados de cada acción.
        self.assertEqual(decision.valores,
                         [(ESPADA, F(-1, 8)), (GOLPE_SAGRADO, F(-3, 8)), (ESCUDO, F(0))])
        # Número de hojas recorridas (el informe lo cita).
        self.assertEqual(decision.nodos.terminal, 41)

    # Valores de los nodos MAX del turno 6.
    def test_nodos_max_del_turno_6(self):
        # Datos comunes a todos los estados del turno 6.
        base = dict(turno=6, pv_paladin=8, pocion_usada=True, drenar_usado=True)
        # Diccionario estado -> valores esperados de [Rayo, Maldición, Escudo].
        esperados = {
            EstadoCripta(pv_nigromante=5, **base): [F(-1, 4), F(0), F(-1)],
            EstadoCripta(pv_nigromante=4, **base): [F(-3, 4), F(0), F(-1)],
            EstadoCripta(pv_nigromante=3, **base): [F(-1), F(0), F(-1)],
            EstadoCripta(pv_nigromante=2, **base): [F(-1), F(-1, 2), F(-1)],
            EstadoCripta(pv_nigromante=6, **base): [F(1, 4), F(0), F(-1)],
            EstadoCripta(pv_nigromante=6, escudo_paladin=True, **base): [F(-1), F(0), F(-1)],
        }
        # Recorre cada estado.
        for estado, valores in esperados.items():
            # Decisión del PNJ en ese estado.
            decision = self.motor.decidir(estado)
            # Las acciones deben ser Rayo, Maldición y Escudo en ese orden.
            self.assertEqual([a for a, _ in decision.valores], [RAYO, MALDICION, ESCUDO])
            # Los valores deben coincidir con los esperados.
            self.assertEqual([v for _, v in decision.valores], valores, estado)

    # Lo que mostró el programa en la partida real coincide.
    def test_el_programa_mostro_lo_mismo_en_la_partida(self):
        # Turno 6 de la partida guardada.
        turno6 = self.registro["turnos"][5]
        # Valores que mostró el programa.
        self.assertEqual(turno6["valores"], {"Rayo": "-1", "Maldición": "0", "Escudo": "-1"})
        # Acción que escogió el PNJ.
        self.assertEqual(turno6["accion"], MALDICION)
        # Resultado final: ganó la persona (-1).
        self.assertEqual(self.registro["utilidad"], -1)


# Pruebas del árbol manual de la guarida.
class PruebasArbolGuarida(unittest.TestCase):
    """Partida real: opción 3, semilla 0."""

    # Se ejecuta una sola vez antes de las pruebas de la clase.
    @classmethod
    def setUpClass(cls):
        # Repite la partida guardada de la guarida.
        cls.juego, cls.registro, cls.estados, cls.final = repetir_partida(
            "partida_informe_opcion3_semilla0.json")
        # Motor para la guarida.
        cls.motor = Expectiminimax(cls.juego)

    # Estado al inicio del turno 5.
    def test_estado_al_inicio_del_turno_5(self):
        # Pícaro en 5, guardián en 4, ruido 1, tesoros de las salas 2 y 5.
        self.assertEqual(self.estados[5],
                         EstadoGuarida(5, 5, 4, ruido=1, tesoros_recogidos=frozenset({2, 5})))

    # Valores del turno 5 (nodo MIN).
    def test_turno_5_min(self):
        # Decisión en el estado del turno 5.
        decision = self.motor.decidir(self.estados[5])
        # Valores esperados de cada acción.
        self.assertEqual(decision.valores, [
            (AccionGuarida(CAMINAR, 4), F(1, 3)), (AccionGuarida(CORRER, 2), F(0)),
            (AccionGuarida(CORRER, 3), F(0)), (AccionGuarida(ESCONDERSE), F(-2, 3)),
        ])
        # Número de hojas recorridas (el informe lo cita).
        self.assertEqual(decision.nodos.terminal, 30)

    # Valores de los nodos MAX del turno 6.
    def test_nodos_max_del_turno_6(self):
        # Pícaro y guardián en la misma sala 4.
        misma_sala = self.motor.decidir(
            EstadoGuarida(6, 4, 4, ruido=1, tesoros_recogidos=frozenset({2, 4, 5})))
        # Elige Atrapar.
        self.assertEqual(misma_sala.accion, AccionGuarida(ATRAPAR))
        # Con valor 1/3.
        self.assertEqual(misma_sala.valor, F(1, 3))
        # Pícaro en sala vecina: sala 2 o sala 3.
        for sala, recogidos in ((2, {2, 5}), (3, {2, 3, 5})):
            # Decisión del guardián.
            vecina = self.motor.decidir(
                EstadoGuarida(6, sala, 4, ruido=2, tesoros_recogidos=frozenset(recogidos)))
            # Elige Lanzar red con valor 0.
            self.assertEqual((vecina.accion, vecina.valor), (AccionGuarida(LANZAR_RED), F(0)))
        # Estado real del turno 6 de la partida (pícaro escondido).
        escondido = self.motor.decidir(self.estados[6])
        # Valores esperados de cada acción.
        self.assertEqual(escondido.valores, [
            (AccionGuarida(PATRULLAR, 2), F(-1)), (AccionGuarida(PATRULLAR, 3), F(-1)),
            (AccionGuarida(PATRULLAR, 5), F(-1)), (AccionGuarida(LANZAR_RED), F(-2, 3)),
            (AccionGuarida(ESPERAR), F(-1)),
        ])

    # Lo que mostró el programa en la partida real coincide.
    def test_el_programa_mostro_lo_mismo_en_la_partida(self):
        # Turno 6 de la partida guardada.
        turno6 = self.registro["turnos"][5]
        # Acción que escogió el PNJ.
        self.assertEqual(turno6["accion"], "Lanzar red")
        # Valor que mostró el programa para Lanzar red.
        self.assertEqual(turno6["valores"]["Lanzar red"], "-2/3")
        # Resultado final: ganó la persona (-1).
        self.assertEqual(self.registro["utilidad"], -1)


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
