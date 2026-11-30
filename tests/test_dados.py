import unittest
from collections import Counter
from fractions import Fraction

from src.juego.contrato import Resultado
from src.juego.dados import (
    Dado,
    d4,
    d4_mas,
    d6,
    d6_n_o_mas,
    distribucion,
    probabilidad_n_o_mas,
    probabilidad_n_o_menos,
)


class PruebasDistribuciones(unittest.TestCase):
    def test_d4_y_d6_son_uniformes_exactos(self):
        self.assertEqual(d4(), {cara: Fraction(1, 4) for cara in range(1, 5)})
        self.assertEqual(d6(), {cara: Fraction(1, 6) for cara in range(1, 7)})

    def test_todas_las_distribuciones_suman_uno_con_fraction(self):
        for dist in (d4(), d6(), d4_mas(2), distribucion(20)):
            self.assertEqual(sum(dist.values()), 1)
            self.assertTrue(all(type(p) is Fraction for p in dist.values()))

    def test_d4_mas_2_va_de_3_a_6(self):
        self.assertEqual(d4_mas(2), {valor: Fraction(1, 4) for valor in range(3, 7)})

    def test_d6_n_o_mas_del_enunciado(self):
        self.assertEqual(d6_n_o_mas(4), (Fraction(1, 2), Fraction(1, 2)))
        self.assertEqual(d6_n_o_mas(3), (Fraction(2, 3), Fraction(1, 3)))
        self.assertEqual(d6_n_o_mas(5), (Fraction(1, 3), Fraction(2, 3)))
        self.assertEqual(d6_n_o_mas(6), (Fraction(1, 6), Fraction(5, 6)))

    def test_d6_uno_o_dos(self):
        self.assertEqual(probabilidad_n_o_menos(6, 2), Fraction(1, 3))

    def test_limites_invalidos(self):
        with self.assertRaises(ValueError):
            probabilidad_n_o_mas(6, 7)
        with self.assertRaises(ValueError):
            probabilidad_n_o_menos(6, 0)
        with self.assertRaises(ValueError):
            distribucion(0)


class PruebasDadoConSemilla(unittest.TestCase):
    def test_misma_semilla_misma_secuencia(self):
        a, b = Dado(123), Dado(123)
        self.assertEqual([a.tirar(6) for _ in range(50)], [b.tirar(6) for _ in range(50)])

    def test_semillas_distintas_cambian_la_secuencia(self):
        a, b = Dado(1), Dado(2)
        self.assertNotEqual([a.tirar(6) for _ in range(50)], [b.tirar(6) for _ in range(50)])

    def test_sin_semilla_genera_una_y_la_expone(self):
        dado = Dado()
        self.assertIsInstance(dado.semilla, int)
        copia = Dado(dado.semilla)
        self.assertEqual([dado.tirar(4) for _ in range(20)], [copia.tirar(4) for _ in range(20)])

    def test_tirar_queda_en_rango(self):
        dado = Dado(7)
        self.assertEqual({dado.tirar(4) for _ in range(500)}, {1, 2, 3, 4})

    def test_elegir_con_probabilidad_uno(self):
        unico = Resultado(Fraction(1), "estado")
        dado = Dado(0)
        self.assertTrue(all(dado.elegir([unico]) is unico for _ in range(20)))

    def test_elegir_respeta_las_probabilidades(self):
        resultados = [Resultado(Fraction(1, 6), "a"), Resultado(Fraction(1, 2), "b"),
                      Resultado(Fraction(1, 3), "c")]
        dado = Dado(2026)
        n = 60_000
        conteo = Counter(dado.elegir(resultados).estado for _ in range(n))
        for resultado in resultados:
            self.assertAlmostEqual(conteo[resultado.estado] / n, float(resultado.probabilidad),
                                   delta=0.01)

    def test_elegir_es_reproducible(self):
        resultados = [Resultado(Fraction(1, 4), cara) for cara in range(1, 5)]
        a, b = Dado(99), Dado(99)
        self.assertEqual([a.elegir(resultados).estado for _ in range(30)],
                         [b.elegir(resultados).estado for _ in range(30)])


if __name__ == "__main__":
    unittest.main()
