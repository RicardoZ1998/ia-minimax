"""Propiedades que deben cumplir todas las opciones en todos los estados alcanzables."""

import unittest
from fractions import Fraction

from src.juego.contrato import EMPATE, GANA_PERSONA, GANA_PNJ, PERSONA, PNJ, TURNOS_MAXIMOS
from src.juego.opcion1_cripta import Cripta
from src.juego.opcion3_guarida import Guarida


def estados_alcanzables(juego):
    inicio = juego.estado_inicial()
    vistos = {inicio}
    pendientes = [inicio]
    while pendientes:
        estado = pendientes.pop()
        for accion in juego.acciones_legales(estado):
            for rama in juego.ramas(estado, accion):
                if rama.estado not in vistos:
                    vistos.add(rama.estado)
                    pendientes.append(rama.estado)
    return vistos


class PropiedadesComunes:
    juego = None
    utilidades_posibles = {GANA_PNJ, EMPATE, GANA_PERSONA}

    @classmethod
    def setUpClass(cls):
        cls.estados = estados_alcanzables(cls.juego)

    def test_hay_estados_alcanzables(self):
        self.assertGreater(len(self.estados), 1)

    def test_ramas_exactas_agrupadas_y_que_suman_uno(self):
        for estado in self.estados:
            for accion in self.juego.acciones_legales(estado):
                ramas = self.juego.ramas(estado, accion)
                self.assertEqual(sum(r.probabilidad for r in ramas), 1)
                self.assertTrue(all(type(r.probabilidad) is Fraction for r in ramas))
                self.assertEqual(len({r.estado for r in ramas}), len(ramas))

    def test_estados_no_terminales_tienen_acciones_sin_repetir(self):
        for estado in self.estados:
            acciones = self.juego.acciones_legales(estado)
            if self.juego.es_terminal(estado):
                self.assertEqual(acciones, [])
            else:
                self.assertTrue(acciones)
                self.assertEqual(len(set(acciones)), len(acciones))

    def test_turnos_avanzan_de_uno_en_uno_y_alternan(self):
        for estado in self.estados:
            if self.juego.es_terminal(estado):
                continue
            esperado = PERSONA if estado.turno % 2 == 1 else PNJ
            self.assertEqual(self.juego.jugador_actual(estado), esperado)
            for accion in self.juego.acciones_legales(estado):
                for rama in self.juego.ramas(estado, accion):
                    self.assertEqual(rama.estado.turno, estado.turno + 1)

    def test_nunca_se_pasa_de_seis_turnos(self):
        for estado in self.estados:
            self.assertLessEqual(estado.turno, TURNOS_MAXIMOS + 1)
            if estado.turno > TURNOS_MAXIMOS:
                self.assertTrue(self.juego.es_terminal(estado))

    def test_utilidad_valida_en_estados_terminales(self):
        for estado in self.estados:
            if self.juego.es_terminal(estado):
                self.assertIn(self.juego.utilidad(estado), self.utilidades_posibles)


class PropiedadesCripta(PropiedadesComunes, unittest.TestCase):
    juego = Cripta()

    def test_pv_dentro_de_los_limites(self):
        for estado in self.estados:
            self.assertTrue(0 <= estado.pv_paladin <= 12)
            self.assertTrue(0 <= estado.pv_nigromante <= 11)


class PropiedadesGuarida(PropiedadesComunes, unittest.TestCase):
    juego = Guarida()
    utilidades_posibles = {GANA_PNJ, GANA_PERSONA}

    def test_ruido_no_pasa_de_tres(self):
        for estado in self.estados:
            self.assertLessEqual(estado.ruido, 3)

    def test_tesoro_nunca_supera_el_total(self):
        for estado in self.estados:
            self.assertLessEqual(estado.puntos_tesoro, 5)


if __name__ == "__main__":
    unittest.main()
