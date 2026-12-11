"""Corre los tres experimentos para todas las opciones con los parámetros del enunciado.

Uso:
    python -m src.experimentos.correr_todos [--semilla 2026]
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB argparse: lee los parámetros de la línea de comandos (--semilla).
import argparse
# LIB time: aquí se usa time.perf_counter para medir el tiempo total de los experimentos.
import time

# Importa los tres módulos de experimentos para poder llamar a su función main.
from . import exp1_valores_iniciales, exp2_minimax_vs_minimax, exp3_torneo_agentes


# Función principal: corre los tres experimentos seguidos.
def main(argv: list[str] | None = None) -> None:
    # LIB argparse.ArgumentParser: define los parámetros que acepta el programa.
    parser = argparse.ArgumentParser(description="Corre los experimentos 1, 2 y 3.")
    # --semilla: semilla de los dados, por defecto 2026.
    # [C1] MODIFICABLE: si se requiere otra semilla por defecto, se cambia el 2026.
    parser.add_argument("--semilla", type=int, default=2026)
    # LIB argparse.parse_args: lee los argumentos reales (o los de "argv" si vienen de pruebas).
    argumentos = parser.parse_args(argv)
    # Lista de argumentos ["--semilla", "2026"] que se pasa a los experimentos 2 y 3.
    semilla = ["--semilla", str(argumentos.semilla)]

    # LIB time.perf_counter: marca el instante de inicio.
    inicio = time.perf_counter()
    # Corre el experimento 1 (no necesita semilla: no usa dados reales).
    exp1_valores_iniciales.main([])
    # Corre el experimento 2 (minimax contra minimax) con la semilla.
    exp2_minimax_vs_minimax.main(semilla)
    # Corre el experimento 3 (torneo de agentes) con la semilla.
    exp3_torneo_agentes.main(semilla)
    # Muestra el tiempo total y dónde quedaron los resultados.
    print(f"\nExperimentos terminados en {time.perf_counter() - inicio:.1f} s. "
          "Resultados en la carpeta resultados/.")


# Solo se ejecuta si el archivo se corre directamente, no si se importa.
if __name__ == "__main__":
    # Arranca los experimentos.
    main()
