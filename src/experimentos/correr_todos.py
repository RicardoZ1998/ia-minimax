"""Corre los tres experimentos para todas las opciones con los parámetros del enunciado.

Uso:
    python -m src.experimentos.correr_todos [--semilla 2026]
"""

from __future__ import annotations

import argparse
import time

from . import exp1_valores_iniciales, exp2_minimax_vs_minimax, exp3_torneo_agentes


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Corre los experimentos 1, 2 y 3.")
    parser.add_argument("--semilla", type=int, default=2026)
    argumentos = parser.parse_args(argv)
    semilla = ["--semilla", str(argumentos.semilla)]

    inicio = time.perf_counter()
    exp1_valores_iniciales.main([])
    exp2_minimax_vs_minimax.main(semilla)
    exp3_torneo_agentes.main(semilla)
    print(f"\nExperimentos terminados en {time.perf_counter() - inicio:.1f} s. "
          "Resultados en la carpeta resultados/.")


if __name__ == "__main__":
    main()
