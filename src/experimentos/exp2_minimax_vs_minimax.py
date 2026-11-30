"""Experimento 2: minimax contra minimax; el promedio debe acercarse al valor inicial.

La persona también usa minimax: escoge la acción de menor valor.

Uso:
    python -m src.experimentos.exp2_minimax_vs_minimax [--opcion 1|3] [--partidas 10000] [--semilla 2026]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Callable

from ..ia.agentes import AgenteMinimax
from ..ia.expectiminimax import Expectiminimax
from ..juego.contrato import Juego
from ..juego.opciones import OPCIONES
from .reporte import (
    CARPETA_RESULTADOS,
    guardar,
    metadatos,
    opciones_a_correr,
    pie_de_metadatos,
    porcentaje,
    tabla_markdown,
)
from .simulador import correr_partidas, promedios_acumulados, resumir

PARTIDAS_MINIMAS = 10_000
CORTES_DE_CONVERGENCIA = (100, 500, 1_000, 2_000, 5_000, 10_000, 20_000, 50_000)


def experimento2(juego: Juego, codigo: str, partidas: int, semilla: int,
                 salida: Callable[[str], None] = print) -> dict:
    valor_inicial = Expectiminimax(juego, usar_cache=True).valor(juego.estado_inicial())
    agente = AgenteMinimax(usar_cache=True)
    resultados = correr_partidas(
        juego, agente, agente, partidas, semilla,
        lambda hechas, total: salida(f"  {hechas}/{total} partidas"),
    )
    resumen = resumir(resultados)
    diferencia = resumen.promedio - float(valor_inicial)
    acumulados = promedios_acumulados(resultados, cada=100)
    return {
        "opcion": codigo,
        "juego": juego.nombre,
        "semilla": semilla,
        "valor_inicial": str(valor_inicial),
        "valor_inicial_decimal": float(valor_inicial),
        "resumen": resumen.como_dict(),
        "diferencia": diferencia,
        "diferencia_en_errores_estandar": (diferencia / resumen.error_estandar
                                           if resumen.error_estandar else 0.0),
        "valor_dentro_del_ic95": resumen.ic95_inferior <= float(valor_inicial) <= resumen.ic95_superior,
        "convergencia": [{"partidas": k, "promedio": p} for k, p in acumulados],
    }


def markdown(resultado: dict, juego: Juego, meta: dict) -> str:
    r = resultado["resumen"]
    n = r["partidas"]
    conteos = tabla_markdown(
        ["Resultado", "Partidas", "Porcentaje"],
        [[f"Gana {juego.nombre_pnj} (+1)", r["gana_pnj"], porcentaje(r["gana_pnj"], n)],
         ["Empate (0)", r["empates"], porcentaje(r["empates"], n)],
         [f"Gana {juego.nombre_persona} (−1)", r["gana_persona"], porcentaje(r["gana_persona"], n)]],
    )
    estadisticas = tabla_markdown(
        ["Medida", "Valor"],
        [["Partidas", n],
         ["Valor del estado inicial V(s0)",
          f"{resultado['valor_inicial']} ({resultado['valor_inicial_decimal']:+.4f})"],
         ["Promedio observado", f"{r['promedio']:+.4f}"],
         ["Desviación estándar", f"{r['desviacion']:.4f}"],
         ["Error estándar", f"{r['error_estandar']:.4f}"],
         ["Intervalo de confianza 95 %", f"[{r['ic95_inferior']:+.4f}, {r['ic95_superior']:+.4f}]"],
         ["Diferencia promedio − V(s0)",
          f"{resultado['diferencia']:+.4f} ({resultado['diferencia_en_errores_estandar']:+.2f} errores estándar)"],
         ["¿V(s0) dentro del intervalo?", "Sí" if resultado["valor_dentro_del_ic95"] else "No"]],
    )
    por_partidas = {p["partidas"]: p["promedio"] for p in resultado["convergencia"]}
    cortes = [k for k in CORTES_DE_CONVERGENCIA if k in por_partidas]
    if n not in cortes:
        cortes.append(n)
    convergencia = tabla_markdown(
        ["Partidas jugadas", "Promedio acumulado", "Diferencia con V(s0)"],
        [[k, f"{por_partidas[k]:+.4f}", f"{por_partidas[k] - resultado['valor_inicial_decimal']:+.4f}"]
         for k in cortes],
    )
    texto = [
        f"# Experimento 2 — Opción {resultado['opcion']}: {resultado['juego']}",
        "",
        "Minimax contra minimax (la persona escoge la acción de menor valor).",
        "",
        conteos, "", estadisticas, "",
        "## Convergencia del promedio", "",
        convergencia, "",
        f"La serie completa (cada 100 partidas) está en `exp2_opcion{resultado['opcion']}_convergencia.csv`.",
    ]
    return "\n".join(texto) + pie_de_metadatos(meta)


def guardar_convergencia(resultado: dict, carpeta: Path | None) -> Path:
    ruta = Path(carpeta or CARPETA_RESULTADOS) / f"exp2_opcion{resultado['opcion']}_convergencia.csv"
    lineas = ["partidas,promedio_acumulado,valor_inicial"]
    lineas += [f"{p['partidas']},{p['promedio']:.6f},{resultado['valor_inicial_decimal']:.6f}"
               for p in resultado["convergencia"]]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta


def main(argv: list[str] | None = None, carpeta: Path | None = None,
         salida: Callable[[str], None] = print) -> list[dict]:
    parser = argparse.ArgumentParser(description="Experimento 2: minimax contra minimax.")
    parser.add_argument("--opcion", choices=list(OPCIONES))
    parser.add_argument("--partidas", type=int, default=PARTIDAS_MINIMAS)
    parser.add_argument("--semilla", type=int, default=2026)
    argumentos = parser.parse_args(argv)
    if argumentos.partidas < PARTIDAS_MINIMAS:
        salida(f"Aviso: el enunciado pide al menos {PARTIDAS_MINIMAS} partidas.")

    resultados = []
    for codigo in opciones_a_correr(argumentos.opcion):
        juego = OPCIONES[codigo]()
        salida(f"Experimento 2, opción {codigo} ({juego.nombre}): {argumentos.partidas} partidas...")
        resultado = experimento2(juego, codigo, argumentos.partidas, argumentos.semilla, salida)
        meta = metadatos(opcion=codigo, partidas=argumentos.partidas, semilla=argumentos.semilla)
        texto = markdown(resultado, juego, meta)
        guardar({"metadatos": meta, **resultado}, texto, f"exp2_opcion{codigo}", carpeta)
        guardar_convergencia(resultado, carpeta)
        salida(texto)
        resultados.append(resultado)
    return resultados


if __name__ == "__main__":
    main()
