# LIB json: convierte texto JSON a diccionarios (para leer los registros de partida que guarda la consola).
import json
# LIB tempfile: crea carpetas temporales que se borran solas (para no ensuciar resultados/).
import tempfile
# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB fractions.Fraction: valores exactos para probar formatear_valor.
from fractions import Fraction
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path
# LIB unittest.mock: permite reemplazar funciones temporalmente (aquí, para espiar la llamada a ejecutar).
from unittest import mock

# Elementos de la consola que se prueban.
from src.consola.main import Consola, a_json, formatear_valor, main
# Agente PNJ con Expectiminimax.
from src.ia.agentes import AgenteMinimax
# Elementos de la Opción 1.
from src.juego.opcion1_cripta import Cripta, EstadoCripta
# Elementos de la Opción 3.
from src.juego.opcion3_guarida import EstadoGuarida, Guarida


# Simula al usuario: entrega respuestas escritas de antemano.
class Guion:
    """Entrada simulada: devuelve las respuestas en orden y lanza EOFError al acabarse."""

    # Constructor: recibe la lista de respuestas.
    def __init__(self, respuestas):
        # Copia de las respuestas por entregar.
        self.respuestas = list(respuestas)
        # Lista de preguntas que la consola hizo (para revisarlas).
        self.preguntas = []

    # Hace que el objeto se pueda usar como función, igual que input().
    def __call__(self, mensaje):
        # Guarda la pregunta.
        self.preguntas.append(mensaje)
        # Si ya no hay respuestas, simula que se cerró la entrada.
        if not self.respuestas:
            # LIB EOFError: lo que lanza input() cuando se cierra la entrada.
            raise EOFError
        # Entrega y quita la primera respuesta.
        return self.respuestas.pop(0)


# Clase base con utilidades comunes a las pruebas de consola.
class BaseConsola(unittest.TestCase):
    # LIB setUp: se ejecuta antes de CADA prueba.
    def setUp(self):
        # Carpeta temporal para los registros JSON.
        self.carpeta = tempfile.TemporaryDirectory()
        # LIB addCleanup: borra la carpeta temporal al terminar la prueba.
        self.addCleanup(self.carpeta.cleanup)

    # Corre la consola con respuestas simuladas y devuelve (salida completa, guion).
    def ejecutar(self, respuestas, usar_cache=False, **kwargs):
        # Lista donde se guardan las líneas que la consola "imprime".
        lineas = []
        # Entrada simulada.
        guion = Guion(respuestas)
        # Consola con entrada simulada y salida capturada en "lineas".
        consola = Consola(entrada=guion, salida=lineas.append,
                          carpeta_registros=Path(self.carpeta.name), usar_cache=usar_cache)
        # Corre la consola.
        consola.ejecutar(**kwargs)
        # Devuelve todo el texto y el guion.
        return "\n".join(lineas), guion

    # Lee los registros JSON guardados en la carpeta temporal.
    def registros(self):
        # Una lista de diccionarios, uno por archivo .json, en orden.
        return [json.loads(r.read_text(encoding="utf-8"))
                for r in sorted(Path(self.carpeta.name).glob("*.json"))]


# Pruebas de partidas de la guarida por consola.
class PruebasPartidaGuarida(BaseConsola):
    # Una partida completa muestra todo lo que pide el enunciado.
    def test_partida_completa_muestra_todo_lo_exigido(self):
        # Respuestas: opción 3, semilla 42, tres acciones "1" y "n" (no jugar otra).
        salida, _ = self.ejecutar(["3", "42", "1", "1", "1", "n"])
        # LIB assertIn: falla si el texto NO está en la salida. Título de la opción.
        self.assertIn("Opción 3: La guarida del dragón", salida)
        # Semilla.
        self.assertIn("Semilla de los dados: 42", salida)
        # Lista de acciones legales.
        self.assertIn("Acciones legales:", salida)
        # Resultado del dado.
        self.assertIn("Resultado del dado:", salida)
        # Tabla de valores del PNJ.
        self.assertIn("Valor de cada acción", salida)
        # Marca de la acción elegida.
        self.assertIn("<- elegida", salida)
        # Nodos recorridos.
        self.assertIn("Nodos recorridos:", salida)
        # Tiempo.
        self.assertIn("Tiempo:", salida)
        # Mensaje de fin.
        self.assertIn("=== Fin de la partida ===", salida)
        # Quién ganó.
        self.assertIn("Gana", salida)
        # LIB assertTrue: falla si es falso. Termina con la despedida.
        self.assertTrue(salida.endswith("Hasta luego."))

    # Cada turno del PNJ queda guardado con sus datos.
    def test_cada_turno_del_pnj_queda_registrado(self):
        # Juega una partida completa.
        self.ejecutar(["3", "42", "1", "1", "1", "n"])
        # Debe haber exactamente un registro.
        (registro,) = self.registros()
        # La semilla guardada es 42.
        self.assertEqual(registro["semilla"], 42)
        # Los turnos van del 1 al 6.
        self.assertEqual([t["turno"] for t in registro["turnos"]], [1, 2, 3, 4, 5, 6])
        # Revisa cada turno.
        for turno in registro["turnos"]:
            # Todos tienen la tirada.
            self.assertIn("tirada", turno)
            # Si jugó el guardián (PNJ)...
            if turno["jugador"] == "Guardián":
                # ...su acción está entre los valores calculados.
                self.assertIn(turno["accion"], turno["valores"])
                # LIB assertGreater: falla si el primer valor no es mayor. Recorrió nodos.
                self.assertGreater(turno["nodos"]["total"], 0)
                # LIB assertGreaterEqual: el tiempo es 0 o más.
                self.assertGreaterEqual(turno["segundos"], 0)
        # La utilidad en la guarida es -1 o 1 (no hay empate).
        self.assertIn(registro["utilidad"], (-1, 1))

    # Misma semilla y mismas jugadas dan la misma partida.
    def test_misma_semilla_y_mismas_jugadas_dan_la_misma_partida(self):
        # Primera partida.
        self.ejecutar(["3", "7", "2", "1", "3", "n"])
        # Segunda partida idéntica.
        self.ejecutar(["3", "7", "2", "1", "3", "n"])
        # Lee ambos registros.
        primero, segundo = self.registros()
        # Recorre los dos registros.
        for registro in (primero, segundo):
            # Recorre sus turnos.
            for turno in registro["turnos"]:
                # Quita el tiempo (varía entre corridas).
                turno.pop("segundos", None)
        # Lo demás debe ser idéntico.
        self.assertEqual(primero, segundo)

    # Las entradas inválidas se vuelven a pedir.
    def test_entradas_invalidas_se_vuelven_a_pedir(self):
        # Respuestas con errores: opción "9", semilla "abc", acciones "5", "0", "99", "texto"...
        salida, _ = self.ejecutar(["9", "3", "abc", "5", "0", "99", "texto", "1", "1", "1", "n"])
        # Aviso de opción inválida.
        self.assertIn("Opción no válida", salida)
        # Aviso de semilla inválida.
        self.assertIn("La semilla debe ser un número entero.", salida)
        # Aviso de acción inválida.
        self.assertIn("Entrada no válida", salida)
        # Aun así se completó una partida.
        self.assertEqual(len(self.registros()), 1)

    # Sin semilla se genera una y se muestra.
    def test_sin_semilla_se_genera_y_se_muestra(self):
        # Semilla vacía (Enter).
        salida, _ = self.ejecutar(["3", "", "1", "1", "1", "n"])
        # Lee el registro.
        (registro,) = self.registros()
        # La semilla inventada aparece en pantalla.
        self.assertIn(f"Semilla de los dados: {registro['semilla']}", salida)

    # Se puede jugar otra partida.
    def test_jugar_otra_partida(self):
        # Primera partida, "s" para otra, segunda partida y "n".
        self.ejecutar(["3", "1", "1", "1", "1", "s", "3", "2", "1", "1", "1", "n"])
        # Deben quedar dos registros.
        self.assertEqual(len(self.registros()), 2)

    # Salir desde el menú y al cerrar la entrada.
    def test_salir_desde_el_menu_y_al_cerrar_la_entrada(self):
        # "0" sale del programa.
        salida, _ = self.ejecutar(["0"])
        # Termina con la despedida.
        self.assertTrue(salida.endswith("Hasta luego."))
        # Entrada que se acaba a mitad de partida.
        salida, _ = self.ejecutar(["3", "5", "1"])
        # También termina con la despedida.
        self.assertTrue(salida.endswith("Hasta luego."))
        # No se guardó ningún registro (la partida no terminó).
        self.assertEqual(self.registros(), [])

    # Opción y semilla dadas por parámetro (sin preguntar).
    def test_opcion_y_semilla_por_parametro(self):
        # Solo se dan las acciones; opción y semilla vienen por parámetro.
        salida, guion = self.ejecutar(["1", "1", "1", "n"], opcion="3", semilla=11)
        # Se usa la semilla 11.
        self.assertIn("Semilla de los dados: 11", salida)
        # LIB assertFalse: falla si es verdadero. Nunca se preguntó la opción.
        self.assertFalse(any("Escoge una opción" in p for p in guion.preguntas))


# Pruebas de partidas de la cripta por consola.
class PruebasPartidaCripta(BaseConsola):
    # Partida usando caché.
    def test_partida_con_cache(self):
        # Respuestas: opción 1, semilla 3 y acciones; con caché activada.
        salida, _ = self.ejecutar(["1", "3", "2", "1", "1", "n"], usar_cache=True)
        # Título de la opción 1.
        self.assertIn("Opción 1: La cripta del nigromante", salida)
        # Aviso de que los nodos se contaron con caché.
        self.assertIn("Nodos recorridos con caché:", salida)
        # Lee el registro.
        (registro,) = self.registros()
        # Quedó anotado que se usó caché.
        self.assertTrue(registro["usar_cache"])
        # El estado final guardado es terminal.
        self.assertTrue(Cripta().es_terminal(EstadoCripta(**registro["estado_final"])))

    # El ejemplo numérico del enunciado se ve en pantalla.
    def test_ejemplo_del_enunciado_en_pantalla(self):
        # Lista para capturar la salida.
        lineas = []
        # Consola sin respuestas (no se necesita entrada).
        consola = Consola(entrada=Guion([]), salida=lineas.append,
                          carpeta_registros=Path(self.carpeta.name))
        # Turno del PNJ en el estado del ejemplo (turno 6, paladín 10 PV, nigromante 7 PV), sin caché.
        consola.turno_pnj(Cripta(), EstadoCripta(6, 10, 7), AgenteMinimax(usar_cache=False), {})
        # Une la salida.
        salida = "\n".join(lineas)
        # Drenar vida vale +1/2 y es la elegida.
        self.assertIn("Drenar vida  +1/2 (+0.5000)  <- elegida", salida)
        # Rayo vale -1/4.
        self.assertIn("Rayo         -1/4 (-0.2500)", salida)
        # Conteo de nodos del ejemplo del enunciado.
        self.assertIn("Nodos recorridos: 16 (MAX 1, MIN 0, AZAR 4, terminales 11)", salida)


# Pruebas de funciones sueltas de la consola.
class PruebasUtilidades(unittest.TestCase):
    # Formato de valores.
    def test_formatear_valor(self):
        # Positivo: lleva "+" y 4 decimales.
        self.assertEqual(formatear_valor(Fraction(1, 2)), "+1/2 (+0.5000)")
        # Cero.
        self.assertEqual(formatear_valor(Fraction(0)), "0 (+0.0000)")
        # Negativo.
        self.assertEqual(formatear_valor(Fraction(-27, 1024)), "-27/1024 (-0.0264)")

    # Conversión de estados a JSON.
    def test_a_json_convierte_estados(self):
        # Estado con un frozenset de tesoros.
        estado = EstadoGuarida(2, 4, 3, tesoros_recogidos=frozenset({4, 2}))
        # Lo convierte.
        datos = a_json(estado)
        # El conjunto queda como lista ordenada.
        self.assertEqual(datos["tesoros_recogidos"], [2, 4])
        # LIB json.dumps: si algo no fuera convertible a JSON, esta línea lanzaría error.
        json.dumps(datos)

    # Mensajes de fin de partida.
    def test_motivos_del_final(self):
        # Empate en la cripta.
        self.assertEqual(Cripta().describir_final(EstadoCripta(7, 6, 6)), "Empate: ambos terminan con 6 PV.")
        # Dragón despierto en la guarida.
        self.assertIn("despertó al dragón", Guarida().describir_final(EstadoGuarida(3, 2, 3, ruido=3)))

    # main lee los parámetros de la línea de comandos.
    def test_main_lee_los_parametros(self):
        # LIB mock.patch.object: reemplaza Consola.ejecutar por un espía.
        with mock.patch.object(Consola, "ejecutar") as ejecutar:
            # Llama a main con parámetros simulados.
            main(["--opcion", "3", "--semilla", "5", "--cache"])
        # LIB assert_called_once_with: comprueba que ejecutar se llamó una vez con ("3", 5).
        ejecutar.assert_called_once_with("3", 5)


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
