import unittest
from fractions import Fraction

from src.juego.contrato import EMPATE, GANA_PERSONA, GANA_PNJ, PERSONA, PNJ, AccionIlegal
from src.juego.dados import Dado
from src.juego.opcion1_cripta import (
    DRENAR_VIDA,
    ESCUDO,
    ESPADA,
    GOLPE_SAGRADO,
    MALDICION,
    POCION,
    RAYO,
    Cripta,
    EstadoCripta,
    recibir_dano,
)


def mapa_de_ramas(ramas):
    return {(r.estado.pv_paladin, r.estado.pv_nigromante): r.probabilidad for r in ramas}


class PruebasEstadoInicial(unittest.TestCase):
    def setUp(self):
        self.juego = Cripta()

    def test_valores_iniciales(self):
        inicio = self.juego.estado_inicial()
        self.assertEqual(inicio, EstadoCripta(1, 12, 11))
        self.assertEqual(self.juego.jugador_actual(inicio), PERSONA)
        self.assertFalse(self.juego.es_terminal(inicio))

    def test_orden_de_acciones_segun_la_tabla(self):
        self.assertEqual(self.juego.acciones_legales(EstadoCripta(1, 12, 11)),
                         [ESPADA, GOLPE_SAGRADO, ESCUDO, POCION])
        self.assertEqual(self.juego.acciones_legales(EstadoCripta(2, 12, 11)),
                         [RAYO, MALDICION, ESCUDO, DRENAR_VIDA])

    def test_turnos_alternan_empezando_la_persona(self):
        self.assertEqual([self.juego.jugador_actual(EstadoCripta(t, 12, 11)) for t in range(1, 7)],
                         [PERSONA, PNJ, PERSONA, PNJ, PERSONA, PNJ])


class PruebasLegalidad(unittest.TestCase):
    def setUp(self):
        self.juego = Cripta()

    def test_escudo_no_es_legal_si_ya_esta_activo(self):
        self.assertNotIn(ESCUDO, self.juego.acciones_legales(EstadoCripta(1, 12, 11, escudo_paladin=True)))
        self.assertNotIn(ESCUDO, self.juego.acciones_legales(EstadoCripta(2, 12, 11, escudo_nigromante=True)))

    def test_pocion_y_drenar_solo_una_vez(self):
        self.assertNotIn(POCION, self.juego.acciones_legales(EstadoCripta(1, 12, 11, pocion_usada=True)))
        self.assertNotIn(DRENAR_VIDA, self.juego.acciones_legales(EstadoCripta(2, 12, 11, drenar_usado=True)))

    def test_no_se_mezclan_las_acciones_de_cada_personaje(self):
        with self.assertRaises(AccionIlegal):
            self.juego.resultados(EstadoCripta(1, 12, 11), RAYO)
        with self.assertRaises(AccionIlegal):
            self.juego.resultados(EstadoCripta(2, 12, 11), POCION)
        with self.assertRaises(AccionIlegal):
            self.juego.aplicar(EstadoCripta(1, 12, 11, pocion_usada=True), POCION, Dado(0))

    def test_estado_terminal_no_tiene_acciones(self):
        self.assertEqual(self.juego.acciones_legales(EstadoCripta(7, 5, 5)), [])
        self.assertEqual(self.juego.acciones_legales(EstadoCripta(3, 0, 5)), [])


class PruebasAcciones(unittest.TestCase):
    def setUp(self):
        self.juego = Cripta()

    def test_espada_hace_d4_de_dano(self):
        ramas = self.juego.ramas(EstadoCripta(1, 12, 11), ESPADA)
        self.assertEqual(mapa_de_ramas(ramas), {(12, pv): Fraction(1, 4) for pv in (10, 9, 8, 7)})
        self.assertTrue(all(r.estado.turno == 2 for r in ramas))

    def test_golpe_sagrado_es_seis_de_dano_con_probabilidad_un_medio(self):
        ramas = self.juego.ramas(EstadoCripta(1, 12, 11), GOLPE_SAGRADO)
        self.assertEqual(mapa_de_ramas(ramas), {(12, 11): Fraction(1, 2), (12, 5): Fraction(1, 2)})
        self.assertEqual(ramas[0].tirada, "d6=1, d6=2, d6=3")

    def test_escudo_reduce_tres_y_se_gasta(self):
        ramas = self.juego.ramas(EstadoCripta(1, 12, 11, escudo_nigromante=True), ESPADA)
        self.assertEqual(mapa_de_ramas(ramas), {(12, 11): Fraction(3, 4), (12, 10): Fraction(1, 4)})
        self.assertTrue(all(not r.estado.escudo_nigromante for r in ramas))

    def test_maldicion_fallida_no_gasta_el_escudo(self):
        ramas = self.juego.ramas(EstadoCripta(2, 12, 11, escudo_paladin=True), MALDICION)
        por_pv = {r.estado.pv_paladin: r.estado for r in ramas}
        self.assertTrue(por_pv[12].escudo_paladin)
        self.assertFalse(por_pv[9].escudo_paladin)

    def test_usar_escudo_no_tira_dado(self):
        ramas = self.juego.ramas(EstadoCripta(2, 12, 11), ESCUDO)
        self.assertEqual(len(ramas), 1)
        self.assertEqual(ramas[0].probabilidad, 1)
        self.assertTrue(ramas[0].estado.escudo_nigromante)

    def test_pocion_cura_d4_mas_2(self):
        ramas = self.juego.ramas(EstadoCripta(1, 5, 11), POCION)
        self.assertEqual(mapa_de_ramas(ramas), {(pv, 11): Fraction(1, 4) for pv in (8, 9, 10, 11)})
        self.assertTrue(all(r.estado.pocion_usada for r in ramas))

    def test_pocion_no_supera_los_pv_iniciales(self):
        ramas = self.juego.ramas(EstadoCripta(1, 10, 11), POCION)
        self.assertEqual(mapa_de_ramas(ramas), {(12, 11): Fraction(1)})

    def test_drenar_cura_el_dano_real_tras_el_escudo(self):
        ramas = self.juego.ramas(EstadoCripta(2, 10, 5, escudo_paladin=True), DRENAR_VIDA)
        self.assertEqual(mapa_de_ramas(ramas), {(10, 5): Fraction(3, 4), (9, 6): Fraction(1, 4)})
        self.assertTrue(all(r.estado.drenar_usado for r in ramas))

    def test_drenar_no_supera_los_pv_iniciales(self):
        ramas = self.juego.ramas(EstadoCripta(2, 12, 10), DRENAR_VIDA)
        self.assertEqual({r.estado.pv_nigromante for r in ramas}, {11})

    def test_recibir_dano_nunca_baja_de_cero(self):
        self.assertEqual(recibir_dano(2, False, 6), (0, False))
        self.assertEqual(recibir_dano(5, True, 2), (5, False))
        self.assertEqual(recibir_dano(5, True, 0), (5, True))


class PruebasEjemploDelEnunciado(unittest.TestCase):
    """Sección 3.1: turno 6, paladín 10 PV, nigromante 7 PV, sin escudos, con Drenar vida."""

    def setUp(self):
        self.juego = Cripta()
        self.estado = EstadoCripta(6, 10, 7)

    def test_rayo(self):
        self.assertEqual(mapa_de_ramas(self.juego.ramas(self.estado, RAYO)),
                         {(pv, 7): Fraction(1, 4) for pv in (9, 8, 7, 6)})

    def test_maldicion(self):
        self.assertEqual(mapa_de_ramas(self.juego.ramas(self.estado, MALDICION)),
                         {(4, 7): Fraction(1, 2), (10, 7): Fraction(1, 2)})

    def test_escudo(self):
        self.assertEqual(mapa_de_ramas(self.juego.ramas(self.estado, ESCUDO)), {(10, 7): Fraction(1)})

    def test_drenar(self):
        self.assertEqual(mapa_de_ramas(self.juego.ramas(self.estado, DRENAR_VIDA)),
                         {(9, 8): Fraction(1, 4), (8, 9): Fraction(1, 4),
                          (7, 10): Fraction(1, 4), (6, 11): Fraction(1, 4)})

    def test_utilidades_de_las_hojas_de_drenar(self):
        utilidades = [self.juego.utilidad(r.estado) for r in self.juego.ramas(self.estado, DRENAR_VIDA)]
        self.assertEqual(utilidades, [GANA_PERSONA, GANA_PNJ, GANA_PNJ, GANA_PNJ])


class PruebasFinDePartida(unittest.TestCase):
    def setUp(self):
        self.juego = Cripta()

    def test_llegar_a_cero_termina_de_inmediato(self):
        self.assertTrue(self.juego.es_terminal(EstadoCripta(3, 0, 4)))
        self.assertEqual(self.juego.utilidad(EstadoCripta(3, 0, 4)), GANA_PNJ)
        self.assertEqual(self.juego.utilidad(EstadoCripta(2, 4, 0)), GANA_PERSONA)

    def test_tras_seis_turnos_gana_quien_tenga_mas_pv(self):
        self.assertEqual(self.juego.utilidad(EstadoCripta(7, 5, 6)), GANA_PNJ)
        self.assertEqual(self.juego.utilidad(EstadoCripta(7, 6, 5)), GANA_PERSONA)
        self.assertEqual(self.juego.utilidad(EstadoCripta(7, 6, 6)), EMPATE)

    def test_utilidad_de_estado_no_terminal_falla(self):
        with self.assertRaises(ValueError):
            self.juego.utilidad(EstadoCripta(6, 6, 6))


if __name__ == "__main__":
    unittest.main()
