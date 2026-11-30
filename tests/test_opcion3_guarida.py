import unittest
from fractions import Fraction

from src.juego.contrato import GANA_PERSONA, GANA_PNJ, PERSONA, PNJ, AccionIlegal
from src.juego.opcion3_guarida import (
    A_DOS_PASOS,
    ATRAPAR,
    CAMINAR,
    CORRER,
    ESCONDERSE,
    ESPERAR,
    LANZAR_RED,
    MAPA,
    PATRULLAR,
    AccionGuarida,
    EstadoGuarida,
    Guarida,
)


class PruebasMapa(unittest.TestCase):
    def test_conexiones_son_simetricas(self):
        for sala, vecinas in MAPA.items():
            for vecina in vecinas:
                self.assertIn(sala, MAPA[vecina])

    def test_salas_a_dos_pasos(self):
        self.assertEqual(A_DOS_PASOS, {1: (4,), 2: (3, 5), 3: (2, 5), 4: (1,), 5: (2, 3)})


class PruebasEstadoInicial(unittest.TestCase):
    def setUp(self):
        self.juego = Guarida()

    def test_valores_iniciales(self):
        inicio = self.juego.estado_inicial()
        self.assertEqual((inicio.sala_picaro, inicio.sala_guardian, inicio.ruido), (1, 3, 0))
        self.assertEqual(inicio.puntos_tesoro, 0)
        self.assertEqual(self.juego.jugador_actual(inicio), PERSONA)

    def test_acciones_iniciales_del_picaro_en_orden(self):
        self.assertEqual(self.juego.acciones_legales(self.juego.estado_inicial()), [
            AccionGuarida(CAMINAR, 2), AccionGuarida(CAMINAR, 3),
            AccionGuarida(CORRER, 4), AccionGuarida(ESCONDERSE),
        ])


class PruebasPicaro(unittest.TestCase):
    def setUp(self):
        self.juego = Guarida()
        self.inicio = self.juego.estado_inicial()

    def test_caminar_sube_ruido_con_uno_o_dos(self):
        ramas = self.juego.ramas(self.inicio, AccionGuarida(CAMINAR, 2))
        self.assertEqual({r.estado.ruido: r.probabilidad for r in ramas},
                         {1: Fraction(1, 3), 0: Fraction(2, 3)})
        self.assertTrue(all(r.estado.sala_picaro == 2 and r.estado.puntos_tesoro == 2 for r in ramas))

    def test_correr_sube_ruido_sin_dado_y_recoge_solo_la_llegada(self):
        ramas = self.juego.ramas(self.inicio, AccionGuarida(CORRER, 4))
        self.assertEqual(len(ramas), 1)
        self.assertEqual(ramas[0].probabilidad, 1)
        llegada = ramas[0].estado
        self.assertEqual((llegada.sala_picaro, llegada.ruido), (4, 1))
        self.assertEqual(llegada.tesoros_recogidos, frozenset({4}))

    def test_un_tesoro_se_recoge_una_sola_vez(self):
        estado = EstadoGuarida(3, 4, 5, tesoros_recogidos=frozenset({2}))
        ida = self.juego.ramas(estado, AccionGuarida(CAMINAR, 2))[0].estado
        self.assertEqual(ida.puntos_tesoro, 2)

    def test_esconderse_y_dejar_de_estarlo_al_moverse(self):
        escondido = self.juego.ramas(self.inicio, AccionGuarida(ESCONDERSE))[0].estado
        self.assertTrue(escondido.escondido)
        self.assertEqual(escondido.sala_picaro, 1)
        sigue = self.juego.ramas(EstadoGuarida(3, 1, 4, escondido=True), AccionGuarida(ESCONDERSE))
        self.assertTrue(sigue[0].estado.escondido)
        movido = self.juego.ramas(EstadoGuarida(3, 1, 4, escondido=True), AccionGuarida(CAMINAR, 2))
        self.assertTrue(all(not r.estado.escondido for r in movido))

    def test_no_puede_caminar_a_sala_no_vecina(self):
        self.assertNotIn(AccionGuarida(CAMINAR, 4), self.juego.acciones_legales(self.inicio))
        with self.assertRaises(AccionIlegal):
            self.juego.resultados(self.inicio, AccionGuarida(PATRULLAR, 2))


class PruebasGuardian(unittest.TestCase):
    def setUp(self):
        self.juego = Guarida()

    def test_acciones_sin_picaro_cerca(self):
        self.assertEqual(self.juego.acciones_legales(EstadoGuarida(2, 5, 1)), [
            AccionGuarida(PATRULLAR, 2), AccionGuarida(PATRULLAR, 3), AccionGuarida(ESPERAR),
        ])

    def test_atrapar_en_la_misma_sala(self):
        acciones = self.juego.acciones_legales(EstadoGuarida(2, 4, 4))
        self.assertIn(AccionGuarida(ATRAPAR), acciones)
        self.assertNotIn(AccionGuarida(LANZAR_RED), acciones)

    def test_red_a_sala_vecina(self):
        acciones = self.juego.acciones_legales(EstadoGuarida(2, 1, 3))
        self.assertIn(AccionGuarida(LANZAR_RED), acciones)
        self.assertNotIn(AccionGuarida(ATRAPAR), acciones)
        self.assertEqual(acciones[-2:], [AccionGuarida(LANZAR_RED), AccionGuarida(ESPERAR)])

    def probabilidad_captura(self, estado, accion):
        return sum(r.probabilidad for r in self.juego.ramas(estado, AccionGuarida(accion))
                   if r.estado.capturado)

    def test_probabilidades_de_atrapar(self):
        self.assertEqual(self.probabilidad_captura(EstadoGuarida(2, 4, 4), ATRAPAR), Fraction(2, 3))
        self.assertEqual(self.probabilidad_captura(EstadoGuarida(2, 4, 4, escondido=True), ATRAPAR),
                         Fraction(1, 3))

    def test_probabilidades_de_lanzar_red(self):
        self.assertEqual(self.probabilidad_captura(EstadoGuarida(2, 1, 3), LANZAR_RED), Fraction(1, 2))
        self.assertEqual(self.probabilidad_captura(EstadoGuarida(2, 1, 3, escondido=True), LANZAR_RED),
                         Fraction(1, 6))

    def test_patrullar_mueve_al_guardian(self):
        ramas = self.juego.ramas(EstadoGuarida(2, 5, 3), AccionGuarida(PATRULLAR, 4))
        self.assertEqual([(r.probabilidad, r.estado.sala_guardian) for r in ramas], [(1, 4)])
        self.assertEqual(self.juego.jugador_actual(EstadoGuarida(2, 5, 3)), PNJ)


class PruebasFinDePartida(unittest.TestCase):
    def setUp(self):
        self.juego = Guarida()

    def test_captura_gana_el_guardian(self):
        estado = EstadoGuarida(3, 4, 4, capturado=True)
        self.assertTrue(self.juego.es_terminal(estado))
        self.assertEqual(self.juego.utilidad(estado), GANA_PNJ)

    def test_ruido_tres_despierta_al_dragon(self):
        estado = EstadoGuarida(4, 5, 1, ruido=3, tesoros_recogidos=frozenset({2, 4, 5}))
        self.assertTrue(self.juego.es_terminal(estado))
        self.assertEqual(self.juego.utilidad(estado), GANA_PNJ)

    def test_tras_seis_turnos_decide_el_tesoro(self):
        self.assertEqual(self.juego.utilidad(EstadoGuarida(7, 4, 1, tesoros_recogidos=frozenset({2, 4}))),
                         GANA_PERSONA)
        self.assertEqual(self.juego.utilidad(EstadoGuarida(7, 4, 1, tesoros_recogidos=frozenset({2}))),
                         GANA_PNJ)

    def test_tener_tesoro_antes_del_final_no_gana(self):
        self.assertFalse(self.juego.es_terminal(EstadoGuarida(5, 4, 1, tesoros_recogidos=frozenset({2, 4}))))


if __name__ == "__main__":
    unittest.main()
