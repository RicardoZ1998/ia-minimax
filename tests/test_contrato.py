# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB dataclasses.dataclass: crea la clase de estado del juego de prueba (con frozen=True queda inmutable).
from dataclasses import dataclass
# LIB fractions.Fraction: probabilidades exactas.
from fractions import Fraction

# Elementos del contrato que se van a probar.
from src.juego.contrato import (
    # Utilidad cuando gana la persona.
    GANA_PERSONA,
    # Utilidad cuando gana el PNJ.
    GANA_PNJ,
    # Utilidad de empate.
    EMPATE,
    # Nombre del jugador humano.
    PERSONA,
    # Nombre del jugador IA.
    PNJ,
    # Error de acción ilegal.
    AccionIlegal,
    # Error de probabilidad inválida.
    ErrorDeProbabilidad,
    # Clase base abstracta.
    Juego,
    # Una rama del nodo de azar.
    Resultado,
    # Junta ramas con el mismo estado.
    agrupar,
    # Valida una distribución de probabilidad.
    validar_distribucion,
)
# Dado con semilla y distribución del d4.
from src.juego.dados import Dado, d4


# LIB dataclass(frozen=True): estado inmutable y "hashable" del juego de prueba.
@dataclass(frozen=True)
# Estado del juego de prueba.
class EstadoMoneda:
    # Turno actual.
    turno: int
    # Puntos de la persona.
    puntos_persona: int
    # Puntos del PNJ.
    puntos_pnj: int


# Juego mínimo inventado solo para probar el contrato (no es una opción real).
class JuegoDePrueba(Juego[EstadoMoneda, str]):
    """Dos turnos. «Lanzar» tira un d4: con 3 o 4 suma un punto. «Esperar» no hace nada."""

    # Nombre del juego de prueba.
    nombre = "Juego de prueba"

    # Estado inicial: turno 1 y 0 puntos para ambos.
    def estado_inicial(self):
        # Devuelve el estado inicial.
        return EstadoMoneda(1, 0, 0)

    # Turnos impares la persona, pares el PNJ.
    def jugador_actual(self, estado):
        # Devuelve el jugador según el turno.
        return PERSONA if estado.turno % 2 == 1 else PNJ

    # Dos acciones siempre disponibles.
    def acciones_legales(self, estado):
        # Lanzar y Esperar.
        return ["Lanzar", "Esperar"]

    # Ramas de cada acción.
    def resultados(self, estado, accion):
        # Esperar no usa dado: una rama con probabilidad 1 y 0 puntos.
        if accion == "Esperar":
            # Devuelve la única rama.
            return [Resultado(Fraction(1), self._siguiente(estado, 0))]
        # Lanzar: una rama por cada cara del d4.
        return [
            # Con cara 3 o 4 suma 1 punto; con 1 o 2, 0 puntos.
            Resultado(p, self._siguiente(estado, 1 if cara >= 3 else 0), f"d4={cara}")
            # Recorre las 4 caras.
            for cara, p in d4().items()
        ]

    # El juego termina después de 2 turnos.
    def es_terminal(self, estado):
        # Terminal si el turno pasó de 2.
        return estado.turno > 2

    # Quién gana según los puntos.
    def utilidad(self, estado):
        # Si el PNJ tiene más puntos, gana el PNJ.
        if estado.puntos_pnj > estado.puntos_persona:
            # +1.
            return GANA_PNJ
        # Si tiene menos, gana la persona.
        if estado.puntos_pnj < estado.puntos_persona:
            # -1.
            return GANA_PERSONA
        # Si no, empate.
        return EMPATE

    # Texto del estado.
    def describir(self, estado):
        # Turno y marcador.
        return f"Turno {estado.turno}: {estado.puntos_persona} - {estado.puntos_pnj}"

    # Auxiliar: crea el estado siguiente sumando puntos a quien jugó.
    def _siguiente(self, estado, puntos):
        # Si jugó la persona, suma a la persona.
        if self.jugador_actual(estado) == PERSONA:
            # Estado con un turno más y los puntos de la persona actualizados.
            return EstadoMoneda(estado.turno + 1, estado.puntos_persona + puntos, estado.puntos_pnj)
        # Si jugó el PNJ, suma al PNJ.
        return EstadoMoneda(estado.turno + 1, estado.puntos_persona, estado.puntos_pnj + puntos)


# Pruebas de validar_distribucion.
class PruebasValidacion(unittest.TestCase):
    # Una distribución exacta es aceptada (no debe lanzar error).
    def test_acepta_distribucion_exacta(self):
        # 1/3 + 2/3 = 1.
        validar_distribucion([Resultado(Fraction(1, 3), "a"), Resultado(Fraction(2, 3), "b")])

    # Un float debe ser rechazado.
    def test_rechaza_float(self):
        # LIB assertRaises: la prueba pasa solo si dentro del bloque se lanza ese error.
        with self.assertRaises(ErrorDeProbabilidad):
            # 0.5 es float, no Fraction.
            validar_distribucion([Resultado(0.5, "a"), Resultado(Fraction(1, 2), "b")])

    # Un entero sin Fraction debe ser rechazado.
    def test_rechaza_entero_sin_fraction(self):
        # Se espera error.
        with self.assertRaises(ErrorDeProbabilidad):
            # 1 es int, no Fraction.
            validar_distribucion([Resultado(1, "a")])

    # Una suma distinta de 1 debe ser rechazada.
    def test_rechaza_suma_distinta_de_uno(self):
        # Se espera error.
        with self.assertRaises(ErrorDeProbabilidad):
            # 1/4 + 1/4 = 1/2, no 1.
            validar_distribucion([Resultado(Fraction(1, 4), "a"), Resultado(Fraction(1, 4), "b")])

    # Una probabilidad 0 debe ser rechazada.
    def test_rechaza_probabilidad_cero_o_negativa(self):
        # Se espera error.
        with self.assertRaises(ErrorDeProbabilidad):
            # La primera rama tiene probabilidad 0.
            validar_distribucion([Resultado(Fraction(0), "a"), Resultado(Fraction(1), "b")])

    # Una lista vacía debe ser rechazada.
    def test_rechaza_lista_vacia(self):
        # Se espera error.
        with self.assertRaises(ErrorDeProbabilidad):
            # Lista sin resultados.
            validar_distribucion([])


# Pruebas de agrupar.
class PruebasAgrupar(unittest.TestCase):
    # Suma probabilidades de estados iguales y conserva el orden de aparición.
    def test_suma_probabilidades_de_estados_iguales_y_conserva_orden(self):
        # Agrupa cuatro ramas: dos de "falla" y dos de "acierta".
        ramas = agrupar([
            Resultado(Fraction(1, 6), "falla", "d6=1"),
            Resultado(Fraction(1, 6), "acierta", "d6=4"),
            Resultado(Fraction(1, 6), "falla", "d6=2"),
            Resultado(Fraction(1, 2), "acierta", "d6=5-6"),
        ])
        # El orden debe ser el de primera aparición: falla, acierta.
        self.assertEqual([r.estado for r in ramas], ["falla", "acierta"])
        # Probabilidades sumadas: 1/6+1/6 = 1/3 y 1/6+1/2 = 2/3.
        self.assertEqual([r.probabilidad for r in ramas], [Fraction(1, 3), Fraction(2, 3)])
        # Las tiradas de "falla" quedan unidas por coma.
        self.assertEqual(ramas[0].tirada, "d6=1, d6=2")


# Pruebas de la clase base Juego usando el juego de prueba.
class PruebasJuegoBase(unittest.TestCase):
    # LIB setUp: se ejecuta antes de CADA prueba; crea un juego y su estado inicial.
    def setUp(self):
        # Juego de prueba.
        self.juego = JuegoDePrueba()
        # Estado inicial.
        self.inicio = self.juego.estado_inicial()

    # No se puede crear un juego al que le faltan métodos abstractos.
    def test_no_se_puede_instanciar_un_juego_incompleto(self):
        # Clase interna incompleta (solo define estado_inicial).
        class Incompleto(Juego):
            # Único método definido.
            def estado_inicial(self):
                # Devuelve nada útil.
                return None

        # LIB abc: al faltar métodos abstractos, Python lanza TypeError al instanciar.
        with self.assertRaises(TypeError):
            # Intenta crear el juego incompleto.
            Incompleto()

    # ramas debe agrupar y validar.
    def test_ramas_agrupa_y_valida(self):
        # Ramas de "Lanzar".
        ramas = self.juego.ramas(self.inicio, "Lanzar")
        # Las 4 caras del d4 se agrupan en 2 ramas.
        self.assertEqual(len(ramas), 2)
        # Cada rama vale 1/2.
        self.assertEqual([r.probabilidad for r in ramas], [Fraction(1, 2), Fraction(1, 2)])
        # La primera rama junta las tiradas 1 y 2.
        self.assertEqual(ramas[0].tirada, "d4=1, d4=2")
        # Las probabilidades suman 1.
        self.assertEqual(sum(r.probabilidad for r in ramas), 1)

    # Una acción sin dado tiene una sola rama de probabilidad 1.
    def test_accion_sin_dado_tiene_una_rama_de_probabilidad_uno(self):
        # Ramas de "Esperar".
        ramas = self.juego.ramas(self.inicio, "Esperar")
        # Solo una rama con probabilidad 1.
        self.assertEqual([r.probabilidad for r in ramas], [Fraction(1)])

    # aplicar es reproducible con la misma semilla.
    def test_aplicar_es_reproducible_con_semilla(self):
        # Función auxiliar que juega 30 veces "Lanzar" con una semilla.
        def jugar(semilla):
            # Dado con esa semilla.
            dado = Dado(semilla)
            # Lista de las 30 tiradas.
            return [self.juego.aplicar(self.inicio, "Lanzar", dado).tirada for _ in range(30)]

        # Dos corridas con la misma semilla deben ser iguales.
        self.assertEqual(jugar(5), jugar(5))

    # aplicar rechaza acciones que no son legales.
    def test_aplicar_rechaza_accion_ilegal(self):
        # Se espera error de acción ilegal.
        with self.assertRaises(AccionIlegal):
            # "Volar" no es una acción legal.
            self.juego.aplicar(self.inicio, "Volar", Dado(0))

    # aplicar rechaza estados terminales.
    def test_aplicar_rechaza_estado_terminal(self):
        # Se espera error de acción ilegal.
        with self.assertRaises(AccionIlegal):
            # El turno 3 ya es terminal.
            self.juego.aplicar(EstadoMoneda(3, 0, 0), "Esperar", Dado(0))

    # Los estados iguales son iguales y tienen el mismo hash.
    def test_estados_inmutables_y_comparables(self):
        # Dos estados con los mismos datos son iguales.
        self.assertEqual(EstadoMoneda(1, 0, 0), self.inicio)
        # Y tienen el mismo hash (por eso sirven de clave en la caché).
        self.assertEqual(hash(EstadoMoneda(1, 0, 0)), hash(self.inicio))


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
