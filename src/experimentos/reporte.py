"""Guardado de resultados con metadatos para poder repetir cada experimento."""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB json: convierte diccionarios a texto JSON para guardar los resultados.
import json
# LIB platform: aquí se usa platform.python_version para anotar la versión de Python en los resultados.
import platform
# LIB subprocess: ejecuta comandos externos; aquí corre "git" para anotar el commit del código.
import subprocess
# LIB datetime.datetime: fecha y hora actuales para los metadatos.
from datetime import datetime
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path
# LIB typing.Any: solo anotación de tipos.
from typing import Any

# Diccionario de opciones disponibles (1 y 3).
from ..juego.opciones import OPCIONES

# Raíz del proyecto: sube dos carpetas desde este archivo.
RAIZ = Path(__file__).resolve().parents[2]
# Carpeta donde se guardan los resultados de los experimentos.
# [C1] MODIFICABLE: si se requiere otra carpeta de salida, se cambia "resultados".
CARPETA_RESULTADOS = RAIZ / "resultados"


# Devuelve el commit actual de git (la "versión" del código que generó los resultados).
def version_del_codigo() -> str:
    """Commit actual de git; agrega «+cambios» si hay cambios sin guardar."""
    # Intenta consultar a git.
    try:
        # LIB subprocess.run: ejecuta "git rev-parse --short HEAD" (commit corto) y captura su salida como texto.
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ,
                                capture_output=True, text=True, check=True).stdout.strip()
        # LIB subprocess.run: ejecuta "git status --porcelain"; si imprime algo, hay cambios sin guardar.
        cambios = subprocess.run(["git", "status", "--porcelain"], cwd=RAIZ,
                                 capture_output=True, text=True, check=True).stdout.strip()
    # Si git no está instalado (OSError) o el comando falla (CalledProcessError)...
    except (OSError, subprocess.CalledProcessError):
        # ...devuelve "desconocida" en vez de romper el experimento.
        return "desconocida"
    # Agrega "+cambios" al commit si hay modificaciones sin guardar.
    return f"{commit}+cambios" if cambios else commit


# Arma el diccionario de metadatos que se guarda junto a cada resultado.
def metadatos(**parametros: Any) -> dict:
    # Devuelve el diccionario de metadatos.
    return {
        # LIB datetime.now().isoformat: fecha y hora actual en formato estándar, hasta segundos.
        "fecha": datetime.now().isoformat(timespec="seconds"),
        # Commit de git del código.
        "version_codigo": version_del_codigo(),
        # LIB platform.python_version: versión de Python usada.
        "python": platform.python_version(),
        # Parámetros del experimento (opción, partidas, semilla...).
        "parametros": parametros,
    }


# Devuelve la lista de opciones a correr: la pedida o todas.
def opciones_a_correr(opcion: str | None) -> list[str]:
    # Si se pidió una opción devuelve solo esa; si no, todas las de OPCIONES.
    return [opcion] if opcion else list(OPCIONES)


# Guarda los resultados en un .json (datos) y un .md (tablas para el informe).
def guardar(datos: dict, markdown: str, nombre: str, carpeta: Path | None = None) -> tuple[Path, Path]:
    """Guarda ``nombre.json`` y ``nombre.md`` en la carpeta de resultados."""
    # Usa la carpeta dada o la de resultados por defecto.
    carpeta = Path(carpeta or CARPETA_RESULTADOS)
    # LIB pathlib.Path.mkdir: crea la carpeta si no existe (sin error si ya existe).
    carpeta.mkdir(parents=True, exist_ok=True)
    # Ruta del archivo JSON.
    ruta_json = carpeta / f"{nombre}.json"
    # Ruta del archivo Markdown.
    ruta_md = carpeta / f"{nombre}.md"
    # LIB json.dumps: convierte los datos a texto JSON (acentos legibles, sangría de 2 espacios) y los escribe.
    ruta_json.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    # Escribe el texto Markdown.
    ruta_md.write_text(markdown, encoding="utf-8")
    # Devuelve las dos rutas.
    return ruta_json, ruta_md


# Construye una tabla en formato Markdown.
def tabla_markdown(encabezados: list[str], filas: list[list[Any]]) -> str:
    # Primeras dos líneas: encabezados y la línea separadora "|---|---|".
    lineas = ["| " + " | ".join(encabezados) + " |",
              "|" + "|".join("---" for _ in encabezados) + "|"]
    # Agrega una línea por cada fila, con cada celda convertida a texto.
    lineas += ["| " + " | ".join(str(celda) for celda in fila) + " |" for fila in filas]
    # Une todas las líneas con saltos de línea.
    return "\n".join(lineas)


# Convierte una parte de un total en porcentaje con 1 decimal.
def porcentaje(parte: int, total: int) -> str:
    # Ej.: porcentaje(1, 4) -> "25.0 %".
    # [C2] MODIFICABLE: si se requieren más decimales, se cambia el ".1f".
    return f"{100 * parte / total:.1f} %"


# Texto final que se agrega a cada .md con fecha, versión y parámetros.
def pie_de_metadatos(meta: dict) -> str:
    # Une los parámetros como "opcion = 1, semilla = 2026".
    parametros = ", ".join(f"{k} = {v}" for k, v in meta["parametros"].items())
    # Devuelve el pie en cursiva (Markdown).
    return (f"\n\n_Generado el {meta['fecha']} con la versión de código {meta['version_codigo']} "
            f"(Python {meta['python']}). Parámetros: {parametros}._\n")
