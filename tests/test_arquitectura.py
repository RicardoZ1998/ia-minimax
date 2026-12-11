"""Verifica la separación entre lógica del juego, IA, consola y experimentos."""

# LIB ast: lee el código fuente como árbol sintáctico, sin ejecutarlo (para revisar qué importa cada archivo).
import ast
# LIB sys: aquí se usa sys.stdlib_module_names, el conjunto de nombres de módulos de la biblioteca estándar.
import sys
# LIB tempfile: crea carpetas temporales que se borran solas (para probar el verificador con código "malo").
import tempfile
# LIB unittest: biblioteca estándar de pruebas automáticas; cada método "test_..." es una prueba.
import unittest
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path

# Raíz del proyecto: sube un nivel desde la carpeta tests.
RAIZ = Path(__file__).resolve().parents[1]

# Las cuatro capas del proyecto.
CAPAS = ("juego", "ia", "consola", "experimentos")

# Qué capas puede importar cada capa.
# [C1] MODIFICABLE: al cambiar la arquitectura (por ejemplo, que la GUI use experimentos), se edita aquí.
CAPAS_PERMITIDAS = {
    # El juego solo puede importarse a sí mismo.
    "juego": {"juego"},
    # La IA puede usar juego e ia.
    "ia": {"juego", "ia"},
    # La consola puede usar juego, ia y consola.
    "consola": {"juego", "ia", "consola"},
    # Los experimentos pueden usar juego, ia y experimentos (no la consola).
    "experimentos": {"juego", "ia", "experimentos"},
}

# Métodos que la IA no puede llamar porque tiran dados.
MUESTREO_PROHIBIDO_EN_IA = {"aplicar", "elegir", "tirar"}
# Método de evaluación: solo pueden usarlo los agentes, no el motor.
EVALUACION_SOLO_EN_AGENTES = {"efecto_inmediato"}
# Archivos de la IA que sí pueden usar azar y evaluación.
ARCHIVOS_DE_AGENTES = {"agentes.py"}


# Convierte una ruta de archivo en nombre de módulo ("src/ia/agentes.py" -> "src.ia.agentes").
def nombre_modulo(ruta: Path, raiz: Path) -> str:
    # Partes de la ruta sin la extensión.
    partes = ruta.relative_to(raiz).with_suffix("").parts
    # Si es un __init__, el módulo es la carpeta.
    if partes[-1] == "__init__":
        # Quita "__init__".
        partes = partes[:-1]
    # Une las partes con puntos.
    return ".".join(partes)


# Devuelve los nombres completos de todo lo que importa un archivo.
def importaciones(ruta: Path, raiz: Path) -> set[str]:
    """Nombres completos de los módulos que importa un archivo, con los relativos resueltos."""
    # LIB ast.parse: convierte el código del archivo en un árbol sintáctico.
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    # Nombre del módulo de este archivo.
    modulo = nombre_modulo(ruta, raiz)
    # Paquete al que pertenece (para resolver imports relativos como "from ..juego").
    paquete = modulo if ruta.name == "__init__.py" else modulo.rpartition(".")[0]
    # Conjunto de nombres importados.
    nombres = set()
    # LIB ast.walk: recorre todos los nodos del árbol.
    for nodo in ast.walk(arbol):
        # Si es "import x"...
        if isinstance(nodo, ast.Import):
            # ...agrega cada nombre importado.
            nombres.update(alias.name for alias in nodo.names)
        # Si es "from x import y"...
        elif isinstance(nodo, ast.ImportFrom):
            # Si es relativo (tiene puntos)...
            if nodo.level:
                # Partes del paquete actual.
                partes = paquete.split(".")
                # Sube tantos niveles como indiquen los puntos.
                partes = partes[: len(partes) - (nodo.level - 1)]
                # Si indica un módulo, lo agrega.
                if nodo.module:
                    # Agrega el módulo.
                    partes.append(nodo.module)
                # Nombre completo base.
                base = ".".join(partes)
            # Si es absoluto...
            else:
                # ...usa el módulo tal cual.
                base = nodo.module
            # Agrega el módulo base.
            nombres.add(base)
            # Agrega también cada nombre importado como submódulo posible.
            nombres.update(f"{base}.{alias.name}" for alias in nodo.names)
    # Devuelve todos los nombres.
    return nombres


# Dice si un nombre pertenece al proyecto y devuelve sus partes dentro de "src".
def interno(nombre: str) -> list[str] | None:
    """Partes del nombre dentro de ``src`` si es un módulo del proyecto, o ``None``."""
    # Separa el nombre por puntos.
    partes = nombre.split(".")
    # Si empieza con "src", lo quita.
    if partes[0] == "src":
        # Partes sin "src".
        partes = partes[1:]
    # Si lo que queda empieza con una capa...
    if partes and partes[0] in CAPAS:
        # ...devuelve las partes.
        return partes
    # Si es "src" a secas devuelve lista vacía; si es otra cosa (externa) devuelve None.
    return [] if nombre.split(".")[0] == "src" else None


# Devuelve a qué capa pertenece un archivo (o None si no está en una capa).
def capa_de(ruta: Path, raiz: Path) -> str | None:
    # Partes de la ruta relativa.
    partes = ruta.relative_to(raiz).parts
    # Debe ser src/<capa>/<archivo>.
    if len(partes) >= 3 and partes[0] == "src" and partes[1] in CAPAS:
        # Devuelve el nombre de la capa.
        return partes[1]
    # No pertenece a ninguna capa.
    return None


# Revisa un archivo y devuelve la lista de errores de arquitectura que encuentre.
def revisar_archivo(ruta: Path, raiz: Path) -> list[str]:
    # Capa del archivo.
    capa = capa_de(ruta, raiz)
    # Si no está en una capa, no se revisa.
    if capa is None:
        # Sin errores.
        return []
    # Ruta relativa con "/" para los mensajes.
    relativa = ruta.relative_to(raiz).as_posix()
    # Lista de errores encontrados.
    errores = []
    # Revisa cada importación en orden alfabético.
    for nombre in sorted(importaciones(ruta, raiz)):
        # Partes si es del proyecto; None si es externo.
        partes = interno(nombre)
        # Si NO es del proyecto...
        if partes is None:
            # Nombre del módulo raíz (antes del primer punto).
            raiz_modulo = nombre.split(".")[0]
            # Si no pertenece a la biblioteca estándar...
            if raiz_modulo not in sys.stdlib_module_names:
                # ...es una librería externa, prohibida.
                errores.append(f"{relativa}: librería externa no permitida «{nombre}»")
            # Si es la capa IA y usa random/secrets fuera de agentes.py...
            elif capa == "ia" and raiz_modulo in {"random", "secrets"} \
                    and ruta.name not in ARCHIVOS_DE_AGENTES:
                # ...la IA no puede muestrear.
                errores.append(f"{relativa}: la IA no puede muestrear con «{nombre}»")
            # Pasa al siguiente import.
            continue
        # Si es "src" a secas, no hay nada que revisar.
        if not partes:
            # Pasa al siguiente import.
            continue
        # Capa de destino del import.
        destino = partes[0]
        # Si la capa de este archivo no puede importar esa capa...
        if destino not in CAPAS_PERMITIDAS[capa]:
            # ...error de dependencia prohibida.
            errores.append(f"{relativa}: la capa «{capa}» no puede importar «{nombre}»")
        # Si la IA importa algo de juego que no sea el contrato...
        elif capa == "ia" and destino == "juego" and len(partes) > 1 and partes[1] != "contrato":
            # ...error: solo se permite el contrato.
            errores.append(f"{relativa}: la IA solo puede usar el contrato, no «{nombre}»")

    # Revisiones extra solo para la capa IA.
    if capa == "ia":
        # Recorre todos los nodos del archivo.
        for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
            # Solo interesan los accesos a atributos (como "objeto.metodo").
            if not isinstance(nodo, ast.Attribute):
                # Salta el resto de nodos.
                continue
            # Si llama a un método que tira dados...
            if nodo.attr in MUESTREO_PROHIBIDO_EN_IA:
                # ...error.
                errores.append(f"{relativa}: la IA no puede llamar «.{nodo.attr}» (tira dados)")
            # Si usa evaluación fuera de agentes.py...
            if nodo.attr in EVALUACION_SOLO_EN_AGENTES and ruta.name not in ARCHIVOS_DE_AGENTES:
                # ...error: el motor no puede evaluar.
                errores.append(f"{relativa}: el motor no puede usar «.{nodo.attr}» (evaluación)")
    # Devuelve los errores (lista vacía = todo bien).
    return errores


# Revisa todos los archivos de src.
def revisar_proyecto(raiz: Path) -> list[str]:
    # Lista de errores.
    errores = []
    # Recorre cada .py dentro de src, en orden.
    for ruta in sorted((raiz / "src").rglob("*.py")):
        # Agrega los errores de ese archivo.
        errores.extend(revisar_archivo(ruta, raiz))
    # Devuelve todos los errores.
    return errores


# Pruebas sobre el proyecto real.
class PruebasArquitecturaDelProyecto(unittest.TestCase):
    # Deben existir las cuatro carpetas de capas.
    def test_existen_las_cuatro_capas(self):
        # Recorre cada capa.
        for capa in CAPAS:
            # LIB assertTrue: falla si la condición es falsa. Debe existir su __init__.py.
            self.assertTrue((RAIZ / "src" / capa / "__init__.py").is_file(), capa)

    # No debe haber dependencias prohibidas.
    def test_no_hay_dependencias_prohibidas(self):
        # La lista de errores debe estar vacía.
        self.assertEqual(revisar_proyecto(RAIZ), [])


# Pruebas del propio verificador: debe detectar imports prohibidos.
class PruebasDelVerificador(unittest.TestCase):
    """El verificador debe fallar cuando se agrega a propósito un import prohibido."""

    # Auxiliar: escribe un archivo temporal con "codigo" y devuelve los errores que encuentra el verificador.
    def revisar(self, ruta_relativa: str, codigo: str) -> list[str]:
        # LIB tempfile.TemporaryDirectory: carpeta temporal que se borra al salir del bloque.
        with tempfile.TemporaryDirectory() as carpeta:
            # Raíz temporal.
            raiz = Path(carpeta)
            # Ruta del archivo de prueba.
            ruta = raiz / ruta_relativa
            # Crea las carpetas necesarias.
            ruta.parent.mkdir(parents=True)
            # Escribe el código "malo".
            ruta.write_text(codigo, encoding="utf-8")
            # Devuelve los errores detectados.
            return revisar_archivo(ruta, raiz)

    # El juego no puede importar la IA.
    def test_juego_no_puede_importar_ia(self):
        # Import relativo a la IA.
        self.assertTrue(self.revisar("src/juego/malo.py", "from ..ia import expectiminimax\n"))
        # Import absoluto a la IA.
        self.assertTrue(self.revisar("src/juego/malo.py", "import src.ia.expectiminimax\n"))

    # El juego no puede importar consola ni experimentos.
    def test_juego_no_puede_importar_consola_ni_experimentos(self):
        # Importa la consola.
        self.assertTrue(self.revisar("src/juego/malo.py", "from src.consola import main\n"))
        # Importa los experimentos.
        self.assertTrue(self.revisar("src/juego/malo.py", "from ..experimentos import exp1\n"))

    # La IA no puede importar una opción concreta.
    def test_ia_no_puede_importar_una_opcion_concreta(self):
        # Importa la cripta.
        self.assertTrue(self.revisar("src/ia/malo.py", "from ..juego import opcion1_cripta\n"))
        # Importa los dados (no es el contrato).
        self.assertTrue(self.revisar("src/ia/malo.py", "from ..juego.dados import Dado\n"))

    # La IA no puede importar consola ni experimentos.
    def test_ia_no_puede_importar_consola_ni_experimentos(self):
        # Importa la consola.
        self.assertTrue(self.revisar("src/ia/malo.py", "from ..consola import main\n"))
        # Importa los experimentos.
        self.assertTrue(self.revisar("src/ia/malo.py", "import src.experimentos\n"))

    # El motor no puede muestrear dados.
    def test_motor_no_puede_muestrear_dados(self):
        # Importa random.
        self.assertTrue(self.revisar("src/ia/expectiminimax.py", "import random\n"))
        # Llama a "aplicar" (que tira el dado).
        self.assertTrue(self.revisar("src/ia/expectiminimax.py",
                                     "def f(j, s, a, d):\n    return j.aplicar(s, a, d)\n"))

    # El motor no puede usar función de evaluación; los agentes sí.
    def test_motor_no_puede_usar_funcion_de_evaluacion(self):
        # En el motor es error.
        self.assertTrue(self.revisar("src/ia/expectiminimax.py",
                                     "def f(j, a, b):\n    return j.efecto_inmediato(a, b)\n"))
        # En agentes.py está permitido (sin errores).
        self.assertEqual(self.revisar("src/ia/agentes.py",
                                      "def f(j, a, b):\n    return j.efecto_inmediato(a, b)\n"), [])

    # La consola no puede importar experimentos.
    def test_consola_no_puede_importar_experimentos(self):
        # Importa experimentos desde la consola.
        self.assertTrue(self.revisar("src/consola/main.py", "from ..experimentos import exp2\n"))

    # Los experimentos no pueden importar la consola.
    def test_experimentos_no_pueden_importar_consola(self):
        # Importa la consola desde experimentos.
        self.assertTrue(self.revisar("src/experimentos/exp1.py", "from src.consola import main\n"))

    # No se permiten librerías externas.
    def test_no_se_permiten_librerias_externas(self):
        # numpy no es de la biblioteca estándar.
        self.assertTrue(self.revisar("src/ia/malo.py", "import numpy\n"))

    # Los imports permitidos no deben dar errores.
    def test_imports_permitidos_no_generan_errores(self):
        # El motor puede usar fractions y el contrato.
        self.assertEqual(self.revisar("src/ia/expectiminimax.py",
                                      "from fractions import Fraction\n"
                                      "from ..juego.contrato import PNJ, Juego\n"), [])
        # Los agentes sí pueden usar random.
        self.assertEqual(self.revisar("src/ia/agentes.py", "import random\n"), [])
        # La consola puede usar el juego y la IA.
        self.assertEqual(self.revisar("src/consola/main.py",
                                      "from ..juego.dados import Dado\n"
                                      "from ..ia import expectiminimax\n"), [])


# Solo se ejecuta si el archivo se corre directamente.
if __name__ == "__main__":
    # LIB unittest.main: corre todas las pruebas de este archivo.
    unittest.main()
