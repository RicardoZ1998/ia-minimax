# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB fractions.Fraction: probabilidades exactas con las que se comparan las ramas.
from fractions import Fraction

# Constantes y error del contrato.
from src.juego.contrato import EMPATE, GANA_PERSONA, GANA_PNJ, PERSONA, PNJ, AccionIlegal
# Dado con semilla (se usa en una prueba de aplicar).
from src.juego.dados import Dado
# Elementos de la Opción 1 que se prueban.
from src.juego.opcion1_cripta import (
    # Nombre de la acción Drenar vida.
    DRENAR_VIDA,
    # Nombre de la acción Escudo.
    ESCUDO,
    # Nombre de la acción Espada.
    ESPADA,
    # Nombre de la acción Golpe sagrado.
    GOLPE_SAGRADO,
    # Nombre de la acción Maldición.
    MALDICION,
    # Nombre de la acción Poción.
    POCION,
    # Nombre de la acción Rayo.
    RAYO,
    # Clase del juego.
    Cripta,
    # Clase del estado.
    EstadoCripta,
    # Función que aplica daño considerando el escudo.
    recibir_dano,
)


# Convierte una lista de ramas en {(PV paladín, PV nigromante): probabilidad} para comparar fácil.
def mapa_de_ramas(ramas):
    # Diccionario con un par de PV como clave y la probabilidad como valor.
    return {(r.estado.pv_paladin, r.estado.pv_nigromante): r.probabilidad for r in ramas}


# Pruebas del estado inicial.
class PruebasEstadoInicial(unittest.TestCase):
    # LIB setUp: se ejecuta antes de CADA prueba; crea el juego.
    def setUp(self):
        # Juego de la cripta.
        self.juego = Cripta()

    # Comprueba los valores iniciales.
    def test_valores_iniciales(self):
        # Estado inicial.
        inicio = self.juego.estado_inicial()
        # [C1] MODIFICABLE: al cambiar los PV iniciales, se cambian el 12 y el 11 (aquí y en otras pruebas).
        self.assertEqual(inicio, EstadoCripta(1, 12, 11))
        # Debe empezar la persona.
        self.assertEqual(self.juego.jugador_actual(inicio), PERSONA)
        # LIB assertFalse: falla si la condición es verdadera. El estado inicial no es terminal.
        self.assertFalse(self.juego.es_terminal(inicio))

    # Comprueba el orden de acciones (es el desempate).
    def test_orden_de_acciones_segun_la_tabla(self):
        # Acciones del paladín en el turno 1.
        self.assertEqual(self.juego.acciones_legales(EstadoCripta(1, 12, 11)),
                         [ESPADA, GOLPE_SAGRADO, ESCUDO, POCION])
        # Acciones del nigromante en el turno 2.
        self.assertEqual(self.juego.acciones_legales(EstadoCripta(2, 12, 11)),
                         [RAYO, MALDICION, ESCUDO, DRENAR_VIDA])

    # Comprueba que los turnos se alternan empezando la persona.
    def test_turnos_alternan_empezando_la_persona(self):
        # Jugador de cada turno del 1 al 6.
        self.assertEqual([self.juego.jugador_actual(EstadoCripta(t, 12, 11)) for t in range(1, 7)],
                         [PERSONA, PNJ, PERSONA, PNJ, PERSONA, PNJ])


# Pruebas de qué acciones son legales.
class PruebasLegalidad(unittest.TestCase):
    # Se ejecuta antes de cada prueba.
    def setUp(self):
        # Juego de la cripta.
        self.juego = Cripta()

    # El escudo no se puede repetir si ya está activo.
    def test_escudo_no_es_legal_si_ya_esta_activo(self):
        # LIB assertNotIn: falla si el elemento SÍ está en la lista. Paladín con escudo activo.
        self.assertNotIn(ESCUDO, self.juego.acciones_legales(EstadoCripta(1, 12, 11, escudo_paladin=True)))
        # Nigromante con escudo activo.
        self.assertNotIn(ESCUDO, self.juego.acciones_legales(EstadoCripta(2, 12, 11, escudo_nigromante=True)))

    # Poción y Drenar vida solo se usan una vez.
    def test_pocion_y_drenar_solo_una_vez(self):
        # Poción ya usada.
        self.assertNotIn(POCION, self.juego.acciones_legales(EstadoCripta(1, 12, 11, pocion_usada=True)))
        # Drenar vida ya usada.
        self.assertNotIn(DRENAR_VIDA, self.juego.acciones_legales(EstadoCripta(2, 12, 11, drenar_usado=True)))

    # Cada personaje solo puede usar sus propias acciones.
    def test_no_se_mezclan_las_acciones_de_cada_personaje(self):
        # LIB assertRaises: la prueba pasa solo si dentro del bloque se lanza ese error.
        with self.assertRaises(AccionIlegal):
            # El paladín no puede usar Rayo.
            self.juego.resultados(EstadoCripta(1, 12, 11), RAYO)
        # Segundo caso.
        with self.assertRaises(AccionIlegal):
            # El nigromante no puede usar Poción.
            self.juego.resultados(EstadoCripta(2, 12, 11), POCION)
        # Tercer caso.
        with self.assertRaises(AccionIlegal):
            # Poción ya usada: aplicar la rechaza.
            self.juego.aplicar(EstadoCripta(1, 12, 11, pocion_usada=True), POCION, Dado(0))

    # Un estado terminal no tiene acciones.
    def test_estado_terminal_no_tiene_acciones(self):
        # Turno 7: ya se jugaron los 6 turnos.
        self.assertEqual(self.juego.acciones_legales(EstadoCripta(7, 5, 5)), [])
        # El paladín tiene 0 PV.
        self.assertEqual(self.juego.acciones_legales(EstadoCripta(3, 0, 5)), [])


# Pruebas del efecto de cada acción.
class PruebasAcciones(unittest.TestCase):
    # Se ejecuta antes de cada prueba.
    def setUp(self):
        # Juego de la cripta.
        self.juego = Cripta()

    # Espada: d4 de daño.
    def test_espada_hace_d4_de_dano(self):
        # Ramas de la Espada en el estado inicial.
        ramas = self.juego.ramas(EstadoCripta(1, 12, 11), ESPADA)
        # El nigromante queda con 10, 9, 8 o 7 PV, cada uno con 1/4.
        self.assertEqual(mapa_de_ramas(ramas), {(12, pv): Fraction(1, 4) for pv in (10, 9, 8, 7)})
        # Todas las ramas pasan al turno 2.
        self.assertTrue(all(r.estado.turno == 2 for r in ramas))

    # Golpe sagrado: 6 de daño con probabilidad 1/2.
    def test_golpe_sagrado_es_seis_de_dano_con_probabilidad_un_medio(self):
        # Ramas del Golpe sagrado.
        ramas = self.juego.ramas(EstadoCripta(1, 12, 11), GOLPE_SAGRADO)
        # [C2] MODIFICABLE: al cambiar el daño del golpe fuerte (6) se cambia el 5 (11 - 6).
        self.assertEqual(mapa_de_ramas(ramas), {(12, 11): Fraction(1, 2), (12, 5): Fraction(1, 2)})
        # La primera rama junta los fallos d6=1, 2, 3.
        self.assertEqual(ramas[0].tirada, "d6=1, d6=2, d6=3")

    # El escudo reduce 3 y se gasta.
    def test_escudo_reduce_tres_y_se_gasta(self):
        # Espada contra un nigromante con escudo.
        ramas = self.juego.ramas(EstadoCripta(1, 12, 11, escudo_nigromante=True), ESPADA)
        # [C3] MODIFICABLE: al cambiar la reducción del escudo (3), cambian estas probabilidades.
        self.assertEqual(mapa_de_ramas(ramas), {(12, 11): Fraction(3, 4), (12, 10): Fraction(1, 4)})
        # El escudo queda gastado en todas las ramas.
        self.assertTrue(all(not r.estado.escudo_nigromante for r in ramas))

    # Una Maldición fallida no gasta el escudo.
    def test_maldicion_fallida_no_gasta_el_escudo(self):
        # Maldición contra un paladín con escudo.
        ramas = self.juego.ramas(EstadoCripta(2, 12, 11, escudo_paladin=True), MALDICION)
        # Diccionario PV del paladín -> estado.
        por_pv = {r.estado.pv_paladin: r.estado for r in ramas}
        # [C4] MODIFICABLE (regla "por confirmar"): si el escudo SÍ se gasta con un fallo, estas dos líneas cambian.
        # Con 12 PV (maldición falló) el escudo sigue activo.
        self.assertTrue(por_pv[12].escudo_paladin)
        # Con 9 PV (maldición acertó, 6-3=3 de daño) el escudo se gastó.
        self.assertFalse(por_pv[9].escudo_paladin)

    # Usar escudo no tira dado.
    def test_usar_escudo_no_tira_dado(self):
        # Ramas de Escudo del nigromante.
        ramas = self.juego.ramas(EstadoCripta(2, 12, 11), ESCUDO)
        # Solo una rama.
        self.assertEqual(len(ramas), 1)
        # Con probabilidad 1.
        self.assertEqual(ramas[0].probabilidad, 1)
        # El escudo del nigromante queda activo.
        self.assertTrue(ramas[0].estado.escudo_nigromante)

    # La poción cura d4 + 2.
    def test_pocion_cura_d4_mas_2(self):
        # Poción con el paladín en 5 PV.
        ramas = self.juego.ramas(EstadoCripta(1, 5, 11), POCION)
        # [C5] MODIFICABLE: al cambiar la curación (d4 + 2), cambia el rango (8, 9, 10, 11).
        self.assertEqual(mapa_de_ramas(ramas), {(pv, 11): Fraction(1, 4) for pv in (8, 9, 10, 11)})
        # La poción queda marcada como usada.
        self.assertTrue(all(r.estado.pocion_usada for r in ramas))

    # La poción no pasa del máximo de PV.
    def test_pocion_no_supera_los_pv_iniciales(self):
        # Poción con el paladín en 10 PV.
        ramas = self.juego.ramas(EstadoCripta(1, 10, 11), POCION)
        # Siempre queda en 12 (el máximo) con probabilidad 1.
        self.assertEqual(mapa_de_ramas(ramas), {(12, 11): Fraction(1)})

    # Drenar vida cura el daño real (después del escudo).
    def test_drenar_cura_el_dano_real_tras_el_escudo(self):
        # Drenar vida contra un paladín con escudo.
        ramas = self.juego.ramas(EstadoCripta(2, 10, 5, escudo_paladin=True), DRENAR_VIDA)
        # [C6] MODIFICABLE (regla "por confirmar"): si Drenar cura el daño sin escudo, cambian estos valores.
        self.assertEqual(mapa_de_ramas(ramas), {(10, 5): Fraction(3, 4), (9, 6): Fraction(1, 4)})
        # Drenar vida queda marcada como usada.
        self.assertTrue(all(r.estado.drenar_usado for r in ramas))

    # Drenar vida no pasa del máximo de PV del nigromante.
    def test_drenar_no_supera_los_pv_iniciales(self):
        # Drenar vida con el nigromante en 10 PV.
        ramas = self.juego.ramas(EstadoCripta(2, 12, 10), DRENAR_VIDA)
        # Siempre queda en 11 (el máximo).
        self.assertEqual({r.estado.pv_nigromante for r in ramas}, {11})

    # El daño nunca baja los PV de 0.
    def test_recibir_dano_nunca_baja_de_cero(self):
        # 2 PV sin escudo y 6 de daño: queda en 0.
        self.assertEqual(recibir_dano(2, False, 6), (0, False))
        # 5 PV con escudo y 2 de daño: el escudo absorbe todo y se gasta.
        self.assertEqual(recibir_dano(5, True, 2), (5, False))
        # 5 PV con escudo y 0 de daño: el escudo NO se gasta.
        self.assertEqual(recibir_dano(5, True, 0), (5, True))


# Pruebas con el ejemplo numérico del enunciado.
class PruebasEjemploDelEnunciado(unittest.TestCase):
    """Sección 3.1: turno 6, paladín 10 PV, nigromante 7 PV, sin escudos, con Drenar vida."""

    # Se ejecuta antes de cada prueba.
    def setUp(self):
        # Juego de la cripta.
        self.juego = Cripta()
        # Estado del ejemplo del enunciado.
        self.estado = EstadoCripta(6, 10, 7)

    # Rayo: d4 de daño.
    def test_rayo(self):
        # El paladín queda con 9, 8, 7 o 6 PV, 1/4 cada uno.
        self.assertEqual(mapa_de_ramas(self.juego.ramas(self.estado, RAYO)),
                         {(pv, 7): Fraction(1, 4) for pv in (9, 8, 7, 6)})

    # Maldición: 6 de daño con probabilidad 1/2.
    def test_maldicion(self):
        # Acierta: paladín 4 PV; falla: 10 PV.
        self.assertEqual(mapa_de_ramas(self.juego.ramas(self.estado, MALDICION)),
                         {(4, 7): Fraction(1, 2), (10, 7): Fraction(1, 2)})

    # Escudo: no cambia los PV.
    def test_escudo(self):
        # Una sola rama sin cambios de PV.
        self.assertEqual(mapa_de_ramas(self.juego.ramas(self.estado, ESCUDO)), {(10, 7): Fraction(1)})

    # Drenar vida: daño al paladín y curación al nigromante.
    def test_drenar(self):
        # Por cada cara d4, el paladín pierde "cara" y el nigromante gana "cara".
        self.assertEqual(mapa_de_ramas(self.juego.ramas(self.estado, DRENAR_VIDA)),
                         {(9, 8): Fraction(1, 4), (8, 9): Fraction(1, 4),
                          (7, 10): Fraction(1, 4), (6, 11): Fraction(1, 4)})

    # Utilidades de las hojas de Drenar vida (turno 7, fin de partida).
    def test_utilidades_de_las_hojas_de_drenar(self):
        # Utilidad de cada rama.
        utilidades = [self.juego.utilidad(r.estado) for r in self.juego.ramas(self.estado, DRENAR_VIDA)]
        # 9-8 gana la persona; 8-9, 7-10 y 6-11 ganan el PNJ.
        self.assertEqual(utilidades, [GANA_PERSONA, GANA_PNJ, GANA_PNJ, GANA_PNJ])


# Pruebas del fin de la partida.
class PruebasFinDePartida(unittest.TestCase):
    # Se ejecuta antes de cada prueba.
    def setUp(self):
        # Juego de la cripta.
        self.juego = Cripta()

    # Llegar a 0 PV termina de inmediato.
    def test_llegar_a_cero_termina_de_inmediato(self):
        # Paladín en 0 PV: estado terminal.
        self.assertTrue(self.juego.es_terminal(EstadoCripta(3, 0, 4)))
        # Gana el PNJ.
        self.assertEqual(self.juego.utilidad(EstadoCripta(3, 0, 4)), GANA_PNJ)
        # Nigromante en 0 PV: gana la persona.
        self.assertEqual(self.juego.utilidad(EstadoCripta(2, 4, 0)), GANA_PERSONA)

    # Tras 6 turnos gana quien tenga más PV.
    def test_tras_seis_turnos_gana_quien_tenga_mas_pv(self):
        # Paladín 5, nigromante 6: gana el PNJ.
        self.assertEqual(self.juego.utilidad(EstadoCripta(7, 5, 6)), GANA_PNJ)
        # Paladín 6, nigromante 5: gana la persona.
        self.assertEqual(self.juego.utilidad(EstadoCripta(7, 6, 5)), GANA_PERSONA)
        # 6 contra 6: empate.
        self.assertEqual(self.juego.utilidad(EstadoCripta(7, 6, 6)), EMPATE)

    # Pedir la utilidad de un estado no terminal es un error.
    def test_utilidad_de_estado_no_terminal_falla(self):
        # Se espera ValueError.
        with self.assertRaises(ValueError):
            # El turno 6 aún no es terminal.
            self.juego.utilidad(EstadoCripta(6, 6, 6))


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
