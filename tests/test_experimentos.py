# LIB json: convierte texto JSON a diccionarios (para leer los resultados guardados).
import json
# LIB math: aquí se usa math.sqrt para calcular a mano la desviación esperada.
import math
# LIB tempfile: crea carpetas temporales que se borran solas (para no ensuciar resultados/).
import tempfile
# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path

# Los tres módulos de experimentos.
from src.experimentos import exp1_valores_iniciales, exp2_minimax_vs_minimax, exp3_torneo_agentes
# Función que arma tablas Markdown.
from src.experimentos.reporte import tabla_markdown
# Funciones del simulador.
from src.experimentos.simulador import correr_partidas, jugar_partida, promedios_acumulados, resumir
# Los tres agentes.
from src.ia.agentes import AgenteAzar, AgenteMinimax, AgenteVoraz
# Dado con semilla.
from src.juego.dados import Dado
# Juego de la guarida.
from src.juego.opcion3_guarida import Guarida


# Función de salida que no hace nada (para que los experimentos no impriman durante las pruebas).
def silencio(*_):
    # No hace nada.
    pass


# Pruebas del simulador.
class PruebasSimulador(unittest.TestCase):
    # Una partida devuelve una utilidad válida.
    def test_partida_devuelve_una_utilidad_valida(self):
        # Juega una partida azar vs voraz.
        utilidad = jugar_partida(Guarida(), AgenteAzar(1), AgenteVoraz(), Dado(3))
        # En la guarida solo puede ser -1 o 1.
        self.assertIn(utilidad, (-1, 1))

    # Misma semilla, mismos resultados.
    def test_misma_semilla_mismos_resultados(self):
        # Función auxiliar que corre 200 partidas.
        def correr():
            # Devuelve la lista de resultados.
            return correr_partidas(Guarida(), AgenteAzar(1), AgenteAzar(2), 200, semilla=5)

        # Dos corridas deben dar exactamente lo mismo.
        self.assertEqual(correr(), correr())

    # El simulador avisa el progreso.
    def test_avisa_el_progreso(self):
        # Lista donde se guardan los avisos.
        avisos = []
        # 30 partidas; cada aviso guarda cuántas van.
        correr_partidas(Guarida(), AgenteVoraz(), AgenteVoraz(), 30, 0,
                        lambda hechas, total: avisos.append(hechas))
        # El último aviso es la partida 30.
        self.assertEqual(avisos[-1], 30)
        # Hubo 10 avisos en total (uno cada 3 partidas).
        self.assertEqual(len(avisos), 10)


# Pruebas de las estadísticas.
class PruebasEstadisticas(unittest.TestCase):
    # Resumen con valores conocidos.
    def test_resumen_con_valores_conocidos(self):
        # Resultados: dos victorias del PNJ, un empate y una derrota.
        resumen = resumir([1, 1, 0, -1])
        # Conteos esperados.
        self.assertEqual((resumen.gana_pnj, resumen.empates, resumen.gana_persona), (2, 1, 1))
        # LIB assertAlmostEqual: compara decimales con una tolerancia muy pequeña. Promedio 0.25.
        self.assertAlmostEqual(resumen.promedio, 0.25)
        # Desviación estándar calculada a mano con math.sqrt.
        desviacion = math.sqrt(((0.75 ** 2) * 2 + 0.25 ** 2 + 1.25 ** 2) / 3)
        # Debe coincidir con la del resumen.
        self.assertAlmostEqual(resumen.desviacion, desviacion)
        # Error estándar = desviación / raíz de 4 = desviación / 2.
        self.assertAlmostEqual(resumen.error_estandar, desviacion / 2)
        # [C1] MODIFICABLE: si cambia Z_95 en simulador.py (1.96), se cambia también aquí.
        self.assertAlmostEqual(resumen.ic95_superior - resumen.promedio, 1.96 * desviacion / 2)

    # Resumir una lista vacía es un error.
    def test_resumen_vacio_falla(self):
        # LIB assertRaises: pasa solo si se lanza ese error.
        with self.assertRaises(ValueError):
            # Lista vacía.
            resumir([])

    # Promedios acumulados.
    def test_promedios_acumulados(self):
        # Cada 2 partidas, más el total: promedios 0.0, 0.5 y 0.4.
        self.assertEqual(promedios_acumulados([1, -1, 1, 1, 0], cada=2),
                         [(2, 0.0), (4, 0.5), (5, 0.4)])

    # Formato de la tabla Markdown.
    def test_tabla_markdown(self):
        # Una tabla de 2 columnas y 1 fila.
        self.assertEqual(tabla_markdown(["a", "b"], [[1, 2]]), "| a | b |\n|---|---|\n| 1 | 2 |")


# Pruebas de los tres experimentos.
class PruebasExperimentos(unittest.TestCase):
    # LIB setUp: se ejecuta antes de CADA prueba.
    def setUp(self):
        # Carpeta temporal para los resultados.
        self.carpeta = tempfile.TemporaryDirectory()
        # LIB addCleanup: borra la carpeta temporal al terminar la prueba.
        self.addCleanup(self.carpeta.cleanup)
        # Ruta de la carpeta.
        self.ruta = Path(self.carpeta.name)

    # Lee un archivo JSON de la carpeta temporal.
    def leer(self, nombre):
        # Devuelve su contenido como diccionario.
        return json.loads((self.ruta / nombre).read_text(encoding="utf-8"))

    # Experimento 1 en la guarida.
    def test_experimento_1(self):
        # Corre el experimento 1 solo para la opción 3, sin imprimir.
        (resultado,) = exp1_valores_iniciales.main(["--opcion", "3"], self.ruta, silencio)
        # [C2] MODIFICABLE: al cambiar reglas de la guarida, cambian estos valores exactos (1/18, 10/27, 1/2).
        # Valor del estado inicial.
        self.assertEqual(resultado["valor_inicial"], "1/18")
        # Valor de cada primera acción.
        self.assertEqual([a["valor"] for a in resultado["acciones"]], ["1/18", "10/27", "1/18", "1/2"])
        # Acciones empatadas en el mejor valor.
        self.assertEqual(resultado["mejores_acciones"], ["Caminar a la sala 2", "Correr a la sala 4"])
        # Quién tiene la ventaja.
        self.assertEqual(resultado["ventaja"], "Guardián (PNJ)")
        # Lee el JSON guardado.
        guardado = self.leer("exp1_opcion3.json")
        # Debe incluir la versión del código en los metadatos.
        self.assertIn("version_codigo", guardado["metadatos"])
        # LIB assertTrue: falla si es falso. También se guardó el .md.
        self.assertTrue((self.ruta / "exp1_opcion3.md").is_file())

    # Experimento 2 en la guarida.
    def test_experimento_2(self):
        # Corre el experimento 2 con 300 partidas y semilla 4.
        (resultado,) = exp2_minimax_vs_minimax.main(
            ["--opcion", "3", "--partidas", "300", "--semilla", "4"], self.ruta, silencio)
        # Resumen estadístico.
        resumen = resultado["resumen"]
        # Victorias + empates + derrotas = 300.
        self.assertEqual(resumen["gana_pnj"] + resumen["empates"] + resumen["gana_persona"], 300)
        # V(s0) de la guarida.
        self.assertEqual(resultado["valor_inicial"], "1/18")
        # El último punto de la convergencia es la partida 300.
        self.assertEqual(resultado["convergencia"][-1]["partidas"], 300)
        # La semilla quedó guardada en los metadatos.
        self.assertEqual(self.leer("exp2_opcion3.json")["metadatos"]["parametros"]["semilla"], 4)
        # Lee el CSV de convergencia.
        csv = (self.ruta / "exp2_opcion3_convergencia.csv").read_text(encoding="utf-8").splitlines()
        # Primera línea: encabezados.
        self.assertEqual(csv[0], "partidas,promedio_acumulado,valor_inicial")
        # Encabezado + 3 puntos (100, 200, 300).
        self.assertEqual(len(csv), 4)

    # Con pocas partidas avisa.
    def test_experimento_2_avisa_si_son_pocas_partidas(self):
        # Lista donde se capturan los mensajes.
        avisos = []
        # Corre con solo 10 partidas.
        exp2_minimax_vs_minimax.main(["--opcion", "3", "--partidas", "10"], self.ruta, avisos.append)
        # El primer mensaje es el aviso del mínimo de partidas.
        self.assertIn("al menos 10000", avisos[0])

    # Experimento 3 en la guarida.
    def test_experimento_3(self):
        # Corre el experimento 3 con 40 partidas por combinación.
        (resultado,) = exp3_torneo_agentes.main(
            ["--opcion", "3", "--partidas", "40", "--semilla", "4"], self.ruta, silencio)
        # Pares (PNJ, persona) en el orden en que se corrieron.
        pares = [(c["pnj"], c["persona"]) for c in resultado["combinaciones"]]
        # Deben ser las 6 combinaciones en orden.
        self.assertEqual(pares, [(pnj, persona) for pnj in ("Minimax", "Voraz", "Azar")
                                 for persona in ("Azar", "Voraz")])
        # Revisa cada combinación.
        for combinacion in resultado["combinaciones"]:
            # Su resumen.
            r = combinacion["resumen"]
            # Victorias + empates + derrotas = 40.
            self.assertEqual(r["gana_pnj"] + r["empates"] + r["gana_persona"], 40)
        # Se guardó el .md.
        self.assertTrue((self.ruta / "exp3_opcion3.md").is_file())

    # Los experimentos son reproducibles.
    def test_experimentos_reproducibles(self):
        # Mismos argumentos en las dos corridas.
        argumentos = ["--opcion", "3", "--partidas", "40", "--semilla", "8"]
        # Primera corrida.
        primero = exp3_torneo_agentes.main(argumentos, self.ruta, silencio)
        # Segunda corrida.
        segundo = exp3_torneo_agentes.main(argumentos, self.ruta, silencio)
        # Deben dar exactamente lo mismo.
        self.assertEqual(primero, segundo)

    # Minimax como PNJ rinde más que el azar.
    def test_minimax_gana_mas_que_el_azar_como_pnj(self):
        # Partidas por cada prueba.
        partidas = 300
        # Resumen con PNJ minimax.
        minimax = resumir(correr_partidas(Guarida(), AgenteAzar(1), AgenteMinimax(), partidas, 0))
        # Resumen con PNJ azar.
        azar = resumir(correr_partidas(Guarida(), AgenteAzar(1), AgenteAzar(2), partidas, 0))
        # LIB assertGreater: falla si el primer valor no es mayor. Minimax debe tener mejor promedio.
        self.assertGreater(minimax.promedio, azar.promedio)


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
