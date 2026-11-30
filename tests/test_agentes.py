import unittest
from fractions import Fraction
from unittest import mock

from src.ia.agentes import PESO_FINAL, AgenteAzar, AgenteMinimax, AgenteVoraz
from src.ia.expectiminimax import Expectiminimax
from src.juego.contrato import PERSONA, PNJ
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
)
from src.juego.opcion3_guarida import (
    ATRAPAR,
    CAMINAR,
    CORRER,
    ESCONDERSE,
    ESPERAR,
    PATRULLAR,
    AccionGuarida,
    EstadoGuarida,
    Guarida,
)
from tests.test_expectiminimax import ARBOL_MAX, ARBOL_MIN, JuegoArbol

F = Fraction


def jugar_partida(juego, persona, pnj, semilla):
    dado = Dado(semilla)
    estado = juego.estado_inicial()
    while not juego.es_terminal(estado):
        agente = persona if juego.jugador_actual(estado) == PERSONA else pnj
        accion = agente.elegir_accion(juego, estado)
        assert accion in juego.acciones_legales(estado)
        estado = juego.aplicar(estado, accion, dado).estado
    return juego.utilidad(estado)


class PruebasAgenteMinimax(unittest.TestCase):
    def test_como_pnj_maximiza(self):
        agente = AgenteMinimax()
        self.assertEqual(agente.elegir_accion(JuegoArbol(ARBOL_MAX), "raiz"), "b")
        self.assertEqual(agente.ultima_decision.valor, F(1, 4))

    def test_como_persona_minimiza(self):
        self.assertEqual(AgenteMinimax().elegir_accion(JuegoArbol(ARBOL_MIN), "raiz"), "b")

    def test_coincide_con_el_motor_en_ambas_opciones(self):
        casos = [
            (Cripta(), EstadoCripta(6, 10, 7)),
            (Cripta(), EstadoCripta(5, 3, 1, pocion_usada=True, drenar_usado=True)),
            (Guarida(), EstadoGuarida(5, 2, 4, tesoros_recogidos=frozenset({2}))),
            (Guarida(), EstadoGuarida(6, 4, 4, tesoros_recogidos=frozenset({2, 4}))),
        ]
        for juego, estado in casos:
            esperado = Expectiminimax(juego).decidir(estado).accion
            for usar_cache in (True, False):
                self.assertEqual(AgenteMinimax(usar_cache).elegir_accion(juego, estado), esperado)

    def test_un_motor_por_juego(self):
        agente = AgenteMinimax()
        cripta, guarida = Cripta(), Guarida()
        self.assertIsNot(agente.motor(cripta), agente.motor(guarida))
        self.assertIs(agente.motor(cripta), agente.motor(cripta))


class PruebasAgenteVorazCripta(unittest.TestCase):
    def setUp(self):
        self.juego = Cripta()
        self.voraz = AgenteVoraz()

    def test_puntuaciones_del_paladin_al_inicio(self):
        # Espada 2.5 de daño; Golpe 1/2·6 = 3; Escudo vale 3; Poción con PV completos no cura.
        self.assertEqual(self.voraz.puntuaciones(self.juego, EstadoCripta(1, 12, 11)), [
            (ESPADA, F(5, 2)), (GOLPE_SAGRADO, F(3)), (ESCUDO, F(3)), (POCION, F(0)),
        ])
        self.assertEqual(self.voraz.elegir_accion(self.juego, EstadoCripta(1, 12, 11)), GOLPE_SAGRADO)

    def test_nigromante_prefiere_drenar(self):
        # Drenar: 2.5 de daño + 2.5 de curación = 5 (con 7 PV ninguna curación pasa de 11).
        estado = EstadoCripta(2, 12, 7)
        self.assertEqual(self.voraz.puntuaciones(self.juego, estado), [
            (RAYO, F(5, 2)), (MALDICION, F(3)), (ESCUDO, F(3)), (DRENAR_VIDA, F(5)),
        ])
        self.assertEqual(self.voraz.elegir_accion(self.juego, estado), DRENAR_VIDA)

    def test_pocion_cuando_esta_herido(self):
        self.assertEqual(self.voraz.elegir_accion(self.juego, EstadoCripta(1, 4, 11)), POCION)

    def test_en_el_ultimo_turno_usa_el_resultado_final(self):
        # Ejemplo 3.1: las ramas son finales, así que puntúa con ±PESO_FINAL.
        puntuaciones = dict(self.voraz.puntuaciones(self.juego, EstadoCripta(6, 10, 7)))
        self.assertEqual(puntuaciones[DRENAR_VIDA], F(1, 2) * PESO_FINAL)
        self.assertEqual(self.voraz.elegir_accion(self.juego, EstadoCripta(6, 10, 7)), DRENAR_VIDA)

    def test_no_usa_la_busqueda_completa(self):
        with mock.patch.object(Expectiminimax, "valor", side_effect=AssertionError):
            with mock.patch.object(Expectiminimax, "decidir", side_effect=AssertionError):
                self.voraz.elegir_accion(self.juego, EstadoCripta(1, 12, 11))


class PruebasAgenteVorazGuarida(unittest.TestCase):
    def setUp(self):
        self.juego = Guarida()
        self.voraz = AgenteVoraz()

    def test_picaro_al_inicio(self):
        # Caminar a 2: +2 de tesoro − 1/3 de ruido; a 3: 1 − 1/3; Correr a 4: 1 − 1; Esconderse: 0.
        inicio = self.juego.estado_inicial()
        self.assertEqual(self.voraz.puntuaciones(self.juego, inicio), [
            (AccionGuarida(CAMINAR, 2), F(5, 3)), (AccionGuarida(CAMINAR, 3), F(2, 3)),
            (AccionGuarida(CORRER, 4), F(0)), (AccionGuarida(ESCONDERSE), F(0)),
        ])
        self.assertEqual(self.voraz.elegir_accion(self.juego, inicio), AccionGuarida(CAMINAR, 2))

    def test_guardian_se_acerca(self):
        # Guardián en 3, pícaro en 2 (distancia 2): patrullar a 1 o a 4 lo deja a distancia 1.
        estado = EstadoGuarida(2, 2, 3, tesoros_recogidos=frozenset({2}))
        self.assertEqual(self.voraz.puntuaciones(self.juego, estado), [
            (AccionGuarida(PATRULLAR, 1), F(1)), (AccionGuarida(PATRULLAR, 4), F(1)),
            (AccionGuarida(ESPERAR), F(0)),
        ])
        self.assertEqual(self.voraz.elegir_accion(self.juego, estado), AccionGuarida(PATRULLAR, 1))

    def test_guardian_atrapa_si_puede(self):
        estado = EstadoGuarida(2, 4, 4, tesoros_recogidos=frozenset({4}))
        puntuaciones = dict(self.voraz.puntuaciones(self.juego, estado))
        self.assertEqual(puntuaciones[AccionGuarida(ATRAPAR)], F(2, 3) * PESO_FINAL)
        self.assertEqual(self.voraz.elegir_accion(self.juego, estado), AccionGuarida(ATRAPAR))


class PruebasAgenteAzar(unittest.TestCase):
    def test_misma_semilla_mismas_acciones(self):
        juego = Cripta()
        estado = juego.estado_inicial()
        a, b = AgenteAzar(8), AgenteAzar(8)
        self.assertEqual([a.elegir_accion(juego, estado) for _ in range(40)],
                         [b.elegir_accion(juego, estado) for _ in range(40)])

    def test_sin_semilla_genera_una(self):
        self.assertIsInstance(AgenteAzar().semilla, int)

    def test_recorre_todas_las_acciones_legales(self):
        juego = Guarida()
        estado = juego.estado_inicial()
        agente = AgenteAzar(1)
        elegidas = {agente.elegir_accion(juego, estado) for _ in range(200)}
        self.assertEqual(elegidas, set(juego.acciones_legales(estado)))


class PruebasPartidasCompletas(unittest.TestCase):
    """Todos los agentes juegan partidas completas en ambos roles y solo con acciones legales."""

    def test_todas_las_combinaciones(self):
        minimax = AgenteMinimax()
        for juego in (Cripta(), Guarida()):
            for persona in (AgenteAzar(1), AgenteVoraz(), minimax):
                for pnj in (AgenteAzar(2), AgenteVoraz(), minimax):
                    for semilla in range(5):
                        self.assertIn(jugar_partida(juego, persona, pnj, semilla), {-1, 0, 1})


class PruebasEfectoInmediato(unittest.TestCase):
    def test_juego_sin_efecto_inmediato_avisa(self):
        with self.assertRaises(NotImplementedError):
            JuegoArbol(ARBOL_MAX).efecto_inmediato("raiz", "h1")

    def test_cripta_es_simetrico_para_ambos_roles(self):
        juego = Cripta()
        self.assertEqual(juego.efecto_inmediato(EstadoCripta(1, 12, 11), EstadoCripta(2, 12, 8)), 3)
        self.assertEqual(juego.efecto_inmediato(EstadoCripta(2, 12, 8), EstadoCripta(3, 9, 8)), 3)


if __name__ == "__main__":
    unittest.main()
