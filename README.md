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
herramientas/    Utilidades fuera del juego (exportar el informe a PDF)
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

## Experimentos

Correr los tres experimentos para ambas opciones (unos 70 segundos):

```
python -m src.experimentos.correr_todos
```

O cada uno por separado (todos aceptan `--opcion 1` o `--opcion 3`; sin ese parámetro corren ambas):

| Experimento | Comando | Parámetros |
|---|---|---|
| 1. Valor del estado inicial y de cada primera acción de la persona | `python -m src.experimentos.exp1_valores_iniciales` | `--cache` (mismos valores, menos nodos) |
| 2. Minimax contra minimax | `python -m src.experimentos.exp2_minimax_vs_minimax` | `--partidas 10000`, `--semilla 2026` |
| 3. PNJ minimax, voraz y azar contra persona azar y voraz | `python -m src.experimentos.exp3_torneo_agentes` | `--partidas 1000`, `--semilla 2026` |

Cada experimento guarda en `resultados/` un `.json` con todos los datos y un `.md` con las tablas listas para el informe, ambos con la fecha, la semilla y el commit del código. El experimento 2 guarda además `exp2_opcionN_convergencia.csv` (promedio acumulado cada 100 partidas) para graficar.

Con la misma semilla y la misma versión del código se obtienen exactamente los mismos números.

## Documentación

| Documento | Contenido |
|---|---|
| `informe/INFORME.md` y `informe/INFORME.pdf` | Informe del proyecto. |
| `informe/decisiones_de_reglas.md` | Interpretaciones de reglas y puntuación del agente voraz. |
| `informe/REVISION_RUBRICA.md` | Revisión de cada requisito del enunciado con su evidencia. |
| `informe/GUIA_SUSTENTACION.md` | Partida de demostración, mapa del código y preguntas probables. |
| `PLAN_DE_DESARROLLO.md` | Plan por fases (tablero Kanban). |

Para volver a generar el PDF del informe (opcional; requiere Edge o Chrome):

```
python -m pip install markdown
python herramientas/exportar_pdf.py
```

## Pruebas

Desde la raíz del proyecto:

```
python -m unittest discover -s tests -t .
```

o, si tiene `pytest` instalado:

```
python -m pytest
```
