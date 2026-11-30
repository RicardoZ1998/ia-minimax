"""Experimento 1: valor del estado inicial y de cada primera acción de la persona.

Uso:
    python -m src.experimentos.exp1_valores_iniciales [--opcion 1|3] [--cache]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Callable

from ..ia.expectiminimax import Expectiminimax
from ..juego.contrato import Juego
from ..juego.opciones import OPCIONES
from .reporte import guardar, metadatos, opciones_a_correr, pie_de_metadatos, tabla_markdown


def quien_tiene_ventaja(juego: Juego, valor) -> str:
    if valor > 0:
        return f"{juego.nombre_pnj} (PNJ)"
    if valor < 0:
        return f"{juego.nombre_persona} (persona)"
    return "Nadie: el juego está equilibrado"


def experimento1(juego: Juego, codigo: str, usar_cache: bool = False) -> dict:
    decision = Expectiminimax(juego, usar_cache=usar_cache).decidir(juego.estado_inicial())
    mejores = [juego.describir_accion(a) for a, v in decision.valores if v == decision.valor]
    return {
        "opcion": codigo,
        "juego": juego.nombre,
        "valor_inicial": str(decision.valor),
        "valor_inicial_decimal": float(decision.valor),
        "ventaja": quien_tiene_ventaja(juego, decision.valor),
        "acciones": [
            {"accion": juego.describir_accion(a), "valor": str(v), "decimal": float(v)}
            for a, v in decision.valores
        ],
        "mejor_accion": juego.describir_accion(decision.accion),
        "mejores_acciones": mejores,
        "nodos": {"total": decision.nodos.total, "max": decision.nodos.max,
                  "min": decision.nodos.min, "azar": decision.nodos.azar,
                  "terminal": decision.nodos.terminal},
        "segundos": decision.segundos,
    }


def markdown(resultado: dict, juego: Juego, meta: dict) -> str:
    filas = [[f["accion"], f["valor"], f"{f['decimal']:+.4f}",
              "mejor" if f["accion"] in resultado["mejores_acciones"] else ""]
             for f in resultado["acciones"]]
    nodos = resultado["nodos"]
    texto = [
        f"# Experimento 1 — Opción {resultado['opcion']}: {resultado['juego']}",
        "",
        f"Valor del estado inicial: **{resultado['valor_inicial']}** "
        f"({resultado['valor_inicial_decimal']:+.4f}), desde el punto de vista del PNJ.",
        "",
        f"Primera acción de {juego.nombre_persona} (nodo MIN: le conviene el menor valor):",
        "",
        tabla_markdown(["Acción", "Valor exacto", "Decimal", ""], filas),
        "",
        f"- Le conviene: **{', '.join(resultado['mejores_acciones'])}**"
        + (" (empatadas; por el orden de la tabla se escoge la primera)."
           if len(resultado["mejores_acciones"]) > 1 else "."),
        f"- Ventaja: **{resultado['ventaja']}**.",
        f"- Nodos recorridos: {nodos['total']} (MAX {nodos['max']}, MIN {nodos['min']}, "
        f"AZAR {nodos['azar']}, terminales {nodos['terminal']}); tiempo {resultado['segundos']:.2f} s.",
    ]
    return "\n".join(texto) + pie_de_metadatos(meta)


def main(argv: list[str] | None = None, carpeta: Path | None = None,
         salida: Callable[[str], None] = print) -> list[dict]:
    parser = argparse.ArgumentParser(description="Experimento 1: valores iniciales.")
    parser.add_argument("--opcion", choices=list(OPCIONES))
    parser.add_argument("--cache", action="store_true",
                        help="Usa caché (mismos valores, menos nodos recorridos).")
    argumentos = parser.parse_args(argv)

    resultados = []
    for codigo in opciones_a_correr(argumentos.opcion):
        juego = OPCIONES[codigo]()
        salida(f"Experimento 1, opción {codigo} ({juego.nombre}): calculando el árbol completo...")
        resultado = experimento1(juego, codigo, argumentos.cache)
        meta = metadatos(opcion=codigo, usar_cache=argumentos.cache)
        texto = markdown(resultado, juego, meta)
        guardar({"metadatos": meta, **resultado}, texto, f"exp1_opcion{codigo}", carpeta)
        salida(texto)
        resultados.append(resultado)
    return resultados


if __name__ == "__main__":
    main()
