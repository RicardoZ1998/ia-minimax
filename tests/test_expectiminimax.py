# LIB inspect: permite examinar objetos de Python; aquí se usa inspect.signature para ver los parámetros del motor.
import inspect
# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB fractions.Fraction: valores exactos con los que se comparan los resultados del motor.
from fractions import Fraction

# El motor que se prueba.
from src.ia.expectiminimax import Expectiminimax
# Elementos del contrato (se usan para construir un juego de árbol de prueba).
from src.juego.contrato import PERSONA, PNJ, Juego, Resultado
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
    # Nombre de Lanzar red.
    LANZAR_RED,
    # Nombre de Patrullar.
    PATRULLAR,
    # Clase de acción.
    AccionGuarida,
    # Clase del estado.
    EstadoGuarida,
    # Clase del juego.
    Guarida,
)
# Función que recorre todos los estados alcanzables (definida en test_propiedades_juegos).
from tests.test_propiedades_juegos import estados_alcanzables

# Atajo para escribir fracciones: F(1, 4) en vez de Fraction(1, 4).
F = Fraction


# Juego inventado a partir de un árbol escrito a mano, para probar el motor con valores conocidos.
class JuegoArbol(Juego[str, str]):
    """Árbol explícito para probar el motor.

    Cada nodo es ``("MAX" | "MIN", {accion: [(probabilidad, hijo), ...]})`` o
    ``("HOJA", utilidad)``.
    """

    # Constructor: recibe el diccionario de nodos y el nombre de la raíz.
    def __init__(self, nodos, raiz="raiz"):
        # Guarda el árbol.
        self.nodos = nodos
        # Guarda el nombre de la raíz.
        self.raiz = raiz

    # El estado inicial es la raíz.
    def estado_inicial(self):
        # Devuelve el nombre de la raíz.
        return self.raiz

    # Nodo MAX = juega el PNJ; si no, la persona.
    def jugador_actual(self, estado):
        # Mira el tipo del nodo.
        return PNJ if self.nodos[estado][0] == "MAX" else PERSONA

    # Acciones: las claves del diccionario del nodo (vacías si es hoja).
    def acciones_legales(self, estado):
        # Lista vacía en hojas; si no, las acciones en el orden del diccionario.
        return [] if self.es_terminal(estado) else list(self.nodos[estado][1])

    # Ramas de una acción: pares (probabilidad, hijo) convertidos a Resultado.
    def resultados(self, estado, accion):
        # Una rama por cada par.
        return [Resultado(p, hijo) for p, hijo in self.nodos[estado][1][accion]]

    # Es hoja si el tipo es "HOJA".
    def es_terminal(self, estado):
        # True para hojas.
        return self.nodos[estado][0] == "HOJA"

    # La utilidad de una hoja es el número guardado.
    def utilidad(self, estado):
        # Valor de la hoja.
        return self.nodos[estado][1]

    # Texto del estado: su nombre.
    def describir(self, estado):
        # Devuelve el nombre.
        return estado


# Árbol 1: raíz MAX con dos acciones.
ARBOL_MAX = {
    # Acción "a": mitad hoja h1 (+1) y mitad h2 (-1). Acción "b": 1/4 h3 (+1) y 3/4 h4 (0).
    "raiz": ("MAX", {"a": [(F(1, 2), "h1"), (F(1, 2), "h2")],
                     "b": [(F(1, 4), "h3"), (F(3, 4), "h4")]}),
    # Hojas con sus utilidades.
    "h1": ("HOJA", 1), "h2": ("HOJA", -1), "h3": ("HOJA", 1), "h4": ("HOJA", 0),
}

# Árbol 2: raíz MIN con un nodo MAX anidado.
ARBOL_MIN = {
    # Acción "a" lleva al nodo MAX "m"; acción "b" tiene 1/3 h3 y 2/3 h4.
    "raiz": ("MIN", {"a": [(F(1), "m")],
                     "b": [(F(1, 3), "h3"), (F(2, 3), "h4")]}),
    # Nodo MAX "m" con dos acciones.
    "m": ("MAX", {"c": [(F(1), "h1")], "d": [(F(1), "h2")]}),
    # Hojas.
    "h1": ("HOJA", 1), "h2": ("HOJA", -1), "h3": ("HOJA", -1), "h4": ("HOJA", 1),
}

# Árbol 3: empate en un nodo MAX (ambas acciones valen 0).
ARBOL_EMPATE_MAX = {
    # Las dos acciones llevan a la misma hoja.
    "raiz": ("MAX", {"a": [(F(1), "h")], "b": [(F(1), "h")]}),
    # Hoja de valor 0.
    "h": ("HOJA", 0),
}

# Árbol 4: empate en un nodo MIN ("b" y "c" valen -1).
ARBOL_EMPATE_MIN = {
    # "a" lleva a h1 (+1); "b" y "c" llevan a h2 (-1).
    "raiz": ("MIN", {"a": [(F(1), "h1")], "b": [(F(1), "h2")], "c": [(F(1), "h2")]}),
    # Hojas.
    "h1": ("HOJA", 1), "h2": ("HOJA", -1),
}


# Pruebas de los nodos básicos.
class PruebasNodosBasicos(unittest.TestCase):
    # Nodo MAX con nodos de azar.
    def test_max_y_azar(self):
        # a = 1/2·(+1) + 1/2·(−1) = 0;  b = 1/4·(+1) + 3/4·0 = 1/4;  MAX = 1/4
        decision = Expectiminimax(JuegoArbol(ARBOL_MAX)).decidir("raiz")
        # Valores de cada acción.
        self.assertEqual(decision.valores, [("a", F(0)), ("b", F(1, 4))])
        # Acción y valor elegidos.
        self.assertEqual((decision.accion, decision.valor), ("b", F(1, 4)))
        # LIB assertFalse: falla si es verdadero. No hubo empate.
        self.assertFalse(decision.hubo_empate)

    # Nodo MIN con un MAX anidado.
    def test_min_con_max_anidado(self):
        # a → MAX(c=+1, d=−1) = +1;  b = 1/3·(−1) + 2/3·(+1) = 1/3;  MIN = 1/3
        decision = Expectiminimax(JuegoArbol(ARBOL_MIN)).decidir("raiz")
        # Valores de cada acción.
        self.assertEqual(decision.valores, [("a", F(1)), ("b", F(1, 3))])
        # MIN elige el menor: "b" con 1/3.
        self.assertEqual((decision.accion, decision.valor), ("b", F(1, 3)))

    # Los valores son Fraction exactas.
    def test_valores_son_fracciones_exactas(self):
        # Decisión en el árbol MIN.
        decision = Expectiminimax(JuegoArbol(ARBOL_MIN)).decidir("raiz")
        # LIB assertTrue: falla si es falso. Todos los valores son Fraction.
        self.assertTrue(all(type(v) is Fraction for _, v in decision.valores))
        # LIB assertIs: falla si no es exactamente ese objeto/tipo.
        self.assertIs(type(decision.valor), Fraction)

    # valor() y decidir() dan lo mismo.
    def test_valor_coincide_con_decidir(self):
        # Recorre los dos árboles.
        for arbol in (ARBOL_MAX, ARBOL_MIN):
            # Motor nuevo.
            motor = Expectiminimax(JuegoArbol(arbol))
            # Ambos métodos deben dar el mismo valor.
            self.assertEqual(motor.valor("raiz"), motor.decidir("raiz").valor)

    # No se decide en un estado terminal.
    def test_no_decide_en_estado_terminal(self):
        # LIB assertRaises: pasa solo si se lanza ese error.
        with self.assertRaises(ValueError):
            # "h1" es una hoja.
            Expectiminimax(JuegoArbol(ARBOL_MAX)).decidir("h1")


# Pruebas del desempate.
class PruebasDesempate(unittest.TestCase):
    # MAX escoge la primera acción empatada.
    def test_max_escoge_la_primera_accion_empatada(self):
        # Decisión en el árbol con empate.
        decision = Expectiminimax(JuegoArbol(ARBOL_EMPATE_MAX)).decidir("raiz")
        # Escoge "a" (la primera).
        self.assertEqual(decision.accion, "a")
        # Y avisa del empate.
        self.assertTrue(decision.hubo_empate)

    # MIN escoge la primera acción empatada.
    def test_min_escoge_la_primera_accion_empatada(self):
        # Decisión en el árbol con empate.
        decision = Expectiminimax(JuegoArbol(ARBOL_EMPATE_MIN)).decidir("raiz")
        # "b" y "c" valen -1; escoge "b" (la primera).
        self.assertEqual((decision.accion, decision.valor), ("b", F(-1)))
        # Y avisa del empate.
        self.assertTrue(decision.hubo_empate)


# Pruebas del conteo de nodos.
class PruebasConteoDeNodos(unittest.TestCase):
    # Conteo en el árbol MAX.
    def test_conteo_arbol_max(self):
        # 1 MAX + 2 AZAR + 4 hojas = 7
        nodos = Expectiminimax(JuegoArbol(ARBOL_MAX)).decidir("raiz").nodos
        # Cantidad de cada tipo de nodo.
        self.assertEqual((nodos.max, nodos.min, nodos.azar, nodos.terminal), (1, 0, 2, 4))
        # Total.
        self.assertEqual(nodos.total, 7)

    # Conteo en el árbol MIN.
    def test_conteo_arbol_min(self):
        # MIN raíz; AZAR a → MAX m → AZAR c, d → 2 hojas; AZAR b → 2 hojas
        nodos = Expectiminimax(JuegoArbol(ARBOL_MIN)).decidir("raiz").nodos
        # Cantidad de cada tipo de nodo.
        self.assertEqual((nodos.max, nodos.min, nodos.azar, nodos.terminal), (1, 1, 4, 4))
        # Total.
        self.assertEqual(nodos.total, 10)

    # El contador se reinicia en cada decisión.
    def test_el_contador_se_reinicia_en_cada_decision(self):
        # Motor nuevo.
        motor = Expectiminimax(JuegoArbol(ARBOL_MAX))
        # Primera decisión.
        motor.decidir("raiz")
        # La segunda también cuenta 7 (no acumula).
        self.assertEqual(motor.decidir("raiz").nodos.total, 7)

    # Se mide el tiempo.
    def test_se_mide_el_tiempo(self):
        # LIB assertGreaterEqual: el tiempo es 0 o más.
        self.assertGreaterEqual(Expectiminimax(JuegoArbol(ARBOL_MAX)).decidir("raiz").segundos, 0)


# Pruebas de que no hay corte por profundidad ni evaluación.
class PruebasSinCorteNiEvaluacion(unittest.TestCase):
    # El motor no tiene parámetros de profundidad ni de evaluación.
    def test_el_motor_no_tiene_parametros_de_profundidad_ni_evaluacion(self):
        # LIB inspect.signature: lista los parámetros del constructor; solo deben ser "juego" y "usar_cache".
        self.assertEqual(list(inspect.signature(Expectiminimax).parameters), ["juego", "usar_cache"])

    # Recorre todas las hojas del último turno.
    def test_recorre_todas_las_hojas_del_ultimo_turno(self):
        # Turno 6 de la cripta: 1 MAX, 4 AZAR y 4 + 2 + 1 + 4 = 11 hojas.
        nodos = Expectiminimax(Cripta()).decidir(EstadoCripta(6, 10, 7)).nodos
        # Cantidad de nodos MAX, AZAR y terminales.
        self.assertEqual((nodos.max, nodos.azar, nodos.terminal), (1, 4, 11))


# Pruebas con el ejemplo del enunciado.
class PruebasEjemploDelEnunciado(unittest.TestCase):
    """Sección 3.1: turno 6, paladín 10 PV, nigromante 7 PV, sin escudos, con Drenar vida."""

    # Valores y decisión del ejemplo.
    def test_valores_y_decision(self):
        # Decisión del PNJ en el estado del ejemplo.
        decision = Expectiminimax(Cripta()).decidir(EstadoCripta(6, 10, 7))
        # Valor de cada acción según el enunciado.
        self.assertEqual(decision.valores, [
            (RAYO, F(-1, 4)), (MALDICION, F(0)), (ESCUDO, F(-1)), (DRENAR_VIDA, F(1, 2)),
        ])
        # Elige Drenar vida con valor 1/2.
        self.assertEqual((decision.accion, decision.valor), (DRENAR_VIDA, F(1, 2)))


# Pruebas de los dos últimos turnos de la cripta.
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

    # LIB setUp: se ejecuta antes de CADA prueba.
    def setUp(self):
        # Motor para la cripta.
        self.motor = Expectiminimax(Cripta())

    # Turno 6 tras un Golpe fallido.
    def test_turno_6_tras_golpe_fallido(self):
        # Decisión en ese estado.
        decision = self.motor.decidir(EstadoCripta(6, 3, 1, pocion_usada=True, drenar_usado=True))
        # Valores de cada acción.
        self.assertEqual(decision.valores, [(RAYO, F(1, 4)), (MALDICION, F(0)), (ESCUDO, F(-1))])
        # Elige Rayo.
        self.assertEqual(decision.accion, RAYO)

    # Turno 6 tras un Escudo del paladín.
    def test_turno_6_tras_escudo(self):
        # Decisión en ese estado.
        decision = self.motor.decidir(
            EstadoCripta(6, 3, 1, escudo_paladin=True, pocion_usada=True, drenar_usado=True))
        # Valores de cada acción.
        self.assertEqual(decision.valores, [(RAYO, F(-1)), (MALDICION, F(0)), (ESCUDO, F(-1))])
        # Elige Maldición.
        self.assertEqual(decision.accion, MALDICION)

    # Turno 5 (MIN).
    def test_turno_5(self):
        # Decisión de la persona en el turno 5.
        decision = self.motor.decidir(EstadoCripta(5, 3, 1, pocion_usada=True, drenar_usado=True))
        # Valores de cada acción.
        self.assertEqual(decision.valores,
                         [(ESPADA, F(-1)), (GOLPE_SAGRADO, F(-3, 8)), (ESCUDO, F(0))])
        # Elige Espada con valor -1.
        self.assertEqual((decision.accion, decision.valor), (ESPADA, F(-1)))


# Pruebas de los dos últimos turnos de la guarida.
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

    # Se ejecuta antes de cada prueba.
    def setUp(self):
        # Motor para la guarida.
        self.motor = Expectiminimax(Guarida())
        # Salas con tesoro ya recogido en el turno 5.
        self.recogidos = frozenset({2})

    # Turno 6 con pícaro y guardián en la misma sala.
    def test_turno_6_en_la_misma_sala(self):
        # Estado: ambos en la sala 4 con 3 puntos.
        estado = EstadoGuarida(6, 4, 4, tesoros_recogidos=frozenset({2, 4}))
        # Decisión del guardián.
        decision = self.motor.decidir(estado)
        # Valores de cada acción.
        self.assertEqual(decision.valores, [
            (AccionGuarida(PATRULLAR, 2), F(-1)), (AccionGuarida(PATRULLAR, 3), F(-1)),
            (AccionGuarida(PATRULLAR, 5), F(-1)), (AccionGuarida(ATRAPAR), F(1, 3)),
            (AccionGuarida(ESPERAR), F(-1)),
        ])
        # Elige Atrapar.
        self.assertEqual(decision.accion, AccionGuarida(ATRAPAR))

    # Turno 6 con el pícaro en una sala vecina.
    def test_turno_6_en_sala_vecina(self):
        # Estado: pícaro en 3, guardián en 4, ruido 1.
        estado = EstadoGuarida(6, 3, 4, ruido=1, tesoros_recogidos=frozenset({2, 3}))
        # Decisión del guardián.
        decision = self.motor.decidir(estado)
        # Elige Lanzar red.
        self.assertEqual(decision.accion, AccionGuarida(LANZAR_RED))
        # Con valor 0.
        self.assertEqual(decision.valor, F(0))

    # Turno 5 (decide la persona).
    def test_turno_5(self):
        # Decisión de la persona en el turno 5.
        decision = self.motor.decidir(EstadoGuarida(5, 2, 4, tesoros_recogidos=self.recogidos))
        # Valores de cada acción.
        self.assertEqual(decision.valores, [
            (AccionGuarida(CAMINAR, 1), F(1)), (AccionGuarida(CAMINAR, 4), F(1, 3)),
            (AccionGuarida(CORRER, 3), F(0)), (AccionGuarida(CORRER, 5), F(0)),
            (AccionGuarida(ESCONDERSE), F(1)),
        ])
        # Elige Correr a la sala 3 (empata con la 5 y va primero).
        self.assertEqual((decision.accion, decision.valor), (AccionGuarida(CORRER, 3), F(0)))
        # Y avisa del empate.
        self.assertTrue(decision.hubo_empate)

    # Lanzar red contra un pícaro escondido.
    def test_red_contra_picaro_escondido(self):
        # Guardián en 5, pícaro escondido en 4 con 3 puntos: red = 1/6·(+1) + 5/6·(−1) = −2/3
        estado = EstadoGuarida(6, 4, 5, tesoros_recogidos=frozenset({2, 4}), escondido=True)
        # Decisión del guardián.
        decision = self.motor.decidir(estado)
        # Elige Lanzar red con valor -2/3.
        self.assertEqual((decision.accion, decision.valor), (AccionGuarida(LANZAR_RED), F(-2, 3)))


# Pruebas de la caché.
class PruebasCache(unittest.TestCase):
    """La caché debe dar exactamente los mismos valores que la búsqueda completa."""

    # Compara motor con caché y sin caché en todos los estados alcanzables desde cierto turno.
    def comparar(self, juego, desde_turno):
        # Motor con caché.
        con_cache = Expectiminimax(juego, usar_cache=True)
        # Motor sin caché.
        sin_cache = Expectiminimax(juego)
        # Estados alcanzables desde ese turno en adelante.
        estados = [e for e in estados_alcanzables(juego) if e.turno >= desde_turno]
        # Debe haber al menos un estado.
        self.assertTrue(estados)
        # Recorre cada estado.
        for estado in estados:
            # Ambos motores deben dar el mismo valor.
            self.assertEqual(con_cache.valor(estado), sin_cache.valor(estado))
            # Si el estado no es terminal...
            if not juego.es_terminal(estado):
                # ...también deben dar los mismos valores por acción.
                self.assertEqual(con_cache.decidir(estado).valores, sin_cache.decidir(estado).valores)

    # Caché en la cripta (desde el turno 4, para que la prueba no sea muy lenta).
    def test_cripta(self):
        # Compara desde el turno 4.
        self.comparar(Cripta(), desde_turno=4)

    # Caché en la guarida (todos los turnos).
    def test_guarida(self):
        # Compara desde el turno 1.
        self.comparar(Guarida(), desde_turno=1)

    # En el estado inicial de la cripta, la caché da lo mismo con menos nodos.
    def test_estado_inicial_cripta(self):
        # Juego y estado inicial.
        juego = Cripta()
        inicio = juego.estado_inicial()
        # Decisión con caché.
        con_cache = Expectiminimax(juego, usar_cache=True).decidir(inicio)
        # Decisión sin caché.
        sin_cache = Expectiminimax(juego).decidir(inicio)
        # Mismos valores.
        self.assertEqual(con_cache.valores, sin_cache.valores)
        # LIB assertLess: falla si el primer valor no es menor. La caché recorre menos nodos.
        self.assertLess(con_cache.nodos.total, sin_cache.nodos.total)


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
