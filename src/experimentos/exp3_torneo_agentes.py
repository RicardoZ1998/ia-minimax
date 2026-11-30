"""Experimento 3: tres PNJ (minimax, voraz, azar) contra dos personas (azar, voraz).

Todas las combinaciones usan la misma semilla de dados, para compararlas en
igualdad de condiciones. Los agentes al azar usan ``semilla + 1`` (persona) y
``semilla + 2`` (PNJ).

Uso:
    python -m src.experimentos.exp3_torneo_agentes [--opcion 1|3] [--partidas 1000] [--semilla 2026]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Callable

from ..ia.agentes import Agente, AgenteAzar, AgenteMinimax, AgenteVoraz
from ..juego.contrato import Juego
from ..juego.opciones import OPCIONES
from .reporte import guardar, metadatos, opciones_a_correr, pie_de_metadatos, porcentaje, tabla_markdown
from .simulador import correr_partidas, resumir

PARTIDAS_POR_COMBINACION = 1_000
NOMBRES_PNJ = ("Minimax", "Voraz", "Azar")
NOMBRES_PERSONA = ("Azar", "Voraz")


def crear_agentes(semilla: int) -> tuple[dict[str, Agente], dict[str, Agente]]:
    pnjs = {"Minimax": AgenteMinimax(usar_cache=True), "Voraz": AgenteVoraz(),
            "Azar": AgenteAzar(semilla + 2)}
    personas = {"Azar": AgenteAzar(semilla + 1), "Voraz": AgenteVoraz()}
    return pnjs, personas


def experimento3(juego: Juego, codigo: str, partidas: int, semilla: int,
                 salida: Callable[[str], None] = print) -> dict:
    combinaciones = []
    for nombre_pnj in NOMBRES_PNJ:
        for nombre_persona in NOMBRES_PERSONA:
            pnjs, personas = crear_agentes(semilla)
            salida(f"  PNJ {nombre_pnj} contra persona {nombre_persona}...")
            resultados = correr_partidas(juego, personas[nombre_persona], pnjs[nombre_pnj],
                                         partidas, semilla)
            combinaciones.append({"pnj": nombre_pnj, "persona": nombre_persona,
                                  "resumen": resumir(resultados).como_dict()})
    return {"opcion": codigo, "juego": juego.nombre, "semilla": semilla,
            "partidas_por_combinacion": partidas, "combinaciones": combinaciones}


def markdown(resultado: dict, juego: Juego, meta: dict) -> str:
    filas = []
    for c in resultado["combinaciones"]:
        r = c["resumen"]
        n = r["partidas"]
        filas.append([
            c["pnj"], c["persona"],
            f"{r['gana_pnj']} ({porcentaje(r['gana_pnj'], n)})",
            f"{r['empates']} ({porcentaje(r['empates'], n)})",
            f"{r['gana_persona']} ({porcentaje(r['gana_persona'], n)})",
            f"{r['promedio']:+.3f}",
        ])
    detalle = tabla_markdown(
        [f"PNJ ({juego.nombre_pnj})", f"Persona ({juego.nombre_persona})",
         "Victorias del PNJ", "Empates", "Derrotas del PNJ", "Promedio"],
        filas,
    )
    por_par = {(c["pnj"], c["persona"]): c["resumen"] for c in resultado["combinaciones"]}
    resumen = tabla_markdown(
        ["PNJ \\ Persona"] + [f"contra {p}" for p in NOMBRES_PERSONA],
        [[pnj] + [porcentaje(por_par[(pnj, p)]["gana_pnj"], por_par[(pnj, p)]["partidas"])
                  for p in NOMBRES_PERSONA]
         for pnj in NOMBRES_PNJ],
    )
    texto = [
        f"# Experimento 3 — Opción {resultado['opcion']}: {resultado['juego']}",
        "",
        f"{resultado['partidas_por_combinacion']} partidas por combinación. "
        "Victorias, empates y derrotas desde el punto de vista del PNJ.",
        "",
        detalle, "",
        "## Porcentaje de victorias del PNJ", "",
        resumen,
    ]
    return "\n".join(texto) + pie_de_metadatos(meta)


def main(argv: list[str] | None = None, carpeta: Path | None = None,
         salida: Callable[[str], None] = print) -> list[dict]:
    parser = argparse.ArgumentParser(description="Experimento 3: torneo de agentes.")
    parser.add_argument("--opcion", choices=list(OPCIONES))
    parser.add_argument("--partidas", type=int, default=PARTIDAS_POR_COMBINACION)
    parser.add_argument("--semilla", type=int, default=2026)
    argumentos = parser.parse_args(argv)
    if argumentos.partidas < PARTIDAS_POR_COMBINACION:
        salida(f"Aviso: el enunciado pide {PARTIDAS_POR_COMBINACION} partidas por combinación.")

    resultados = []
    for codigo in opciones_a_correr(argumentos.opcion):
        juego = OPCIONES[codigo]()
        salida(f"Experimento 3, opción {codigo} ({juego.nombre}):")
        resultado = experimento3(juego, codigo, argumentos.partidas, argumentos.semilla, salida)
        meta = metadatos(opcion=codigo, partidas=argumentos.partidas, semilla=argumentos.semilla)
        texto = markdown(resultado, juego, meta)
        guardar({"metadatos": meta, **resultado}, texto, f"exp3_opcion{codigo}", carpeta)
        salida(texto)
        resultados.append(resultado)
    return resultados


if __name__ == "__main__":
    main()
