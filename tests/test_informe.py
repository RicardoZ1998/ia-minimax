"""Verifica que el árbol manual del informe coincide con las partidas reales y con el motor."""

import json
import unittest
from fractions import Fraction
from pathlib import Path

from src.ia.expectiminimax import Expectiminimax
from src.juego.dados import Dado
from src.juego.opcion1_cripta import ESCUDO, ESPADA, GOLPE_SAGRADO, MALDICION, RAYO, EstadoCripta
from src.juego.opcion3_guarida import (
    CAMINAR,
    CORRER,
    ESCONDERSE,
    ESPERAR,
    LANZAR_RED,
    PATRULLAR,
    ATRAPAR,
    AccionGuarida,
    EstadoGuarida,
)
from src.juego.opciones import OPCIONES

F = Fraction
PARTIDAS = Path(__file__).resolve().parents[1] / "resultados" / "partidas"


def repetir_partida(nombre):
    """Vuelve a jugar un registro con su semilla y sus acciones; devuelve los estados al inicio de cada turno."""
    registro = json.loads((PARTIDAS / nombre).read_text(encoding="utf-8"))
    juego = OPCIONES[registro["opcion"]]()
    dado = Dado(registro["semilla"])
    estado = juego.estado_inicial()
    estados = {}
    for turno in registro["turnos"]:
        estados[turno["turno"]] = estado
        (accion,) = [a for a in juego.acciones_legales(estado)
                     if juego.describir_accion(a) == turno["accion"]]
        resultado = juego.aplicar(estado, accion, dado)
        assert resultado.tirada == turno["tirada"], (turno, resultado.tirada)
        estado = resultado.estado
    return juego, registro, estados, estado


class PruebasArbolCripta(unittest.TestCase):
    """Partida real: opción 1, semilla 5."""

    @classmethod
    def setUpClass(cls):
        cls.juego, cls.registro, cls.estados, cls.final = repetir_partida(
            "partida_informe_opcion1_semilla5.json")
        cls.motor = Expectiminimax(cls.juego)

    def test_estado_al_inicio_del_turno_5(self):
        self.assertEqual(self.estados[5], EstadoCripta(5, 8, 6, pocion_usada=True, drenar_usado=True))

    def test_turno_5_min(self):
        decision = self.motor.decidir(self.estados[5])
        self.assertEqual(decision.valores,
                         [(ESPADA, F(-1, 8)), (GOLPE_SAGRADO, F(-3, 8)), (ESCUDO, F(0))])
        self.assertEqual(decision.nodos.terminal, 41)

    def test_nodos_max_del_turno_6(self):
        base = dict(turno=6, pv_paladin=8, pocion_usada=True, drenar_usado=True)
        esperados = {
            EstadoCripta(pv_nigromante=5, **base): [F(-1, 4), F(0), F(-1)],
            EstadoCripta(pv_nigromante=4, **base): [F(-3, 4), F(0), F(-1)],
            EstadoCripta(pv_nigromante=3, **base): [F(-1), F(0), F(-1)],
            EstadoCripta(pv_nigromante=2, **base): [F(-1), F(-1, 2), F(-1)],
            EstadoCripta(pv_nigromante=6, **base): [F(1, 4), F(0), F(-1)],
            EstadoCripta(pv_nigromante=6, escudo_paladin=True, **base): [F(-1), F(0), F(-1)],
        }
        for estado, valores in esperados.items():
            decision = self.motor.decidir(estado)
            self.assertEqual([a for a, _ in decision.valores], [RAYO, MALDICION, ESCUDO])
            self.assertEqual([v for _, v in decision.valores], valores, estado)

    def test_el_programa_mostro_lo_mismo_en_la_partida(self):
        turno6 = self.registro["turnos"][5]
        self.assertEqual(turno6["valores"], {"Rayo": "-1", "Maldición": "0", "Escudo": "-1"})
        self.assertEqual(turno6["accion"], MALDICION)
        self.assertEqual(self.registro["utilidad"], -1)


class PruebasArbolGuarida(unittest.TestCase):
    """Partida real: opción 3, semilla 0."""

    @classmethod
    def setUpClass(cls):
        cls.juego, cls.registro, cls.estados, cls.final = repetir_partida(
            "partida_informe_opcion3_semilla0.json")
        cls.motor = Expectiminimax(cls.juego)

    def test_estado_al_inicio_del_turno_5(self):
        self.assertEqual(self.estados[5],
                         EstadoGuarida(5, 5, 4, ruido=1, tesoros_recogidos=frozenset({2, 5})))

    def test_turno_5_min(self):
        decision = self.motor.decidir(self.estados[5])
        self.assertEqual(decision.valores, [
            (AccionGuarida(CAMINAR, 4), F(1, 3)), (AccionGuarida(CORRER, 2), F(0)),
            (AccionGuarida(CORRER, 3), F(0)), (AccionGuarida(ESCONDERSE), F(-2, 3)),
        ])
        self.assertEqual(decision.nodos.terminal, 30)

    def test_nodos_max_del_turno_6(self):
        misma_sala = self.motor.decidir(
            EstadoGuarida(6, 4, 4, ruido=1, tesoros_recogidos=frozenset({2, 4, 5})))
        self.assertEqual(misma_sala.accion, AccionGuarida(ATRAPAR))
        self.assertEqual(misma_sala.valor, F(1, 3))
        for sala, recogidos in ((2, {2, 5}), (3, {2, 3, 5})):
            vecina = self.motor.decidir(
                EstadoGuarida(6, sala, 4, ruido=2, tesoros_recogidos=frozenset(recogidos)))
            self.assertEqual((vecina.accion, vecina.valor), (AccionGuarida(LANZAR_RED), F(0)))
        escondido = self.motor.decidir(self.estados[6])
        self.assertEqual(escondido.valores, [
            (AccionGuarida(PATRULLAR, 2), F(-1)), (AccionGuarida(PATRULLAR, 3), F(-1)),
            (AccionGuarida(PATRULLAR, 5), F(-1)), (AccionGuarida(LANZAR_RED), F(-2, 3)),
            (AccionGuarida(ESPERAR), F(-1)),
        ])

    def test_el_programa_mostro_lo_mismo_en_la_partida(self):
        turno6 = self.registro["turnos"][5]
        self.assertEqual(turno6["accion"], "Lanzar red")
        self.assertEqual(turno6["valores"]["Lanzar red"], "-2/3")
        self.assertEqual(self.registro["utilidad"], -1)


if __name__ == "__main__":
    unittest.main()
