# Experimento 2 — Opción 3: La guarida del dragón

Minimax contra minimax (la persona escoge la acción de menor valor).

| Resultado | Partidas | Porcentaje |
|---|---|---|
| Gana Guardián (+1) | 5233 | 52.3 % |
| Empate (0) | 0 | 0.0 % |
| Gana Pícaro (−1) | 4767 | 47.7 % |

| Medida | Valor |
|---|---|
| Partidas | 10000 |
| Valor del estado inicial V(s0) | 1/18 (+0.0556) |
| Promedio observado | +0.0466 |
| Desviación estándar | 0.9990 |
| Error estándar | 0.0100 |
| Intervalo de confianza 95 % | [+0.0270, +0.0662] |
| Diferencia promedio − V(s0) | -0.0090 (-0.90 errores estándar) |
| ¿V(s0) dentro del intervalo? | Sí |

## Convergencia del promedio

| Partidas jugadas | Promedio acumulado | Diferencia con V(s0) |
|---|---|---|
| 100 | +0.1600 | +0.1044 |
| 500 | +0.0440 | -0.0116 |
| 1000 | +0.0140 | -0.0416 |
| 2000 | +0.0300 | -0.0256 |
| 5000 | +0.0360 | -0.0196 |
| 10000 | +0.0466 | -0.0090 |

La serie completa (cada 100 partidas) está en `exp2_opcion3_convergencia.csv`.

_Generado el 2026-11-30T17:59:01 con la versión de código 08cdb36+cambios (Python 3.14.6). Parámetros: opcion = 3, partidas = 10000, semilla = 2026._
