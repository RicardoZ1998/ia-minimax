import unittest
from dataclasses import dataclass
from fractions import Fraction

from src.juego.contrato import (
    GANA_PERSONA,
    GANA_PNJ,
    EMPATE,
    PERSONA,
    PNJ,
    AccionIlegal,
    ErrorDeProbabilidad,
    Juego,
    Resultado,
    agrupar,
    validar_distribucion,
)
from src.juego.dados import Dado, d4


@dataclass(frozen=True)
class EstadoMoneda:
    turno: int
    puntos_persona: int
    puntos_pnj: int


class JuegoDePrueba(Juego[EstadoMoneda, str]):
    """Dos turnos. «Lanzar» tira un d4: con 3 o 4 suma un punto. «Esperar» no hace nada."""

    nombre = "Juego de prueba"

    def estado_inicial(self):
        return EstadoMoneda(1, 0, 0)

    def jugador_actual(self, estado):
        return PERSONA if estado.turno % 2 == 1 else PNJ

    def acciones_legales(self, estado):
        return ["Lanzar", "Esperar"]

    def resultados(self, estado, accion):
        if accion == "Esperar":
            return [Resultado(Fraction(1), self._siguiente(estado, 0))]
        return [
            Resultado(p, self._siguiente(estado, 1 if cara >= 3 else 0), f"d4={cara}")
            for cara, p in d4().items()
        ]

    def es_terminal(self, estado):
        return estado.turno > 2

    def utilidad(self, estado):
        if estado.puntos_pnj > estado.puntos_persona:
            return GANA_PNJ
        if estado.puntos_pnj < estado.puntos_persona:
            return GANA_PERSONA
        return EMPATE

    def describir(self, estado):
        return f"Turno {estado.turno}: {estado.puntos_persona} - {estado.puntos_pnj}"

    def _siguiente(self, estado, puntos):
        if self.jugador_actual(estado) == PERSONA:
            return EstadoMoneda(estado.turno + 1, estado.puntos_persona + puntos, estado.puntos_pnj)
        return EstadoMoneda(estado.turno + 1, estado.puntos_persona, estado.puntos_pnj + puntos)


class PruebasValidacion(unittest.TestCase):
    def test_acepta_distribucion_exacta(self):
        validar_distribucion([Resultado(Fraction(1, 3), "a"), Resultado(Fraction(2, 3), "b")])

    def test_rechaza_float(self):
        with self.assertRaises(ErrorDeProbabilidad):
            validar_distribucion([Resultado(0.5, "a"), Resultado(Fraction(1, 2), "b")])

    def test_rechaza_entero_sin_fraction(self):
        with self.assertRaises(ErrorDeProbabilidad):
            validar_distribucion([Resultado(1, "a")])

    def test_rechaza_suma_distinta_de_uno(self):
        with self.assertRaises(ErrorDeProbabilidad):
            validar_distribucion([Resultado(Fraction(1, 4), "a"), Resultado(Fraction(1, 4), "b")])

    def test_rechaza_probabilidad_cero_o_negativa(self):
        with self.assertRaises(ErrorDeProbabilidad):
            validar_distribucion([Resultado(Fraction(0), "a"), Resultado(Fraction(1), "b")])

    def test_rechaza_lista_vacia(self):
        with self.assertRaises(ErrorDeProbabilidad):
            validar_distribucion([])


class PruebasAgrupar(unittest.TestCase):
    def test_suma_probabilidades_de_estados_iguales_y_conserva_orden(self):
        ramas = agrupar([
            Resultado(Fraction(1, 6), "falla", "d6=1"),
            Resultado(Fraction(1, 6), "acierta", "d6=4"),
            Resultado(Fraction(1, 6), "falla", "d6=2"),
            Resultado(Fraction(1, 2), "acierta", "d6=5-6"),
        ])
        self.assertEqual([r.estado for r in ramas], ["falla", "acierta"])
        self.assertEqual([r.probabilidad for r in ramas], [Fraction(1, 3), Fraction(2, 3)])
        self.assertEqual(ramas[0].tirada, "d6=1, d6=2")


class PruebasJuegoBase(unittest.TestCase):
    def setUp(self):
        self.juego = JuegoDePrueba()
        self.inicio = self.juego.estado_inicial()

    def test_no_se_puede_instanciar_un_juego_incompleto(self):
        class Incompleto(Juego):
            def estado_inicial(self):
                return None

        with self.assertRaises(TypeError):
            Incompleto()

    def test_ramas_agrupa_y_valida(self):
        ramas = self.juego.ramas(self.inicio, "Lanzar")
        self.assertEqual(len(ramas), 2)
        self.assertEqual([r.probabilidad for r in ramas], [Fraction(1, 2), Fraction(1, 2)])
        self.assertEqual(ramas[0].tirada, "d4=1, d4=2")
        self.assertEqual(sum(r.probabilidad for r in ramas), 1)

    def test_accion_sin_dado_tiene_una_rama_de_probabilidad_uno(self):
        ramas = self.juego.ramas(self.inicio, "Esperar")
        self.assertEqual([r.probabilidad for r in ramas], [Fraction(1)])

    def test_aplicar_es_reproducible_con_semilla(self):
        def jugar(semilla):
            dado = Dado(semilla)
            return [self.juego.aplicar(self.inicio, "Lanzar", dado).tirada for _ in range(30)]

        self.assertEqual(jugar(5), jugar(5))

    def test_aplicar_rechaza_accion_ilegal(self):
        with self.assertRaises(AccionIlegal):
            self.juego.aplicar(self.inicio, "Volar", Dado(0))

    def test_aplicar_rechaza_estado_terminal(self):
        with self.assertRaises(AccionIlegal):
            self.juego.aplicar(EstadoMoneda(3, 0, 0), "Esperar", Dado(0))

    def test_estados_inmutables_y_comparables(self):
        self.assertEqual(EstadoMoneda(1, 0, 0), self.inicio)
        self.assertEqual(hash(EstadoMoneda(1, 0, 0)), hash(self.inicio))


if __name__ == "__main__":
    unittest.main()
