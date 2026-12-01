# Experimento 3 — Opción 1: La cripta del nigromante

1000 partidas por combinación. Victorias, empates y derrotas desde el punto de vista del PNJ.

| PNJ (Nigromante) | Persona (Paladín) | Victorias del PNJ | Empates | Derrotas del PNJ | Promedio |
|---|---|---|---|---|---|
| Minimax | Azar | 706 (70.6 %) | 76 (7.6 %) | 218 (21.8 %) | +0.488 |
| Minimax | Voraz | 541 (54.1 %) | 58 (5.8 %) | 401 (40.1 %) | +0.140 |
| Voraz | Azar | 654 (65.4 %) | 77 (7.7 %) | 269 (26.9 %) | +0.385 |
| Voraz | Voraz | 530 (53.0 %) | 40 (4.0 %) | 430 (43.0 %) | +0.100 |
| Azar | Azar | 410 (41.0 %) | 90 (9.0 %) | 500 (50.0 %) | -0.090 |
| Azar | Voraz | 308 (30.8 %) | 70 (7.0 %) | 622 (62.2 %) | -0.314 |

## Porcentaje de victorias del PNJ

| PNJ \ Persona | contra Azar | contra Voraz |
|---|---|---|
| Minimax | 70.6 % | 54.1 % |
| Voraz | 65.4 % | 53.0 % |
| Azar | 41.0 % | 30.8 % |

_Generado el 2026-11-30T18:03:38 con la versión de código a23bda6+cambios (Python 3.14.6). Parámetros: opcion = 1, partidas = 1000, semilla = 2026._
