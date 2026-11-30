import json
import math
import tempfile
import unittest
from pathlib import Path

from src.experimentos import exp1_valores_iniciales, exp2_minimax_vs_minimax, exp3_torneo_agentes
from src.experimentos.reporte import tabla_markdown
from src.experimentos.simulador import correr_partidas, jugar_partida, promedios_acumulados, resumir
from src.ia.agentes import AgenteAzar, AgenteMinimax, AgenteVoraz
from src.juego.dados import Dado
from src.juego.opcion3_guarida import Guarida


def silencio(*_):
    pass


class PruebasSimulador(unittest.TestCase):
    def test_partida_devuelve_una_utilidad_valida(self):
        utilidad = jugar_partida(Guarida(), AgenteAzar(1), AgenteVoraz(), Dado(3))
        self.assertIn(utilidad, (-1, 1))

    def test_misma_semilla_mismos_resultados(self):
        def correr():
            return correr_partidas(Guarida(), AgenteAzar(1), AgenteAzar(2), 200, semilla=5)

        self.assertEqual(correr(), correr())

    def test_avisa_el_progreso(self):
        avisos = []
        correr_partidas(Guarida(), AgenteVoraz(), AgenteVoraz(), 30, 0,
                        lambda hechas, total: avisos.append(hechas))
        self.assertEqual(avisos[-1], 30)
        self.assertEqual(len(avisos), 10)


class PruebasEstadisticas(unittest.TestCase):
    def test_resumen_con_valores_conocidos(self):
        resumen = resumir([1, 1, 0, -1])
        self.assertEqual((resumen.gana_pnj, resumen.empates, resumen.gana_persona), (2, 1, 1))
        self.assertAlmostEqual(resumen.promedio, 0.25)
        desviacion = math.sqrt(((0.75 ** 2) * 2 + 0.25 ** 2 + 1.25 ** 2) / 3)
        self.assertAlmostEqual(resumen.desviacion, desviacion)
        self.assertAlmostEqual(resumen.error_estandar, desviacion / 2)
        self.assertAlmostEqual(resumen.ic95_superior - resumen.promedio, 1.96 * desviacion / 2)

    def test_resumen_vacio_falla(self):
        with self.assertRaises(ValueError):
            resumir([])

    def test_promedios_acumulados(self):
        self.assertEqual(promedios_acumulados([1, -1, 1, 1, 0], cada=2),
                         [(2, 0.0), (4, 0.5), (5, 0.4)])

    def test_tabla_markdown(self):
        self.assertEqual(tabla_markdown(["a", "b"], [[1, 2]]), "| a | b |\n|---|---|\n| 1 | 2 |")


class PruebasExperimentos(unittest.TestCase):
    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self.carpeta.cleanup)
        self.ruta = Path(self.carpeta.name)

    def leer(self, nombre):
        return json.loads((self.ruta / nombre).read_text(encoding="utf-8"))

    def test_experimento_1(self):
        (resultado,) = exp1_valores_iniciales.main(["--opcion", "3"], self.ruta, silencio)
        self.assertEqual(resultado["valor_inicial"], "1/18")
        self.assertEqual([a["valor"] for a in resultado["acciones"]], ["1/18", "10/27", "1/18", "1/2"])
        self.assertEqual(resultado["mejores_acciones"], ["Caminar a la sala 2", "Correr a la sala 4"])
        self.assertEqual(resultado["ventaja"], "Guardián (PNJ)")
        guardado = self.leer("exp1_opcion3.json")
        self.assertIn("version_codigo", guardado["metadatos"])
        self.assertTrue((self.ruta / "exp1_opcion3.md").is_file())

    def test_experimento_2(self):
        (resultado,) = exp2_minimax_vs_minimax.main(
            ["--opcion", "3", "--partidas", "300", "--semilla", "4"], self.ruta, silencio)
        resumen = resultado["resumen"]
        self.assertEqual(resumen["gana_pnj"] + resumen["empates"] + resumen["gana_persona"], 300)
        self.assertEqual(resultado["valor_inicial"], "1/18")
        self.assertEqual(resultado["convergencia"][-1]["partidas"], 300)
        self.assertEqual(self.leer("exp2_opcion3.json")["metadatos"]["parametros"]["semilla"], 4)
        csv = (self.ruta / "exp2_opcion3_convergencia.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(csv[0], "partidas,promedio_acumulado,valor_inicial")
        self.assertEqual(len(csv), 4)

    def test_experimento_2_avisa_si_son_pocas_partidas(self):
        avisos = []
        exp2_minimax_vs_minimax.main(["--opcion", "3", "--partidas", "10"], self.ruta, avisos.append)
        self.assertIn("al menos 10000", avisos[0])

    def test_experimento_3(self):
        (resultado,) = exp3_torneo_agentes.main(
            ["--opcion", "3", "--partidas", "40", "--semilla", "4"], self.ruta, silencio)
        pares = [(c["pnj"], c["persona"]) for c in resultado["combinaciones"]]
        self.assertEqual(pares, [(pnj, persona) for pnj in ("Minimax", "Voraz", "Azar")
                                 for persona in ("Azar", "Voraz")])
        for combinacion in resultado["combinaciones"]:
            r = combinacion["resumen"]
            self.assertEqual(r["gana_pnj"] + r["empates"] + r["gana_persona"], 40)
        self.assertTrue((self.ruta / "exp3_opcion3.md").is_file())

    def test_experimentos_reproducibles(self):
        argumentos = ["--opcion", "3", "--partidas", "40", "--semilla", "8"]
        primero = exp3_torneo_agentes.main(argumentos, self.ruta, silencio)
        segundo = exp3_torneo_agentes.main(argumentos, self.ruta, silencio)
        self.assertEqual(primero, segundo)

    def test_minimax_gana_mas_que_el_azar_como_pnj(self):
        partidas = 300
        minimax = resumir(correr_partidas(Guarida(), AgenteAzar(1), AgenteMinimax(), partidas, 0))
        azar = resumir(correr_partidas(Guarida(), AgenteAzar(1), AgenteAzar(2), partidas, 0))
        self.assertGreater(minimax.promedio, azar.promedio)


if __name__ == "__main__":
    unittest.main()
