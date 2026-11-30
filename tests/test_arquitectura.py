"""Verifica la separación entre lógica del juego, IA, consola y experimentos."""

import ast
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

CAPAS = ("juego", "ia", "consola", "experimentos")

CAPAS_PERMITIDAS = {
    "juego": {"juego"},
    "ia": {"juego", "ia"},
    "consola": {"juego", "ia", "consola"},
    "experimentos": {"juego", "ia", "experimentos"},
}

MUESTREO_PROHIBIDO_EN_IA = {"aplicar", "elegir", "tirar"}
EVALUACION_SOLO_EN_AGENTES = {"efecto_inmediato"}
ARCHIVOS_DE_AGENTES = {"agentes.py"}


def nombre_modulo(ruta: Path, raiz: Path) -> str:
    partes = ruta.relative_to(raiz).with_suffix("").parts
    if partes[-1] == "__init__":
        partes = partes[:-1]
    return ".".join(partes)


def importaciones(ruta: Path, raiz: Path) -> set[str]:
    """Nombres completos de los módulos que importa un archivo, con los relativos resueltos."""
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    modulo = nombre_modulo(ruta, raiz)
    paquete = modulo if ruta.name == "__init__.py" else modulo.rpartition(".")[0]
    nombres = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.level:
                partes = paquete.split(".")
                partes = partes[: len(partes) - (nodo.level - 1)]
                if nodo.module:
                    partes.append(nodo.module)
                base = ".".join(partes)
            else:
                base = nodo.module
            nombres.add(base)
            nombres.update(f"{base}.{alias.name}" for alias in nodo.names)
    return nombres


def interno(nombre: str) -> list[str] | None:
    """Partes del nombre dentro de ``src`` si es un módulo del proyecto, o ``None``."""
    partes = nombre.split(".")
    if partes[0] == "src":
        partes = partes[1:]
    if partes and partes[0] in CAPAS:
        return partes
    return [] if nombre.split(".")[0] == "src" else None


def capa_de(ruta: Path, raiz: Path) -> str | None:
    partes = ruta.relative_to(raiz).parts
    if len(partes) >= 3 and partes[0] == "src" and partes[1] in CAPAS:
        return partes[1]
    return None


def revisar_archivo(ruta: Path, raiz: Path) -> list[str]:
    capa = capa_de(ruta, raiz)
    if capa is None:
        return []
    relativa = ruta.relative_to(raiz).as_posix()
    errores = []
    for nombre in sorted(importaciones(ruta, raiz)):
        partes = interno(nombre)
        if partes is None:
            raiz_modulo = nombre.split(".")[0]
            if raiz_modulo not in sys.stdlib_module_names:
                errores.append(f"{relativa}: librería externa no permitida «{nombre}»")
            elif capa == "ia" and raiz_modulo in {"random", "secrets"} \
                    and ruta.name not in ARCHIVOS_DE_AGENTES:
                errores.append(f"{relativa}: la IA no puede muestrear con «{nombre}»")
            continue
        if not partes:
            continue
        destino = partes[0]
        if destino not in CAPAS_PERMITIDAS[capa]:
            errores.append(f"{relativa}: la capa «{capa}» no puede importar «{nombre}»")
        elif capa == "ia" and destino == "juego" and len(partes) > 1 and partes[1] != "contrato":
            errores.append(f"{relativa}: la IA solo puede usar el contrato, no «{nombre}»")

    if capa == "ia":
        for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
            if not isinstance(nodo, ast.Attribute):
                continue
            if nodo.attr in MUESTREO_PROHIBIDO_EN_IA:
                errores.append(f"{relativa}: la IA no puede llamar «.{nodo.attr}» (tira dados)")
            if nodo.attr in EVALUACION_SOLO_EN_AGENTES and ruta.name not in ARCHIVOS_DE_AGENTES:
                errores.append(f"{relativa}: el motor no puede usar «.{nodo.attr}» (evaluación)")
    return errores


def revisar_proyecto(raiz: Path) -> list[str]:
    errores = []
    for ruta in sorted((raiz / "src").rglob("*.py")):
        errores.extend(revisar_archivo(ruta, raiz))
    return errores


class PruebasArquitecturaDelProyecto(unittest.TestCase):
    def test_existen_las_cuatro_capas(self):
        for capa in CAPAS:
            self.assertTrue((RAIZ / "src" / capa / "__init__.py").is_file(), capa)

    def test_no_hay_dependencias_prohibidas(self):
        self.assertEqual(revisar_proyecto(RAIZ), [])


class PruebasDelVerificador(unittest.TestCase):
    """El verificador debe fallar cuando se agrega a propósito un import prohibido."""

    def revisar(self, ruta_relativa: str, codigo: str) -> list[str]:
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            ruta = raiz / ruta_relativa
            ruta.parent.mkdir(parents=True)
            ruta.write_text(codigo, encoding="utf-8")
            return revisar_archivo(ruta, raiz)

    def test_juego_no_puede_importar_ia(self):
        self.assertTrue(self.revisar("src/juego/malo.py", "from ..ia import expectiminimax\n"))
        self.assertTrue(self.revisar("src/juego/malo.py", "import src.ia.expectiminimax\n"))

    def test_juego_no_puede_importar_consola_ni_experimentos(self):
        self.assertTrue(self.revisar("src/juego/malo.py", "from src.consola import main\n"))
        self.assertTrue(self.revisar("src/juego/malo.py", "from ..experimentos import exp1\n"))

    def test_ia_no_puede_importar_una_opcion_concreta(self):
        self.assertTrue(self.revisar("src/ia/malo.py", "from ..juego import opcion1_cripta\n"))
        self.assertTrue(self.revisar("src/ia/malo.py", "from ..juego.dados import Dado\n"))

    def test_ia_no_puede_importar_consola_ni_experimentos(self):
        self.assertTrue(self.revisar("src/ia/malo.py", "from ..consola import main\n"))
        self.assertTrue(self.revisar("src/ia/malo.py", "import src.experimentos\n"))

    def test_motor_no_puede_muestrear_dados(self):
        self.assertTrue(self.revisar("src/ia/expectiminimax.py", "import random\n"))
        self.assertTrue(self.revisar("src/ia/expectiminimax.py",
                                     "def f(j, s, a, d):\n    return j.aplicar(s, a, d)\n"))

    def test_motor_no_puede_usar_funcion_de_evaluacion(self):
        self.assertTrue(self.revisar("src/ia/expectiminimax.py",
                                     "def f(j, a, b):\n    return j.efecto_inmediato(a, b)\n"))
        self.assertEqual(self.revisar("src/ia/agentes.py",
                                      "def f(j, a, b):\n    return j.efecto_inmediato(a, b)\n"), [])

    def test_consola_no_puede_importar_experimentos(self):
        self.assertTrue(self.revisar("src/consola/main.py", "from ..experimentos import exp2\n"))

    def test_experimentos_no_pueden_importar_consola(self):
        self.assertTrue(self.revisar("src/experimentos/exp1.py", "from src.consola import main\n"))

    def test_no_se_permiten_librerias_externas(self):
        self.assertTrue(self.revisar("src/ia/malo.py", "import numpy\n"))

    def test_imports_permitidos_no_generan_errores(self):
        self.assertEqual(self.revisar("src/ia/expectiminimax.py",
                                      "from fractions import Fraction\n"
                                      "from ..juego.contrato import PNJ, Juego\n"), [])
        self.assertEqual(self.revisar("src/ia/agentes.py", "import random\n"), [])
        self.assertEqual(self.revisar("src/consola/main.py",
                                      "from ..juego.dados import Dado\n"
                                      "from ..ia import expectiminimax\n"), [])


if __name__ == "__main__":
    unittest.main()
