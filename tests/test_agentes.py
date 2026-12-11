# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB fractions.Fraction: valores exactos con los que se comparan las puntuaciones.
from fractions import Fraction
# LIB unittest.mock: permite reemplazar funciones temporalmente (aquí, para comprobar que NO se llaman).
from unittest import mock

# Agentes y peso de las jugadas finales.
from src.ia.agentes import PESO_FINAL, AgenteAzar, AgenteMinimax, AgenteVoraz
# Motor Expectiminimax (para comparar decisiones).
from src.ia.expectiminimax import Expectiminimax
# Nombres de los jugadores.
from src.juego.contrato import PERSONA, PNJ
# Dado con semilla.
from src.juego.dados import Dado
# Elementos de la Opción 1.
from src.juego.opcion1_cripta import (
    # Nombre de Drenar vida.
    DRENAR_VIDA,
    # Nombre de Escudo.
    ESCUDO,
    # Nombre de Espada.
    ESPADA,
    # Nombre de Golpe sagrado.
    GOLPE_SAGRADO,
    # Nombre de Maldición.
    MALDICION,
    # Nombre de Poción.
    POCION,
    # Nombre de Rayo.
    RAYO,
    # Clase del juego.
    Cripta,
    # Clase del estado.
    EstadoCripta,
)
# Elementos de la Opción 3.
from src.juego.opcion3_guarida import (
    # Nombre de Atrapar.
    ATRAPAR,
    # Nombre de Caminar.
    CAMINAR,
    # Nombre de Correr.
    CORRER,
    # Nombre de Esconderse.
    ESCONDERSE,
    # Nombre de Esperar.
    ESPERAR,
    # Nombre de Patrullar.
    PATRULLAR,
    # Clase de acción.
    AccionGuarida,
    # Clase del estado.
    EstadoGuarida,
    # Clase del juego.
    Guarida,
)
# Juego de árbol pequeño (definido en test_expectiminimax) y sus árboles de ejemplo.
from tests.test_expectiminimax import ARBOL_MAX, ARBOL_MIN, JuegoArbol

# Atajo para escribir fracciones: F(1, 4) en vez de Fraction(1, 4).
F = Fraction


# Juega una partida completa y devuelve la utilidad final.
def jugar_partida(juego, persona, pnj, semilla):
    # Dado con la semilla.
    dado = Dado(semilla)
    # Estado inicial.
    estado = juego.estado_inicial()
    # Mientras no termine la partida...
    while not juego.es_terminal(estado):
        # Escoge el agente según quién juega.
        agente = persona if juego.jugador_actual(estado) == PERSONA else pnj
        # El agente elige una acción.
        accion = agente.elegir_accion(juego, estado)
        # LIB assert: si la acción no es legal, la prueba se rompe.
        assert accion in juego.acciones_legales(estado)
        # Aplica la acción y avanza al nuevo estado.
        estado = juego.aplicar(estado, accion, dado).estado
    # Devuelve +1, 0 o -1.
    return juego.utilidad(estado)


# Pruebas del agente Minimax.
class PruebasAgenteMinimax(unittest.TestCase):
    # Como PNJ maximiza.
    def test_como_pnj_maximiza(self):
        # Agente nuevo.
        agente = AgenteMinimax()
        # En el árbol MAX debe elegir la acción "b".
        self.assertEqual(agente.elegir_accion(JuegoArbol(ARBOL_MAX), "raiz"), "b")
        # Su valor es 1/4.
        self.assertEqual(agente.ultima_decision.valor, F(1, 4))

    # Como persona minimiza.
    def test_como_persona_minimiza(self):
        # En el árbol MIN debe elegir la acción "b".
        self.assertEqual(AgenteMinimax().elegir_accion(JuegoArbol(ARBOL_MIN), "raiz"), "b")

    # Coincide con el motor en ambas opciones, con y sin caché.
    def test_coincide_con_el_motor_en_ambas_opciones(self):
        # Casos de prueba (juego, estado).
        casos = [
            (Cripta(), EstadoCripta(6, 10, 7)),
            (Cripta(), EstadoCripta(5, 3, 1, pocion_usada=True, drenar_usado=True)),
            (Guarida(), EstadoGuarida(5, 2, 4, tesoros_recogidos=frozenset({2}))),
            (Guarida(), EstadoGuarida(6, 4, 4, tesoros_recogidos=frozenset({2, 4}))),
        ]
        # Recorre cada caso.
        for juego, estado in casos:
            # Acción que escoge el motor directamente.
            esperado = Expectiminimax(juego).decidir(estado).accion
            # Prueba con y sin caché.
            for usar_cache in (True, False):
                # El agente debe escoger lo mismo.
                self.assertEqual(AgenteMinimax(usar_cache).elegir_accion(juego, estado), esperado)

    # Un motor distinto por cada juego.
    def test_un_motor_por_juego(self):
        # Agente nuevo.
        agente = AgenteMinimax()
        # Dos juegos distintos.
        cripta, guarida = Cripta(), Guarida()
        # LIB assertIsNot: falla si son el MISMO objeto. Cada juego tiene su propio motor.
        self.assertIsNot(agente.motor(cripta), agente.motor(guarida))
        # LIB assertIs: falla si NO son el mismo objeto. El mismo juego reutiliza su motor.
        self.assertIs(agente.motor(cripta), agente.motor(cripta))


# Pruebas del agente Voraz en la cripta.
class PruebasAgenteVorazCripta(unittest.TestCase):
    # LIB setUp: se ejecuta antes de CADA prueba.
    def setUp(self):
        # Juego de la cripta.
        self.juego = Cripta()
        # Agente voraz.
        self.voraz = AgenteVoraz()

    # Puntuaciones del paladín al inicio.
    def test_puntuaciones_del_paladin_al_inicio(self):
        # Espada 2.5 de daño; Golpe 1/2·6 = 3; Escudo vale 3; Poción con PV completos no cura.
        self.assertEqual(self.voraz.puntuaciones(self.juego, EstadoCripta(1, 12, 11)), [
            (ESPADA, F(5, 2)), (GOLPE_SAGRADO, F(3)), (ESCUDO, F(3)), (POCION, F(0)),
        ])
        # Con Golpe sagrado y Escudo empatados en 3, elige la primera de la tabla: Golpe sagrado.
        self.assertEqual(self.voraz.elegir_accion(self.juego, EstadoCripta(1, 12, 11)), GOLPE_SAGRADO)

    # El nigromante prefiere Drenar vida.
    def test_nigromante_prefiere_drenar(self):
        # Drenar: 2.5 de daño + 2.5 de curación = 5 (con 7 PV ninguna curación pasa de 11).
        estado = EstadoCripta(2, 12, 7)
        # Puntuaciones esperadas.
        self.assertEqual(self.voraz.puntuaciones(self.juego, estado), [
            (RAYO, F(5, 2)), (MALDICION, F(3)), (ESCUDO, F(3)), (DRENAR_VIDA, F(5)),
        ])
        # Elige Drenar vida.
        self.assertEqual(self.voraz.elegir_accion(self.juego, estado), DRENAR_VIDA)

    # Con poca vida, el paladín usa la poción.
    def test_pocion_cuando_esta_herido(self):
        # Paladín con 4 PV: la poción es lo mejor.
        self.assertEqual(self.voraz.elegir_accion(self.juego, EstadoCripta(1, 4, 11)), POCION)

    # En el último turno usa ±PESO_FINAL.
    def test_en_el_ultimo_turno_usa_el_resultado_final(self):
        # Ejemplo 3.1: las ramas son finales, así que puntúa con ±PESO_FINAL.
        puntuaciones = dict(self.voraz.puntuaciones(self.juego, EstadoCripta(6, 10, 7)))
        # Drenar vida gana en la mitad de las ramas (1/2) con valor PESO_FINAL.
        self.assertEqual(puntuaciones[DRENAR_VIDA], F(1, 2) * PESO_FINAL)
        # Y es la acción elegida.
        self.assertEqual(self.voraz.elegir_accion(self.juego, EstadoCripta(6, 10, 7)), DRENAR_VIDA)

    # El voraz no debe usar la búsqueda completa.
    def test_no_usa_la_busqueda_completa(self):
        # LIB mock.patch.object: reemplaza "valor" del motor por algo que falla si se llama.
        with mock.patch.object(Expectiminimax, "valor", side_effect=AssertionError):
            # Lo mismo con "decidir".
            with mock.patch.object(Expectiminimax, "decidir", side_effect=AssertionError):
                # Si el voraz llamara al motor, la prueba fallaría aquí.
                self.voraz.elegir_accion(self.juego, EstadoCripta(1, 12, 11))


# Pruebas del agente Voraz en la guarida.
class PruebasAgenteVorazGuarida(unittest.TestCase):
    # Se ejecuta antes de cada prueba.
    def setUp(self):
        # Juego de la guarida.
        self.juego = Guarida()
        # Agente voraz.
        self.voraz = AgenteVoraz()

    # Puntuaciones del pícaro al inicio.
    def test_picaro_al_inicio(self):
        # Caminar a 2: +2 de tesoro − 1/3 de ruido; a 3: 1 − 1/3; Correr a 4: 1 − 1; Esconderse: 0.
        inicio = self.juego.estado_inicial()
        # Puntuaciones esperadas.
        self.assertEqual(self.voraz.puntuaciones(self.juego, inicio), [
            (AccionGuarida(CAMINAR, 2), F(5, 3)), (AccionGuarida(CAMINAR, 3), F(2, 3)),
            (AccionGuarida(CORRER, 4), F(0)), (AccionGuarida(ESCONDERSE), F(0)),
        ])
        # Elige Caminar a la sala 2.
        self.assertEqual(self.voraz.elegir_accion(self.juego, inicio), AccionGuarida(CAMINAR, 2))

    # El guardián se acerca al pícaro.
    def test_guardian_se_acerca(self):
        # Guardián en 3, pícaro en 2 (distancia 2): patrullar a 1 o a 4 lo deja a distancia 1.
        estado = EstadoGuarida(2, 2, 3, tesoros_recogidos=frozenset({2}))
        # Puntuaciones esperadas.
        self.assertEqual(self.voraz.puntuaciones(self.juego, estado), [
            (AccionGuarida(PATRULLAR, 1), F(1)), (AccionGuarida(PATRULLAR, 4), F(1)),
            (AccionGuarida(ESPERAR), F(0)),
        ])
        # Empate entre 1 y 4: elige la primera de la tabla (sala 1).
        self.assertEqual(self.voraz.elegir_accion(self.juego, estado), AccionGuarida(PATRULLAR, 1))

    # El guardián atrapa si puede.
    def test_guardian_atrapa_si_puede(self):
        # Pícaro y guardián en la sala 4.
        estado = EstadoGuarida(2, 4, 4, tesoros_recogidos=frozenset({4}))
        # Puntuaciones como diccionario acción -> puntos.
        puntuaciones = dict(self.voraz.puntuaciones(self.juego, estado))
        # Atrapar gana con probabilidad 2/3, valiendo PESO_FINAL.
        self.assertEqual(puntuaciones[AccionGuarida(ATRAPAR)], F(2, 3) * PESO_FINAL)
        # Y es la acción elegida.
        self.assertEqual(self.voraz.elegir_accion(self.juego, estado), AccionGuarida(ATRAPAR))


# Pruebas del agente Azar.
class PruebasAgenteAzar(unittest.TestCase):
    # Misma semilla, mismas acciones.
    def test_misma_semilla_mismas_acciones(self):
        # Juego y estado.
        juego = Cripta()
        estado = juego.estado_inicial()
        # Dos agentes con la misma semilla.
        a, b = AgenteAzar(8), AgenteAzar(8)
        # Sus 40 elecciones deben ser idénticas.
        self.assertEqual([a.elegir_accion(juego, estado) for _ in range(40)],
                         [b.elegir_accion(juego, estado) for _ in range(40)])

    # Sin semilla genera una.
    def test_sin_semilla_genera_una(self):
        # La semilla inventada es un entero.
        self.assertIsInstance(AgenteAzar().semilla, int)

    # Con suficientes intentos aparecen todas las acciones legales.
    def test_recorre_todas_las_acciones_legales(self):
        # Juego y estado.
        juego = Guarida()
        estado = juego.estado_inicial()
        # Agente con semilla 1.
        agente = AgenteAzar(1)
        # Conjunto de acciones elegidas en 200 intentos.
        elegidas = {agente.elegir_accion(juego, estado) for _ in range(200)}
        # Deben ser exactamente todas las legales.
        self.assertEqual(elegidas, set(juego.acciones_legales(estado)))


# Pruebas de partidas completas.
class PruebasPartidasCompletas(unittest.TestCase):
    """Todos los agentes juegan partidas completas en ambos roles y solo con acciones legales."""

    # Todas las combinaciones de agentes.
    def test_todas_las_combinaciones(self):
        # Un agente minimax compartido (reutiliza su caché).
        minimax = AgenteMinimax()
        # Recorre los dos juegos.
        for juego in (Cripta(), Guarida()):
            # Tres tipos de persona.
            for persona in (AgenteAzar(1), AgenteVoraz(), minimax):
                # Tres tipos de PNJ.
                for pnj in (AgenteAzar(2), AgenteVoraz(), minimax):
                    # Cinco semillas distintas.
                    for semilla in range(5):
                        # El resultado debe ser -1, 0 o 1.
                        self.assertIn(jugar_partida(juego, persona, pnj, semilla), {-1, 0, 1})


# Pruebas del efecto inmediato.
class PruebasEfectoInmediato(unittest.TestCase):
    # Un juego que no define efecto_inmediato debe avisar.
    def test_juego_sin_efecto_inmediato_avisa(self):
        # LIB assertRaises: pasa solo si se lanza ese error.
        with self.assertRaises(NotImplementedError):
            # El juego de árbol no define efecto_inmediato.
            JuegoArbol(ARBOL_MAX).efecto_inmediato("raiz", "h1")

    # En la cripta el efecto es simétrico para ambos roles.
    def test_cripta_es_simetrico_para_ambos_roles(self):
        # Juego de la cripta.
        juego = Cripta()
        # La persona quita 3 PV al nigromante: efecto +3.
        self.assertEqual(juego.efecto_inmediato(EstadoCripta(1, 12, 11), EstadoCripta(2, 12, 8)), 3)
        # El PNJ quita 3 PV al paladín: efecto +3 también (se invierte el signo para el PNJ).
        self.assertEqual(juego.efecto_inmediato(EstadoCripta(2, 12, 8), EstadoCripta(3, 9, 8)), 3)


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
