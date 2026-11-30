"""Guardado de resultados con metadatos para poder repetir cada experimento."""

from __future__ import annotations

import json
import platform
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from ..juego.opciones import OPCIONES

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_RESULTADOS = RAIZ / "resultados"


def version_del_codigo() -> str:
    """Commit actual de git; agrega «+cambios» si hay cambios sin guardar."""
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ,
                                capture_output=True, text=True, check=True).stdout.strip()
        cambios = subprocess.run(["git", "status", "--porcelain"], cwd=RAIZ,
                                 capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "desconocida"
    return f"{commit}+cambios" if cambios else commit


def metadatos(**parametros: Any) -> dict:
    return {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "version_codigo": version_del_codigo(),
        "python": platform.python_version(),
        "parametros": parametros,
    }


def opciones_a_correr(opcion: str | None) -> list[str]:
    return [opcion] if opcion else list(OPCIONES)


def guardar(datos: dict, markdown: str, nombre: str, carpeta: Path | None = None) -> tuple[Path, Path]:
    """Guarda ``nombre.json`` y ``nombre.md`` en la carpeta de resultados."""
    carpeta = Path(carpeta or CARPETA_RESULTADOS)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_json = carpeta / f"{nombre}.json"
    ruta_md = carpeta / f"{nombre}.md"
    ruta_json.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    ruta_md.write_text(markdown, encoding="utf-8")
    return ruta_json, ruta_md


def tabla_markdown(encabezados: list[str], filas: list[list[Any]]) -> str:
    lineas = ["| " + " | ".join(encabezados) + " |",
              "|" + "|".join("---" for _ in encabezados) + "|"]
    lineas += ["| " + " | ".join(str(celda) for celda in fila) + " |" for fila in filas]
    return "\n".join(lineas)


def porcentaje(parte: int, total: int) -> str:
    return f"{100 * parte / total:.1f} %"


def pie_de_metadatos(meta: dict) -> str:
    parametros = ", ".join(f"{k} = {v}" for k, v in meta["parametros"].items())
    return (f"\n\n_Generado el {meta['fecha']} con la versión de código {meta['version_codigo']} "
            f"(Python {meta['python']}). Parámetros: {parametros}._\n")
