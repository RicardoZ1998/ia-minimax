import inspect
import unittest
from fractions import Fraction

from src.ia.expectiminimax import Expectiminimax
from src.juego.contrato import PERSONA, PNJ, Juego, Resultado
from src.juego.opcion1_cripta import (
    DRENAR_VIDA,
    ESCUDO,
    ESPADA,
    GOLPE_SAGRADO,
    MALDICION,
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
    LANZAR_RED,
    PATRULLAR,
    AccionGuarida,
    EstadoGuarida,
    Guarida,
)
from tests.test_propiedades_juegos import estados_alcanzables

F = Fraction


class JuegoArbol(Juego[str, str]):
    """Árbol explícito para probar el motor.

    Cada nodo es ``("MAX" | "MIN", {accion: [(probabilidad, hijo), ...]})`` o
    ``("HOJA", utilidad)``.
    """

    def __init__(self, nodos, raiz="raiz"):
        self.nodos = nodos
        self.raiz = raiz

    def estado_inicial(self):
        return self.raiz

    def jugador_actual(self, estado):
        return PNJ if self.nodos[estado][0] == "MAX" else PERSONA

    def acciones_legales(self, estado):
        return [] if self.es_terminal(estado) else list(self.nodos[estado][1])

    def resultados(self, estado, accion):
        return [Resultado(p, hijo) for p, hijo in self.nodos[estado][1][accion]]

    def es_terminal(self, estado):
        return self.nodos[estado][0] == "HOJA"

    def utilidad(self, estado):
        return self.nodos[estado][1]

    def describir(self, estado):
        return estado


ARBOL_MAX = {
    "raiz": ("MAX", {"a": [(F(1, 2), "h1"), (F(1, 2), "h2")],
                     "b": [(F(1, 4), "h3"), (F(3, 4), "h4")]}),
    "h1": ("HOJA", 1), "h2": ("HOJA", -1), "h3": ("HOJA", 1), "h4": ("HOJA", 0),
}

ARBOL_MIN = {
    "raiz": ("MIN", {"a": [(F(1), "m")],
                     "b": [(F(1, 3), "h3"), (F(2, 3), "h4")]}),
    "m": ("MAX", {"c": [(F(1), "h1")], "d": [(F(1), "h2")]}),
    "h1": ("HOJA", 1), "h2": ("HOJA", -1), "h3": ("HOJA", -1), "h4": ("HOJA", 1),
}

ARBOL_EMPATE_MAX = {
    "raiz": ("MAX", {"a": [(F(1), "h")], "b": [(F(1), "h")]}),
    "h": ("HOJA", 0),
}

ARBOL_EMPATE_MIN = {
    "raiz": ("MIN", {"a": [(F(1), "h1")], "b": [(F(1), "h2")], "c": [(F(1), "h2")]}),
    "h1": ("HOJA", 1), "h2": ("HOJA", -1),
}


class PruebasNodosBasicos(unittest.TestCase):
    def test_max_y_azar(self):
        # a = 1/2·(+1) + 1/2·(−1) = 0;  b = 1/4·(+1) + 3/4·0 = 1/4;  MAX = 1/4
        decision = Expectiminimax(JuegoArbol(ARBOL_MAX)).decidir("raiz")
        self.assertEqual(decision.valores, [("a", F(0)), ("b", F(1, 4))])
        self.assertEqual((decision.accion, decision.valor), ("b", F(1, 4)))
        self.assertFalse(decision.hubo_empate)

    def test_min_con_max_anidado(self):
        # a → MAX(c=+1, d=−1) = +1;  b = 1/3·(−1) + 2/3·(+1) = 1/3;  MIN = 1/3
        decision = Expectiminimax(JuegoArbol(ARBOL_MIN)).decidir("raiz")
        self.assertEqual(decision.valores, [("a", F(1)), ("b", F(1, 3))])
        self.assertEqual((decision.accion, decision.valor), ("b", F(1, 3)))

    def test_valores_son_fracciones_exactas(self):
        decision = Expectiminimax(JuegoArbol(ARBOL_MIN)).decidir("raiz")
        self.assertTrue(all(type(v) is Fraction for _, v in decision.valores))
        self.assertIs(type(decision.valor), Fraction)

    def test_valor_coincide_con_decidir(self):
        for arbol in (ARBOL_MAX, ARBOL_MIN):
            motor = Expectiminimax(JuegoArbol(arbol))
            self.assertEqual(motor.valor("raiz"), motor.decidir("raiz").valor)

    def test_no_decide_en_estado_terminal(self):
        with self.assertRaises(ValueError):
            Expectiminimax(JuegoArbol(ARBOL_MAX)).decidir("h1")


class PruebasDesempate(unittest.TestCase):
    def test_max_escoge_la_primera_accion_empatada(self):
        decision = Expectiminimax(JuegoArbol(ARBOL_EMPATE_MAX)).decidir("raiz")
        self.assertEqual(decision.accion, "a")
        self.assertTrue(decision.hubo_empate)

    def test_min_escoge_la_primera_accion_empatada(self):
        decision = Expectiminimax(JuegoArbol(ARBOL_EMPATE_MIN)).decidir("raiz")
        self.assertEqual((decision.accion, decision.valor), ("b", F(-1)))
        self.assertTrue(decision.hubo_empate)


class PruebasConteoDeNodos(unittest.TestCase):
    def test_conteo_arbol_max(self):
        # 1 MAX + 2 AZAR + 4 hojas = 7
        nodos = Expectiminimax(JuegoArbol(ARBOL_MAX)).decidir("raiz").nodos
        self.assertEqual((nodos.max, nodos.min, nodos.azar, nodos.terminal), (1, 0, 2, 4))
        self.assertEqual(nodos.total, 7)

    def test_conteo_arbol_min(self):
        # MIN raíz; AZAR a → MAX m → AZAR c, d → 2 hojas; AZAR b → 2 hojas
        nodos = Expectiminimax(JuegoArbol(ARBOL_MIN)).decidir("raiz").nodos
        self.assertEqual((nodos.max, nodos.min, nodos.azar, nodos.terminal), (1, 1, 4, 4))
        self.assertEqual(nodos.total, 10)

    def test_el_contador_se_reinicia_en_cada_decision(self):
        motor = Expectiminimax(JuegoArbol(ARBOL_MAX))
        motor.decidir("raiz")
        self.assertEqual(motor.decidir("raiz").nodos.total, 7)

    def test_se_mide_el_tiempo(self):
        self.assertGreaterEqual(Expectiminimax(JuegoArbol(ARBOL_MAX)).decidir("raiz").segundos, 0)


class PruebasSinCorteNiEvaluacion(unittest.TestCase):
    def test_el_motor_no_tiene_parametros_de_profundidad_ni_evaluacion(self):
        self.assertEqual(list(inspect.signature(Expectiminimax).parameters), ["juego", "usar_cache"])

    def test_recorre_todas_las_hojas_del_ultimo_turno(self):
        # Turno 6 de la cripta: 1 MAX, 4 AZAR y 4 + 2 + 1 + 4 = 11 hojas.
        nodos = Expectiminimax(Cripta()).decidir(EstadoCripta(6, 10, 7)).nodos
        self.assertEqual((nodos.max, nodos.azar, nodos.terminal), (1, 4, 11))


class PruebasEjemploDelEnunciado(unittest.TestCase):
    """Sección 3.1: turno 6, paladín 10 PV, nigromante 7 PV, sin escudos, con Drenar vida."""

    def test_valores_y_decision(self):
        decision = Expectiminimax(Cripta()).decidir(EstadoCripta(6, 10, 7))
        self.assertEqual(decision.valores, [
            (RAYO, F(-1, 4)), (MALDICION, F(0)), (ESCUDO, F(-1)), (DRENAR_VIDA, F(1, 2)),
        ])
        self.assertEqual((decision.accion, decision.valor), (DRENAR_VIDA, F(1, 2)))


class PruebasDosUltimosTurnosCripta(unittest.TestCase):
    """Turno 5: paladín 3 PV, nigromante 1 PV, sin escudos, poción y drenar ya usados.

    Turno 6 tras Golpe fallido (3 contra 1):
      Rayo:      d4=1 → 2/1 (−1), d4=2 → 1/1 (0), d4=3,4 → 0 (+1)  = 1/4
      Maldición: 1/2·(+1) + 1/2·(−1)                                = 0
      Escudo:    3 contra 1                                          = −1
      MAX = 1/4
    Turno 6 tras Escudo del paladín:
      Rayo:      el escudo deja 0 o 1 de daño, el paladín sigue arriba = −1
      Maldición: 1/2·(6−3 = 3 de daño, paladín 0 → +1) + 1/2·(−1)    = 0
      Escudo:                                                         = −1
      MAX = 0
    Turno 5 (MIN):
      Espada:        siempre mata al nigromante                       = −1
      Golpe sagrado: 1/2·(−1) + 1/2·(1/4)                             = −3/8
      Escudo:                                                         = 0
      MIN = −1 → Espada
    """

    def setUp(self):
        self.motor = Expectiminimax(Cripta())

    def test_turno_6_tras_golpe_fallido(self):
        decision = self.motor.decidir(EstadoCripta(6, 3, 1, pocion_usada=True, drenar_usado=True))
        self.assertEqual(decision.valores, [(RAYO, F(1, 4)), (MALDICION, F(0)), (ESCUDO, F(-1))])
        self.assertEqual(decision.accion, RAYO)

    def test_turno_6_tras_escudo(self):
        decision = self.motor.decidir(
            EstadoCripta(6, 3, 1, escudo_paladin=True, pocion_usada=True, drenar_usado=True))
        self.assertEqual(decision.valores, [(RAYO, F(-1)), (MALDICION, F(0)), (ESCUDO, F(-1))])
        self.assertEqual(decision.accion, MALDICION)

    def test_turno_5(self):
        decision = self.motor.decidir(EstadoCripta(5, 3, 1, pocion_usada=True, drenar_usado=True))
        self.assertEqual(decision.valores,
                         [(ESPADA, F(-1)), (GOLPE_SAGRADO, F(-3, 8)), (ESCUDO, F(0))])
        self.assertEqual((decision.accion, decision.valor), (ESPADA, F(-1)))


class PruebasDosUltimosTurnosGuarida(unittest.TestCase):
    """Turno 5: pícaro en la sala 2 con 2 puntos (tesoro de la sala 2), ruido 0, guardián en la sala 4.

    Turno 6 si el pícaro entra a la sala 4 (3 puntos, visible, misma sala):
      Patrullar 2, 3, 5: −1;  Atrapar: 2/3·(+1) + 1/3·(−1) = 1/3;  Esperar: −1;  MAX = 1/3
    Turno 6 si corre a la sala 3 o a la 5 (3 puntos, sala vecina al guardián):
      Patrullar: −1;  Lanzar red: 1/2·(+1) + 1/2·(−1) = 0;  Esperar: −1;  MAX = 0
    Turno 5 (MIN):
      Caminar a 1: se queda con 2 puntos              = +1
      Caminar a 4: el ruido no llega a 3; 1/3 y 2/3 valen 1/3 = 1/3
      Correr a 3:                                      = 0
      Correr a 5:                                      = 0
      Esconderse: se queda con 2 puntos                = +1
      MIN = 0 → Correr a la sala 3 (empata con la 5 y va primero)
    """

    def setUp(self):
        self.motor = Expectiminimax(Guarida())
        self.recogidos = frozenset({2})

    def test_turno_6_en_la_misma_sala(self):
        estado = EstadoGuarida(6, 4, 4, tesoros_recogidos=frozenset({2, 4}))
        decision = self.motor.decidir(estado)
        self.assertEqual(decision.valores, [
            (AccionGuarida(PATRULLAR, 2), F(-1)), (AccionGuarida(PATRULLAR, 3), F(-1)),
            (AccionGuarida(PATRULLAR, 5), F(-1)), (AccionGuarida(ATRAPAR), F(1, 3)),
            (AccionGuarida(ESPERAR), F(-1)),
        ])
        self.assertEqual(decision.accion, AccionGuarida(ATRAPAR))

    def test_turno_6_en_sala_vecina(self):
        estado = EstadoGuarida(6, 3, 4, ruido=1, tesoros_recogidos=frozenset({2, 3}))
        decision = self.motor.decidir(estado)
        self.assertEqual(decision.accion, AccionGuarida(LANZAR_RED))
        self.assertEqual(decision.valor, F(0))

    def test_turno_5(self):
        decision = self.motor.decidir(EstadoGuarida(5, 2, 4, tesoros_recogidos=self.recogidos))
        self.assertEqual(decision.valores, [
            (AccionGuarida(CAMINAR, 1), F(1)), (AccionGuarida(CAMINAR, 4), F(1, 3)),
            (AccionGuarida(CORRER, 3), F(0)), (AccionGuarida(CORRER, 5), F(0)),
            (AccionGuarida(ESCONDERSE), F(1)),
        ])
        self.assertEqual((decision.accion, decision.valor), (AccionGuarida(CORRER, 3), F(0)))
        self.assertTrue(decision.hubo_empate)

    def test_red_contra_picaro_escondido(self):
        # Guardián en 5, pícaro escondido en 4 con 3 puntos: red = 1/6·(+1) + 5/6·(−1) = −2/3
        estado = EstadoGuarida(6, 4, 5, tesoros_recogidos=frozenset({2, 4}), escondido=True)
        decision = self.motor.decidir(estado)
        self.assertEqual((decision.accion, decision.valor), (AccionGuarida(LANZAR_RED), F(-2, 3)))


class PruebasCache(unittest.TestCase):
    """La caché debe dar exactamente los mismos valores que la búsqueda completa."""

    def comparar(self, juego, desde_turno):
        con_cache = Expectiminimax(juego, usar_cache=True)
        sin_cache = Expectiminimax(juego)
        estados = [e for e in estados_alcanzables(juego) if e.turno >= desde_turno]
        self.assertTrue(estados)
        for estado in estados:
            self.assertEqual(con_cache.valor(estado), sin_cache.valor(estado))
            if not juego.es_terminal(estado):
                self.assertEqual(con_cache.decidir(estado).valores, sin_cache.decidir(estado).valores)

    def test_cripta(self):
        self.comparar(Cripta(), desde_turno=4)

    def test_guarida(self):
        self.comparar(Guarida(), desde_turno=1)

    def test_estado_inicial_cripta(self):
        juego = Cripta()
        inicio = juego.estado_inicial()
        con_cache = Expectiminimax(juego, usar_cache=True).decidir(inicio)
        sin_cache = Expectiminimax(juego).decidir(inicio)
        self.assertEqual(con_cache.valores, sin_cache.valores)
        self.assertLess(con_cache.nodos.total, sin_cache.nodos.total)


if __name__ == "__main__":
    unittest.main()
