# Juego de rol con Minimax con decisiones aleatorias (Expectiminimax)

Proyecto de Introducción a la Inteligencia Artificial — Universidad del Valle — Grupo 51.

Opciones implementadas: **Opción 1 (La cripta del nigromante)** y **Opción 3 (La guarida del dragón)**.
Las interpretaciones de reglas están en `informe/decisiones_de_reglas.md`.

## Requisitos

- Python 3.10 o superior (probado con 3.14).
- Solo librería estándar. `pytest` es opcional.

## Estructura

```
src/
  juego/         Lógica del juego: contrato común, dados exactos y una opción por archivo
  ia/            Motor Expectiminimax y agentes (solo usa el contrato del juego)
  consola/       Interfaz de consola
  experimentos/  Experimentos 1, 2 y 3
tests/           Pruebas automáticas
resultados/      Salidas de los experimentos y registros de partidas
informe/         Informe escrito y decisiones de reglas
```

## Jugar

Desde la raíz del proyecto:

```
python -m src.consola.main
```

Parámetros opcionales:

| Parámetro | Efecto |
|---|---|
| `--opcion 1` o `--opcion 3` | Salta el menú y juega esa opción. |
| `--semilla N` | Fija la semilla de los dados. Con la misma semilla y las mismas jugadas se repite la partida exacta. Si no se da, se genera una y se muestra en pantalla. |
| `--cache` | Usa caché de estados en el PNJ: es más rápido, pero los nodos recorridos que se muestran son menos porque no se recalculan estados repetidos. Sin este parámetro se recorre el árbol completo. |

Ejemplo: `python -m src.consola.main --opcion 1 --semilla 2026`

En cada turno se muestra el estado, la acción elegida y el resultado del dado. En los turnos del PNJ se muestra además el valor exacto de cada acción, la acción elegida, los nodos recorridos (por tipo) y el tiempo. Cada partida se guarda en `resultados/partidas/` como JSON.

## Pruebas

Desde la raíz del proyecto:

```
python -m unittest discover -s tests -t .
```

o, si tiene `pytest` instalado:

```
python -m pytest
```
