# Decisiones de interpretación de reglas

Opciones implementadas: **Opción 1 (La cripta del nigromante)** y **Opción 3 (La guarida del dragón)**.

Cada decisión tiene una prueba automática en `tests/test_opcion1_cripta.py` o `tests/test_opcion3_guarida.py`. Las marcadas como «por confirmar» conviene validarlas con el profesor.

## Comunes

- El estado guarda el turno (1 a 6). Al terminar el turno 6 vale 7 y la partida es terminal.
- Turnos impares juega la persona (nodo MIN); turnos pares, el PNJ (nodo MAX).
- Cada opción devuelve un resultado por cara del dado (para mostrar en consola qué salió); la IA recibe esos resultados ya agrupados por estado.

## Opción 1: La cripta del nigromante

| Situación | Decisión | Estado |
|---|---|---|
| Maldición o Golpe sagrado fallan contra un rival con escudo | El escudo **no** se gasta: no se recibió daño. | Por confirmar |
| Rayo o Espada contra escudo | El daño se reduce en 3 (mínimo 0) y el escudo se gasta aunque el daño final sea 0. | Según enunciado |
| Drenar vida contra un paladín con escudo | El nigromante cura el daño **real** después del escudo (PV que efectivamente perdió el paladín). | Por confirmar |
| Curación por encima del máximo | Poción y Drenar vida no superan 12 PV (paladín) ni 11 PV (nigromante). | Según enunciado |
| Poción con PV completos | Es legal (la única condición es usarla una vez). | Por confirmar |
| Orden de acciones (desempate) | Paladín: Espada, Golpe sagrado, Escudo, Poción. Nigromante: Rayo, Maldición, Escudo, Drenar vida. | Según tablas |

## Opción 3: La guarida del dragón

### Mapa

| Sala | Conecta con | Tesoro |
|---|---|---|
| 1 | 2, 3 | 0 |
| 2 | 1, 4 | 2 |
| 3 | 1, 4 | 1 |
| 4 | 2, 3, 5 | 1 |
| 5 | 4 | 1 |

El pícaro empieza en la sala 1 (sin tesoro) y el guardián en la sala 3. Hay 5 puntos de tesoro en total; el pícaro necesita 3 o más.

### Salas «exactamente a 2 pasos» (acción Correr)

Se toma la distancia más corta en el mapa (por confirmar):

| Desde | A 2 pasos |
|---|---|
| 1 | 4 |
| 2 | 3, 5 |
| 3 | 2, 5 |
| 4 | 1 |
| 5 | 2, 3 |

### Decisiones

| Situación | Decisión | Estado |
|---|---|---|
| Entrar a la sala del guardián | Es legal para el pícaro (Caminar o Correr); el guardián puede patrullar a la sala del pícaro. | Por confirmar |
| Esconderse estando ya escondido | Es legal y sigue escondido. | Por confirmar |
| Moverse (Caminar o Correr) | Deja de estar escondido. | Según enunciado |
| Atrapar o Lanzar red fallidos | No cambian nada (el pícaro sigue visible o escondido como estaba). | Por confirmar |
| Llegar a 3 puntos de tesoro antes del turno 6 | No gana de inmediato; debe llegar al final sin ser capturado ni despertar al dragón. | Según enunciado |
| Orden de acciones (desempate) | Pícaro: Caminar, Correr, Esconderse. Guardián: Patrullar, Atrapar, Lanzar red, Esperar. Dentro de una acción con destino, por número de sala. | Según tablas |

## Agente voraz (experimento 3)

El voraz «solo mira el efecto inmediato de su acción». Para cada acción calcula el valor esperado exacto sobre las ramas del dado (sin simular) y escoge el mayor; ante empate, la primera de la tabla. No mira la respuesta del rival.

- Si una rama termina la partida, vale +1000 si gana quien jugó, −1000 si pierde y 0 si empata.
- Si no, vale el efecto inmediato definido en cada opción (`efecto_inmediato`):

| Opción | Quién | Efecto inmediato |
|---|---|---|
| 1 | Ambos | Cuánto mejora la diferencia de PV a su favor; un escudo activo cuenta como 3 PV. Drenar vida suma el daño y la curación. |
| 3 | Pícaro | Puntos de tesoro ganados menos ruido hecho. |
| 3 | Guardián | Cuánto se acerca al pícaro (salas de distancia que se reducen). |

El motor Expectiminimax no usa esta puntuación; una prueba de arquitectura lo verifica.
