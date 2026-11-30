# Juego de rol con Minimax con decisiones aleatorias (Expectiminimax)

Proyecto de Introducción a la Inteligencia Artificial — Universidad del Valle — Grupo 51.

Opciones implementadas: `[OPCIÓN A]` y `[OPCIÓN B]` (por definir).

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

## Pruebas

Desde la raíz del proyecto:

```
python -m unittest discover -s tests -t .
```

o, si tiene `pytest` instalado:

```
python -m pytest
```
