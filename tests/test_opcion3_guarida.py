# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB fractions.Fraction: probabilidades exactas con las que se comparan las ramas.
from fractions import Fraction

# Constantes y error del contrato.
from src.juego.contrato import GANA_PERSONA, GANA_PNJ, PERSONA, PNJ, AccionIlegal
# Elementos de la Opción 3 que se prueban.
from src.juego.opcion3_guarida import (
    # Tabla de salas a 2 pasos.
    A_DOS_PASOS,
    # Nombre de la acción Atrapar.
    ATRAPAR,
    # Nombre de la acción Caminar.
    CAMINAR,
    # Nombre de la acción Correr.
    CORRER,
    # Nombre de la acción Esconderse.
    ESCONDERSE,
    # Nombre de la acción Esperar.
    ESPERAR,
    # Nombre de la acción Lanzar red.
    LANZAR_RED,
    # Mapa de salas.
    MAPA,
    # Nombre de la acción Patrullar.
    PATRULLAR,
    # Clase de acción.
    AccionGuarida,
    # Clase del estado.
    EstadoGuarida,
    # Clase del juego.
    Guarida,
)


# Pruebas del mapa.
class PruebasMapa(unittest.TestCase):
    # Las conexiones deben ser de ida y vuelta.
    def test_conexiones_son_simetricas(self):
        # Recorre cada sala con sus vecinas.
        for sala, vecinas in MAPA.items():
            # Recorre cada vecina.
            for vecina in vecinas:
                # LIB assertIn: falla si el elemento NO está. La vecina también debe conectar con la sala.
                self.assertIn(sala, MAPA[vecina])

    # Comprueba las salas a exactamente 2 pasos.
    def test_salas_a_dos_pasos(self):
        # [C1] MODIFICABLE: al cambiar el mapa o la regla de Correr, se actualiza este diccionario.
        self.assertEqual(A_DOS_PASOS, {1: (4,), 2: (3, 5), 3: (2, 5), 4: (1,), 5: (2, 3)})


# Pruebas del estado inicial.
class PruebasEstadoInicial(unittest.TestCase):
    # LIB setUp: se ejecuta antes de CADA prueba; crea el juego.
    def setUp(self):
        # Juego de la guarida.
        self.juego = Guarida()

    # Comprueba los valores iniciales.
    def test_valores_iniciales(self):
        # Estado inicial.
        inicio = self.juego.estado_inicial()
        # [C2] MODIFICABLE: al cambiar las posiciones iniciales, se cambian el 1 y el 3.
        self.assertEqual((inicio.sala_picaro, inicio.sala_guardian, inicio.ruido), (1, 3, 0))
        # Empieza sin tesoro.
        self.assertEqual(inicio.puntos_tesoro, 0)
        # Empieza la persona.
        self.assertEqual(self.juego.jugador_actual(inicio), PERSONA)

    # Comprueba las acciones iniciales del pícaro y su orden.
    def test_acciones_iniciales_del_picaro_en_orden(self):
        # Caminar a 2, Caminar a 3, Correr a 4 y Esconderse.
        self.assertEqual(self.juego.acciones_legales(self.juego.estado_inicial()), [
            AccionGuarida(CAMINAR, 2), AccionGuarida(CAMINAR, 3),
            AccionGuarida(CORRER, 4), AccionGuarida(ESCONDERSE),
        ])


# Pruebas de las acciones del pícaro.
class PruebasPicaro(unittest.TestCase):
    # Se ejecuta antes de cada prueba.
    def setUp(self):
        # Juego de la guarida.
        self.juego = Guarida()
        # Estado inicial.
        self.inicio = self.juego.estado_inicial()

    # Caminar sube el ruido con 1 o 2 en el d6.
    def test_caminar_sube_ruido_con_uno_o_dos(self):
        # Ramas de Caminar a la sala 2.
        ramas = self.juego.ramas(self.inicio, AccionGuarida(CAMINAR, 2))
        # [C3] MODIFICABLE: al cambiar la probabilidad de ruido al caminar, cambian 1/3 y 2/3.
        self.assertEqual({r.estado.ruido: r.probabilidad for r in ramas},
                         {1: Fraction(1, 3), 0: Fraction(2, 3)})
        # En todas las ramas el pícaro está en la sala 2 y recogió 2 puntos de tesoro.
        self.assertTrue(all(r.estado.sala_picaro == 2 and r.estado.puntos_tesoro == 2 for r in ramas))

    # Correr: ruido seguro, sin dado, y solo recoge el tesoro de la llegada.
    def test_correr_sube_ruido_sin_dado_y_recoge_solo_la_llegada(self):
        # Ramas de Correr a la sala 4.
        ramas = self.juego.ramas(self.inicio, AccionGuarida(CORRER, 4))
        # Una sola rama.
        self.assertEqual(len(ramas), 1)
        # Con probabilidad 1.
        self.assertEqual(ramas[0].probabilidad, 1)
        # Estado de llegada.
        llegada = ramas[0].estado
        # Sala 4 y ruido 1.
        self.assertEqual((llegada.sala_picaro, llegada.ruido), (4, 1))
        # Solo recogió el tesoro de la sala 4.
        self.assertEqual(llegada.tesoros_recogidos, frozenset({4}))

    # Un tesoro se recoge una sola vez.
    def test_un_tesoro_se_recoge_una_sola_vez(self):
        # Estado donde el tesoro de la sala 2 ya fue recogido.
        estado = EstadoGuarida(3, 4, 5, tesoros_recogidos=frozenset({2}))
        # Camina a la sala 2 otra vez.
        ida = self.juego.ramas(estado, AccionGuarida(CAMINAR, 2))[0].estado
        # Los puntos siguen en 2 (no se suman de nuevo).
        self.assertEqual(ida.puntos_tesoro, 2)

    # Esconderse y dejar de estarlo al moverse.
    def test_esconderse_y_dejar_de_estarlo_al_moverse(self):
        # Estado tras esconderse.
        escondido = self.juego.ramas(self.inicio, AccionGuarida(ESCONDERSE))[0].estado
        # Queda escondido.
        self.assertTrue(escondido.escondido)
        # Y no se movió.
        self.assertEqual(escondido.sala_picaro, 1)
        # Esconderse estando escondido.
        sigue = self.juego.ramas(EstadoGuarida(3, 1, 4, escondido=True), AccionGuarida(ESCONDERSE))
        # Sigue escondido.
        self.assertTrue(sigue[0].estado.escondido)
        # Caminar estando escondido.
        movido = self.juego.ramas(EstadoGuarida(3, 1, 4, escondido=True), AccionGuarida(CAMINAR, 2))
        # Al moverse deja de estar escondido en todas las ramas.
        self.assertTrue(all(not r.estado.escondido for r in movido))

    # No se puede caminar a una sala no vecina.
    def test_no_puede_caminar_a_sala_no_vecina(self):
        # LIB assertNotIn: falla si el elemento SÍ está. Caminar a la 4 desde la 1 no es legal.
        self.assertNotIn(AccionGuarida(CAMINAR, 4), self.juego.acciones_legales(self.inicio))
        # LIB assertRaises: pasa solo si se lanza el error.
        with self.assertRaises(AccionIlegal):
            # Patrullar es acción del guardián, no del pícaro.
            self.juego.resultados(self.inicio, AccionGuarida(PATRULLAR, 2))


# Pruebas de las acciones del guardián.
class PruebasGuardian(unittest.TestCase):
    # Se ejecuta antes de cada prueba.
    def setUp(self):
        # Juego de la guarida.
        self.juego = Guarida()

    # Sin pícaro cerca solo hay Patrullar y Esperar.
    def test_acciones_sin_picaro_cerca(self):
        # Guardián en la sala 1 y pícaro en la 5 (lejos).
        self.assertEqual(self.juego.acciones_legales(EstadoGuarida(2, 5, 1)), [
            AccionGuarida(PATRULLAR, 2), AccionGuarida(PATRULLAR, 3), AccionGuarida(ESPERAR),
        ])

    # Atrapar solo si están en la misma sala.
    def test_atrapar_en_la_misma_sala(self):
        # Pícaro y guardián en la sala 4.
        acciones = self.juego.acciones_legales(EstadoGuarida(2, 4, 4))
        # Atrapar está disponible.
        self.assertIn(AccionGuarida(ATRAPAR), acciones)
        # Lanzar red no.
        self.assertNotIn(AccionGuarida(LANZAR_RED), acciones)

    # Lanzar red solo a una sala vecina.
    def test_red_a_sala_vecina(self):
        # Pícaro en la 1 y guardián en la 3 (vecinas).
        acciones = self.juego.acciones_legales(EstadoGuarida(2, 1, 3))
        # Lanzar red está disponible.
        self.assertIn(AccionGuarida(LANZAR_RED), acciones)
        # Atrapar no.
        self.assertNotIn(AccionGuarida(ATRAPAR), acciones)
        # Lanzar red va antes de Esperar (orden de la tabla = desempate).
        self.assertEqual(acciones[-2:], [AccionGuarida(LANZAR_RED), AccionGuarida(ESPERAR)])

    # Auxiliar (no es prueba): suma la probabilidad de las ramas donde el pícaro queda capturado.
    def probabilidad_captura(self, estado, accion):
        # Suma las probabilidades de las ramas con capturado=True.
        return sum(r.probabilidad for r in self.juego.ramas(estado, AccionGuarida(accion))
                   if r.estado.capturado)

    # Probabilidades de Atrapar.
    def test_probabilidades_de_atrapar(self):
        # [C4] MODIFICABLE: al cambiar la dificultad de Atrapar (3+ / 5+), cambian 2/3 y 1/3.
        # Pícaro visible: d6 de 3 o más = 2/3.
        self.assertEqual(self.probabilidad_captura(EstadoGuarida(2, 4, 4), ATRAPAR), Fraction(2, 3))
        # Pícaro escondido: d6 de 5 o más = 1/3.
        self.assertEqual(self.probabilidad_captura(EstadoGuarida(2, 4, 4, escondido=True), ATRAPAR),
                         Fraction(1, 3))

    # Probabilidades de Lanzar red.
    def test_probabilidades_de_lanzar_red(self):
        # [C5] MODIFICABLE: al cambiar la dificultad de la red (4+ / 6), cambian 1/2 y 1/6.
        # Pícaro visible: d6 de 4 o más = 1/2.
        self.assertEqual(self.probabilidad_captura(EstadoGuarida(2, 1, 3), LANZAR_RED), Fraction(1, 2))
        # Pícaro escondido: solo con 6 = 1/6.
        self.assertEqual(self.probabilidad_captura(EstadoGuarida(2, 1, 3, escondido=True), LANZAR_RED),
                         Fraction(1, 6))

    # Patrullar mueve al guardián.
    def test_patrullar_mueve_al_guardian(self):
        # Patrullar a la sala 4 desde la 3.
        ramas = self.juego.ramas(EstadoGuarida(2, 5, 3), AccionGuarida(PATRULLAR, 4))
        # Una sola rama con probabilidad 1 y el guardián en la sala 4.
        self.assertEqual([(r.probabilidad, r.estado.sala_guardian) for r in ramas], [(1, 4)])
        # Es turno del PNJ.
        self.assertEqual(self.juego.jugador_actual(EstadoGuarida(2, 5, 3)), PNJ)


# Pruebas del fin de la partida.
class PruebasFinDePartida(unittest.TestCase):
    # Se ejecuta antes de cada prueba.
    def setUp(self):
        # Juego de la guarida.
        self.juego = Guarida()

    # Si lo capturan, gana el guardián.
    def test_captura_gana_el_guardian(self):
        # Estado con el pícaro capturado.
        estado = EstadoGuarida(3, 4, 4, capturado=True)
        # Es terminal.
        self.assertTrue(self.juego.es_terminal(estado))
        # Gana el PNJ.
        self.assertEqual(self.juego.utilidad(estado), GANA_PNJ)

    # Con ruido 3 despierta el dragón y gana el guardián.
    def test_ruido_tres_despierta_al_dragon(self):
        # [C6] MODIFICABLE: al cambiar el ruido del dragón, se cambia el ruido=3 de esta línea.
        estado = EstadoGuarida(4, 5, 1, ruido=3, tesoros_recogidos=frozenset({2, 4, 5}))
        # Es terminal aunque tenga tesoro.
        self.assertTrue(self.juego.es_terminal(estado))
        # Gana el PNJ.
        self.assertEqual(self.juego.utilidad(estado), GANA_PNJ)

    # Tras 6 turnos decide el tesoro.
    def test_tras_seis_turnos_decide_el_tesoro(self):
        # [C7] MODIFICABLE: al cambiar el tesoro necesario (3), cambian los conjuntos de salas.
        # Salas 2 y 4 = 2 + 1 = 3 puntos: gana la persona.
        self.assertEqual(self.juego.utilidad(EstadoGuarida(7, 4, 1, tesoros_recogidos=frozenset({2, 4}))),
                         GANA_PERSONA)
        # Solo sala 2 = 2 puntos: gana el PNJ.
        self.assertEqual(self.juego.utilidad(EstadoGuarida(7, 4, 1, tesoros_recogidos=frozenset({2}))),
                         GANA_PNJ)

    # Tener el tesoro antes del turno 6 no termina la partida.
    def test_tener_tesoro_antes_del_final_no_gana(self):
        # Turno 5 con 3 puntos de tesoro: la partida sigue.
        self.assertFalse(self.juego.es_terminal(EstadoGuarida(5, 4, 1, tesoros_recogidos=frozenset({2, 4}))))


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
