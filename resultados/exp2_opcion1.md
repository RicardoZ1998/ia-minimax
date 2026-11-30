# Experimento 2 — Opción 1: La cripta del nigromante

Minimax contra minimax (la persona escoge la acción de menor valor).

| Resultado | Partidas | Porcentaje |
|---|---|---|
| Gana Nigromante (+1) | 4715 | 47.1 % |
| Empate (0) | 646 | 6.5 % |
| Gana Paladín (−1) | 4639 | 46.4 % |

| Medida | Valor |
|---|---|
| Partidas | 10000 |
| Valor del estado inicial V(s0) | 27/1024 (+0.0264) |
| Promedio observado | +0.0076 |
| Desviación estándar | 0.9672 |
| Error estándar | 0.0097 |
| Intervalo de confianza 95 % | [-0.0114, +0.0266] |
| Diferencia promedio − V(s0) | -0.0188 (-1.94 errores estándar) |
| ¿V(s0) dentro del intervalo? | Sí |

## Convergencia del promedio

| Partidas jugadas | Promedio acumulado | Diferencia con V(s0) |
|---|---|---|
| 100 | +0.1500 | +0.1236 |
| 500 | -0.0060 | -0.0324 |
| 1000 | -0.0170 | -0.0434 |
| 2000 | +0.0055 | -0.0209 |
| 5000 | +0.0084 | -0.0180 |
| 10000 | +0.0076 | -0.0188 |

La serie completa (cada 100 partidas) está en `exp2_opcion1_convergencia.csv`.

_Generado el 2026-11-30T17:58:46 con la versión de código 08cdb36+cambios (Python 3.14.6). Parámetros: opcion = 1, partidas = 10000, semilla = 2026._
