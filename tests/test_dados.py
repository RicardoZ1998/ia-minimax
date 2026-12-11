# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB collections.Counter: cuenta cuántas veces aparece cada elemento (para medir frecuencias de los dados).
from collections import Counter
# LIB fractions.Fraction: probabilidades exactas con las que se comparan los resultados.
from fractions import Fraction

# Clase Resultado del contrato (una rama de un nodo de azar).
from src.juego.contrato import Resultado
# Funciones y clases de dados que se van a probar.
from src.juego.dados import (
    # Generador de tiradas con semilla.
    Dado,
    # Distribución del d4.
    d4,
    # Distribución de d4 + bono.
    d4_mas,
    # Distribución del d6.
    d6,
    # Probabilidad de "d6: N o más" (éxito, fallo).
    d6_n_o_mas,
    # Distribución genérica de un dado de N caras.
    distribucion,
    # Probabilidad de "N o más".
    probabilidad_n_o_mas,
    # Probabilidad de "N o menos".
    probabilidad_n_o_menos,
)


# Grupo de pruebas de las distribuciones de probabilidad.
class PruebasDistribuciones(unittest.TestCase):
    # Comprueba que d4 y d6 son uniformes y exactos.
    def test_d4_y_d6_son_uniformes_exactos(self):
        # LIB assertEqual: la prueba falla si los dos valores no son iguales. d4 debe ser {1..4: 1/4}.
        self.assertEqual(d4(), {cara: Fraction(1, 4) for cara in range(1, 5)})
        # d6 debe ser {1..6: 1/6}.
        self.assertEqual(d6(), {cara: Fraction(1, 6) for cara in range(1, 7)})

    # Comprueba que toda distribución suma 1 y usa Fraction.
    def test_todas_las_distribuciones_suman_uno_con_fraction(self):
        # Recorre cuatro distribuciones distintas.
        for dist in (d4(), d6(), d4_mas(2), distribucion(20)):
            # La suma de probabilidades debe ser exactamente 1.
            self.assertEqual(sum(dist.values()), 1)
            # LIB assertTrue: falla si la condición no es verdadera. Todas las probabilidades deben ser Fraction.
            self.assertTrue(all(type(p) is Fraction for p in dist.values()))

    # Comprueba que d4 + 2 da 3, 4, 5 o 6 con 1/4 cada uno.
    def test_d4_mas_2_va_de_3_a_6(self):
        # [C1] MODIFICABLE: al cambiar el bono de la Poción, se cambia el 2 y el rango range(3, 7).
        self.assertEqual(d4_mas(2), {valor: Fraction(1, 4) for valor in range(3, 7)})

    # Comprueba las probabilidades "d6: N o más" del enunciado.
    def test_d6_n_o_mas_del_enunciado(self):
        # 4 o más: 1/2 de éxito y 1/2 de fallo.
        self.assertEqual(d6_n_o_mas(4), (Fraction(1, 2), Fraction(1, 2)))
        # 3 o más: 2/3 y 1/3.
        self.assertEqual(d6_n_o_mas(3), (Fraction(2, 3), Fraction(1, 3)))
        # 5 o más: 1/3 y 2/3.
        self.assertEqual(d6_n_o_mas(5), (Fraction(1, 3), Fraction(2, 3)))
        # 6 o más: 1/6 y 5/6.
        self.assertEqual(d6_n_o_mas(6), (Fraction(1, 6), Fraction(5, 6)))

    # Comprueba "d6: 1 o 2" (ruido al caminar).
    def test_d6_uno_o_dos(self):
        # 2 o menos en un d6 = 2/6 = 1/3.
        self.assertEqual(probabilidad_n_o_menos(6, 2), Fraction(1, 3))

    # Comprueba que los límites inválidos lanzan error.
    def test_limites_invalidos(self):
        # LIB assertRaises: la prueba pasa solo si dentro del bloque se lanza ese error.
        with self.assertRaises(ValueError):
            # Un d6 no tiene "7 o más".
            probabilidad_n_o_mas(6, 7)
        # Segundo caso inválido.
        with self.assertRaises(ValueError):
            # "0 o menos" no es válido.
            probabilidad_n_o_menos(6, 0)
        # Tercer caso inválido.
        with self.assertRaises(ValueError):
            # Un dado de 0 caras no existe.
            distribucion(0)


# Grupo de pruebas del dado con semilla.
class PruebasDadoConSemilla(unittest.TestCase):
    # Misma semilla, misma secuencia.
    def test_misma_semilla_misma_secuencia(self):
        # Dos dados con la misma semilla.
        a, b = Dado(123), Dado(123)
        # Sus 50 tiradas deben ser idénticas.
        self.assertEqual([a.tirar(6) for _ in range(50)], [b.tirar(6) for _ in range(50)])

    # Semillas distintas, secuencias distintas.
    def test_semillas_distintas_cambian_la_secuencia(self):
        # Dos dados con semillas diferentes.
        a, b = Dado(1), Dado(2)
        # LIB assertNotEqual: falla si los dos valores son iguales.
        self.assertNotEqual([a.tirar(6) for _ in range(50)], [b.tirar(6) for _ in range(50)])

    # Sin semilla se genera una y se puede reutilizar.
    def test_sin_semilla_genera_una_y_la_expone(self):
        # Dado sin semilla: inventa una.
        dado = Dado()
        # LIB assertIsInstance: falla si el objeto no es del tipo dado. La semilla debe ser un entero.
        self.assertIsInstance(dado.semilla, int)
        # Un segundo dado con la semilla del primero.
        copia = Dado(dado.semilla)
        # Ambos deben dar las mismas tiradas.
        self.assertEqual([dado.tirar(4) for _ in range(20)], [copia.tirar(4) for _ in range(20)])

    # Las tiradas quedan dentro del rango 1..caras.
    def test_tirar_queda_en_rango(self):
        # Dado con semilla 7.
        dado = Dado(7)
        # En 500 tiradas de d4 deben aparecer exactamente las caras 1, 2, 3 y 4.
        self.assertEqual({dado.tirar(4) for _ in range(500)}, {1, 2, 3, 4})

    # Con probabilidad 1 siempre sale ese resultado.
    def test_elegir_con_probabilidad_uno(self):
        # Un único resultado con probabilidad 1.
        unico = Resultado(Fraction(1), "estado")
        # Dado con semilla 0.
        dado = Dado(0)
        # En 20 intentos siempre debe devolver ese mismo objeto ("is" = misma identidad).
        self.assertTrue(all(dado.elegir([unico]) is unico for _ in range(20)))

    # Las frecuencias observadas se parecen a las probabilidades.
    def test_elegir_respeta_las_probabilidades(self):
        # Tres resultados con probabilidades 1/6, 1/2 y 1/3.
        resultados = [Resultado(Fraction(1, 6), "a"), Resultado(Fraction(1, 2), "b"),
                      Resultado(Fraction(1, 3), "c")]
        # Dado con semilla 2026.
        dado = Dado(2026)
        # Número de sorteos.
        n = 60_000
        # LIB Counter: cuenta cuántas veces salió cada estado.
        conteo = Counter(dado.elegir(resultados).estado for _ in range(n))
        # Revisa cada resultado.
        for resultado in resultados:
            # LIB assertAlmostEqual(delta=0.01): la frecuencia observada debe estar a menos de 0.01 de la teórica.
            self.assertAlmostEqual(conteo[resultado.estado] / n, float(resultado.probabilidad),
                                   delta=0.01)

    # Elegir es reproducible con la misma semilla.
    def test_elegir_es_reproducible(self):
        # Cuatro resultados de 1/4 cada uno.
        resultados = [Resultado(Fraction(1, 4), cara) for cara in range(1, 5)]
        # Dos dados con la misma semilla.
        a, b = Dado(99), Dado(99)
        # Sus 30 elecciones deben ser idénticas.
        self.assertEqual([a.elegir(resultados).estado for _ in range(30)],
                         [b.elegir(resultados).estado for _ in range(30)])


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
