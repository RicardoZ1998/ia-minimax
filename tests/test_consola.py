import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from src.consola.main import Consola, a_json, formatear_valor, main
from src.ia.agentes import AgenteMinimax
from src.juego.opcion1_cripta import Cripta, EstadoCripta
from src.juego.opcion3_guarida import EstadoGuarida, Guarida


class Guion:
    """Entrada simulada: devuelve las respuestas en orden y lanza EOFError al acabarse."""

    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.preguntas = []

    def __call__(self, mensaje):
        self.preguntas.append(mensaje)
        if not self.respuestas:
            raise EOFError
        return self.respuestas.pop(0)


class BaseConsola(unittest.TestCase):
    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self.carpeta.cleanup)

    def ejecutar(self, respuestas, usar_cache=False, **kwargs):
        lineas = []
        guion = Guion(respuestas)
        consola = Consola(entrada=guion, salida=lineas.append,
                          carpeta_registros=Path(self.carpeta.name), usar_cache=usar_cache)
        consola.ejecutar(**kwargs)
        return "\n".join(lineas), guion

    def registros(self):
        return [json.loads(r.read_text(encoding="utf-8"))
                for r in sorted(Path(self.carpeta.name).glob("*.json"))]


class PruebasPartidaGuarida(BaseConsola):
    def test_partida_completa_muestra_todo_lo_exigido(self):
        salida, _ = self.ejecutar(["3", "42", "1", "1", "1", "n"])
        self.assertIn("Opción 3: La guarida del dragón", salida)
        self.assertIn("Semilla de los dados: 42", salida)
        self.assertIn("Acciones legales:", salida)
        self.assertIn("Resultado del dado:", salida)
        self.assertIn("Valor de cada acción", salida)
        self.assertIn("<- elegida", salida)
        self.assertIn("Nodos recorridos:", salida)
        self.assertIn("Tiempo:", salida)
        self.assertIn("=== Fin de la partida ===", salida)
        self.assertIn("Gana", salida)
        self.assertTrue(salida.endswith("Hasta luego."))

    def test_cada_turno_del_pnj_queda_registrado(self):
        self.ejecutar(["3", "42", "1", "1", "1", "n"])
        (registro,) = self.registros()
        self.assertEqual(registro["semilla"], 42)
        self.assertEqual([t["turno"] for t in registro["turnos"]], [1, 2, 3, 4, 5, 6])
        for turno in registro["turnos"]:
            self.assertIn("tirada", turno)
            if turno["jugador"] == "Guardián":
                self.assertIn(turno["accion"], turno["valores"])
                self.assertGreater(turno["nodos"]["total"], 0)
                self.assertGreaterEqual(turno["segundos"], 0)
        self.assertIn(registro["utilidad"], (-1, 1))

    def test_misma_semilla_y_mismas_jugadas_dan_la_misma_partida(self):
        self.ejecutar(["3", "7", "2", "1", "3", "n"])
        self.ejecutar(["3", "7", "2", "1", "3", "n"])
        primero, segundo = self.registros()
        for registro in (primero, segundo):
            for turno in registro["turnos"]:
                turno.pop("segundos", None)
        self.assertEqual(primero, segundo)

    def test_entradas_invalidas_se_vuelven_a_pedir(self):
        salida, _ = self.ejecutar(["9", "3", "abc", "5", "0", "99", "texto", "1", "1", "1", "n"])
        self.assertIn("Opción no válida", salida)
        self.assertIn("La semilla debe ser un número entero.", salida)
        self.assertIn("Entrada no válida", salida)
        self.assertEqual(len(self.registros()), 1)

    def test_sin_semilla_se_genera_y_se_muestra(self):
        salida, _ = self.ejecutar(["3", "", "1", "1", "1", "n"])
        (registro,) = self.registros()
        self.assertIn(f"Semilla de los dados: {registro['semilla']}", salida)

    def test_jugar_otra_partida(self):
        self.ejecutar(["3", "1", "1", "1", "1", "s", "3", "2", "1", "1", "1", "n"])
        self.assertEqual(len(self.registros()), 2)

    def test_salir_desde_el_menu_y_al_cerrar_la_entrada(self):
        salida, _ = self.ejecutar(["0"])
        self.assertTrue(salida.endswith("Hasta luego."))
        salida, _ = self.ejecutar(["3", "5", "1"])
        self.assertTrue(salida.endswith("Hasta luego."))
        self.assertEqual(self.registros(), [])

    def test_opcion_y_semilla_por_parametro(self):
        salida, guion = self.ejecutar(["1", "1", "1", "n"], opcion="3", semilla=11)
        self.assertIn("Semilla de los dados: 11", salida)
        self.assertFalse(any("Escoge una opción" in p for p in guion.preguntas))


class PruebasPartidaCripta(BaseConsola):
    def test_partida_con_cache(self):
        salida, _ = self.ejecutar(["1", "3", "2", "1", "1", "n"], usar_cache=True)
        self.assertIn("Opción 1: La cripta del nigromante", salida)
        self.assertIn("Nodos recorridos con caché:", salida)
        (registro,) = self.registros()
        self.assertTrue(registro["usar_cache"])
        self.assertTrue(Cripta().es_terminal(EstadoCripta(**registro["estado_final"])))

    def test_ejemplo_del_enunciado_en_pantalla(self):
        lineas = []
        consola = Consola(entrada=Guion([]), salida=lineas.append,
                          carpeta_registros=Path(self.carpeta.name))
        consola.turno_pnj(Cripta(), EstadoCripta(6, 10, 7), AgenteMinimax(usar_cache=False), {})
        salida = "\n".join(lineas)
        self.assertIn("Drenar vida  +1/2 (+0.5000)  <- elegida", salida)
        self.assertIn("Rayo         -1/4 (-0.2500)", salida)
        self.assertIn("Nodos recorridos: 16 (MAX 1, MIN 0, AZAR 4, terminales 11)", salida)


class PruebasUtilidades(unittest.TestCase):
    def test_formatear_valor(self):
        self.assertEqual(formatear_valor(Fraction(1, 2)), "+1/2 (+0.5000)")
        self.assertEqual(formatear_valor(Fraction(0)), "0 (+0.0000)")
        self.assertEqual(formatear_valor(Fraction(-27, 1024)), "-27/1024 (-0.0264)")

    def test_a_json_convierte_estados(self):
        estado = EstadoGuarida(2, 4, 3, tesoros_recogidos=frozenset({4, 2}))
        datos = a_json(estado)
        self.assertEqual(datos["tesoros_recogidos"], [2, 4])
        json.dumps(datos)

    def test_motivos_del_final(self):
        self.assertEqual(Cripta().describir_final(EstadoCripta(7, 6, 6)), "Empate: ambos terminan con 6 PV.")
        self.assertIn("despertó al dragón", Guarida().describir_final(EstadoGuarida(3, 2, 3, ruido=3)))

    def test_main_lee_los_parametros(self):
        with mock.patch.object(Consola, "ejecutar") as ejecutar:
            main(["--opcion", "3", "--semilla", "5", "--cache"])
        ejecutar.assert_called_once_with("3", 5)


if __name__ == "__main__":
    unittest.main()
