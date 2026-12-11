"""Experimento 3: tres PNJ (minimax, voraz, azar) contra dos personas (azar, voraz).

Todas las combinaciones usan la misma semilla de dados, para compararlas en
igualdad de condiciones. Los agentes al azar usan ``semilla + 1`` (persona) y
``semilla + 2`` (PNJ).

Uso:
    python -m src.experimentos.exp3_torneo_agentes [--opcion 1|3] [--partidas 1000] [--semilla 2026]
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB argparse: lee los parámetros de la línea de comandos (--opcion, --partidas, --semilla).
import argparse
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path
# LIB typing.Callable: solo anotación de tipos.
from typing import Callable

# Los tres tipos de agente y la clase base.
from ..ia.agentes import Agente, AgenteAzar, AgenteMinimax, AgenteVoraz
# Clase base Juego (solo para anotar tipos).
from ..juego.contrato import Juego
# Diccionario de opciones disponibles (1 y 3).
from ..juego.opciones import OPCIONES
# Funciones de apoyo para guardar y formatear resultados.
from .reporte import guardar, metadatos, opciones_a_correr, pie_de_metadatos, porcentaje, tabla_markdown
# Funciones para simular y resumir partidas.
from .simulador import correr_partidas, resumir

# Partidas por cada combinación PNJ-persona.
# [C1] MODIFICABLE: si se requieren más o menos partidas por combinación, se cambia el 1_000.
PARTIDAS_POR_COMBINACION = 1_000
# Tipos de PNJ que se enfrentan.
# [C2] MODIFICABLE: si se requiere otro conjunto de agentes PNJ, se edita esta tupla (y crear_agentes).
NOMBRES_PNJ = ("Minimax", "Voraz", "Azar")
# Tipos de persona que se enfrentan.
# [C3] MODIFICABLE: si se requieren otros agentes como persona, se edita esta tupla (y crear_agentes).
NOMBRES_PERSONA = ("Azar", "Voraz")


# Crea los agentes de cada tipo (se vuelven a crear en cada combinación para empezar "de cero").
def crear_agentes(semilla: int) -> tuple[dict[str, Agente], dict[str, Agente]]:
    # PNJs: minimax con caché, voraz, y azar con semilla + 2.
    pnjs = {"Minimax": AgenteMinimax(usar_cache=True), "Voraz": AgenteVoraz(),
            "Azar": AgenteAzar(semilla + 2)}
    # Personas: azar con semilla + 1, y voraz.
    personas = {"Azar": AgenteAzar(semilla + 1), "Voraz": AgenteVoraz()}
    # Devuelve ambos diccionarios.
    return pnjs, personas


# Calcula el experimento 3 para un juego.
def experimento3(juego: Juego, codigo: str, partidas: int, semilla: int,
                 salida: Callable[[str], None] = print) -> dict:
    # Lista de resultados de cada combinación.
    combinaciones = []
    # Recorre cada tipo de PNJ.
    for nombre_pnj in NOMBRES_PNJ:
        # Recorre cada tipo de persona.
        for nombre_persona in NOMBRES_PERSONA:
            # Crea agentes nuevos para esta combinación.
            pnjs, personas = crear_agentes(semilla)
            # Avisa qué combinación se corre.
            salida(f"  PNJ {nombre_pnj} contra persona {nombre_persona}...")
            # Juega todas las partidas de esta combinación (misma semilla de dados para todas).
            resultados = correr_partidas(juego, personas[nombre_persona], pnjs[nombre_pnj],
                                         partidas, semilla)
            # Guarda el resumen estadístico de esta combinación.
            combinaciones.append({"pnj": nombre_pnj, "persona": nombre_persona,
                                  "resumen": resumir(resultados).como_dict()})
    # Devuelve el diccionario con todos los datos del experimento.
    return {"opcion": codigo, "juego": juego.nombre, "semilla": semilla,
            "partidas_por_combinacion": partidas, "combinaciones": combinaciones}


# Arma el texto Markdown (tablas) del experimento 3.
def markdown(resultado: dict, juego: Juego, meta: dict) -> str:
    # Filas de la tabla detallada.
    filas = []
    # Recorre cada combinación.
    for c in resultado["combinaciones"]:
        # Resumen de la combinación.
        r = c["resumen"]
        # Número de partidas.
        n = r["partidas"]
        # Agrega una fila: PNJ, persona, victorias, empates, derrotas y promedio.
        filas.append([
            # Tipo de PNJ y de persona.
            c["pnj"], c["persona"],
            # Victorias del PNJ con porcentaje.
            f"{r['gana_pnj']} ({porcentaje(r['gana_pnj'], n)})",
            # Empates con porcentaje.
            f"{r['empates']} ({porcentaje(r['empates'], n)})",
            # Derrotas del PNJ con porcentaje.
            f"{r['gana_persona']} ({porcentaje(r['gana_persona'], n)})",
            # Promedio de utilidad con 3 decimales.
            f"{r['promedio']:+.3f}",
        ])
    # Tabla detallada de las 6 combinaciones.
    detalle = tabla_markdown(
        # Encabezados.
        [f"PNJ ({juego.nombre_pnj})", f"Persona ({juego.nombre_persona})",
         "Victorias del PNJ", "Empates", "Derrotas del PNJ", "Promedio"],
        # Filas.
        filas,
    )
    # Diccionario (pnj, persona) -> resumen, para armar la tabla compacta.
    por_par = {(c["pnj"], c["persona"]): c["resumen"] for c in resultado["combinaciones"]}
    # Tabla compacta: porcentaje de victorias del PNJ por combinación.
    resumen = tabla_markdown(
        # Encabezados: una columna por tipo de persona.
        ["PNJ \\ Persona"] + [f"contra {p}" for p in NOMBRES_PERSONA],
        # Una fila por tipo de PNJ con sus porcentajes.
        [[pnj] + [porcentaje(por_par[(pnj, p)]["gana_pnj"], por_par[(pnj, p)]["partidas"])
                  for p in NOMBRES_PERSONA]
         for pnj in NOMBRES_PNJ],
    )
    # Líneas del documento Markdown.
    texto = [
        # Título.
        f"# Experimento 3 — Opción {resultado['opcion']}: {resultado['juego']}",
        # Línea en blanco.
        "",
        # Número de partidas y punto de vista.
        f"{resultado['partidas_por_combinacion']} partidas por combinación. "
        "Victorias, empates y derrotas desde el punto de vista del PNJ.",
        # Línea en blanco.
        "",
        # Tabla detallada.
        detalle, "",
        # Título de la sección compacta.
        "## Porcentaje de victorias del PNJ", "",
        # Tabla compacta.
        resumen,
    ]
    # Une las líneas y agrega el pie con fecha, versión y parámetros.
    return "\n".join(texto) + pie_de_metadatos(meta)


# Función principal del experimento 3.
def main(argv: list[str] | None = None, carpeta: Path | None = None,
         salida: Callable[[str], None] = print) -> list[dict]:
    # LIB argparse.ArgumentParser: define los parámetros que acepta el programa.
    parser = argparse.ArgumentParser(description="Experimento 3: torneo de agentes.")
    # --opcion: solo 1 o 3; si no se da, corre ambas.
    parser.add_argument("--opcion", choices=list(OPCIONES))
    # --partidas: partidas por combinación (por defecto 1000).
    parser.add_argument("--partidas", type=int, default=PARTIDAS_POR_COMBINACION)
    # --semilla: semilla de los dados (por defecto 2026).
    # [C4] MODIFICABLE: si se requiere otra semilla por defecto, se cambia el 2026.
    parser.add_argument("--semilla", type=int, default=2026)
    # LIB argparse.parse_args: lee los argumentos reales (o los de "argv" si vienen de pruebas).
    argumentos = parser.parse_args(argv)
    # Si piden menos partidas de las del enunciado...
    if argumentos.partidas < PARTIDAS_POR_COMBINACION:
        # ...solo se avisa (no se bloquea).
        salida(f"Aviso: el enunciado pide {PARTIDAS_POR_COMBINACION} partidas por combinación.")

    # Lista de resultados de cada opción.
    resultados = []
    # Recorre la(s) opción(es) a correr.
    for codigo in opciones_a_correr(argumentos.opcion):
        # Crea el juego de esa opción.
        juego = OPCIONES[codigo]()
        # Avisa que empieza.
        salida(f"Experimento 3, opción {codigo} ({juego.nombre}):")
        # Calcula el experimento.
        resultado = experimento3(juego, codigo, argumentos.partidas, argumentos.semilla, salida)
        # Metadatos: fecha, versión del código y parámetros.
        meta = metadatos(opcion=codigo, partidas=argumentos.partidas, semilla=argumentos.semilla)
        # Texto Markdown con las tablas.
        texto = markdown(resultado, juego, meta)
        # Guarda exp3_opcionN.json y exp3_opcionN.md.
        guardar({"metadatos": meta, **resultado}, texto, f"exp3_opcion{codigo}", carpeta)
        # Muestra el texto en pantalla.
        salida(texto)
        # Guarda el resultado en la lista.
        resultados.append(resultado)
    # Devuelve todos los resultados.
    return resultados


# Solo se ejecuta si el archivo se corre directamente, no si se importa.
if __name__ == "__main__":
    # Arranca el experimento.
    main()
