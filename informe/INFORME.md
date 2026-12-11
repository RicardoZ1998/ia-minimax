# Juego de rol con minimax con decisiones aleatorias

**Universidad del Valle — Escuela de Ingeniería de Sistemas y Computación**
**Introducción a la Inteligencia Artificial — Grupo 51**

| | |
|---|---|
| Integrantes | Juan Eduardo Calderon Jaramillo, Jesus David Lopez Diaz, Ricardo Zuluaga Pulgarin
| Fecha de entrega | 12 de diciembre de 2026 |
| Lenguaje | Python 3.10 o superior (probado con 3.14), solo librería estándar |
| Opciones implementadas | Opción 1: La cripta del nigromante · Opción 3: La guarida del dragón |

---

## 1. Opciones elegidas

El enunciado pide implementar dos de las tres opciones. Elegimos la **Opción 1 (La cripta del nigromante)** y la **Opción 3 (La guarida del dragón)** por estas razones:

- **La Opción 1 trae un caso resuelto en el enunciado** (sección 3.1), que usamos como prueba automática del motor: debe dar Rayo = −1/4, Maldición = 0, Escudo = −1 y Drenar vida = +1/2.
- **La Opción 1 es la única con empates**, lo que hace que el experimento 3 (victorias, empates y derrotas) sea más informativo.
- **La Opción 3 tiene un espacio de estados pequeño** (5 salas) y probabilidades variadas (1/3, 1/2, 2/3, 1/6), que dependen de si el pícaro está escondido.
- **Son dos juegos muy distintos** (un duelo y una partida de sigilo), lo que permite comparar cómo se comporta el mismo algoritmo en ambos.

## 2. Arquitectura del código

El código está separado en cuatro módulos. Una prueba automática (`tests/test_arquitectura.py`) revisa los `import` de cada archivo y falla si se rompe esta separación.

| Módulo | Carpeta | Responsabilidad | Puede usar |
|---|---|---|---|
| Lógica del juego | `src/juego/` | Contrato común (`contrato.py`), dados exactos (`dados.py`) y una opción por archivo | Solo la librería estándar |
| Motor de IA | `src/ia/` | Expectiminimax (`expectiminimax.py`) y agentes minimax, voraz y al azar (`agentes.py`) | Solo el contrato del juego |
| Interfaz de consola | `src/consola/` | Partida de una persona contra el PNJ | Juego e IA |
| Experimentos | `src/experimentos/` | Simulador y experimentos 1, 2 y 3 | Juego e IA |

El **contrato** (`src/juego/contrato.py`) es lo único que el motor conoce de un juego:

| Función | Qué devuelve |
|---|---|
| `estado_inicial()` | Estado de inicio. |
| `jugador_actual(estado)` | Persona (nodo MIN) o PNJ (nodo MAX). |
| `acciones_legales(estado)` | Acciones legales en el orden de las tablas del enunciado (regla de desempate). |
| `ramas(estado, accion)` | Lista de `(probabilidad exacta, estado siguiente)`, con los estados iguales ya agrupados. |
| `es_terminal(estado)` y `utilidad(estado)` | Si la partida terminó, y +1 / 0 / −1 desde el punto de vista del PNJ. |

Restricciones del enunciado y cómo se cumplen:

| Restricción | Cómo se cumple |
|---|---|
| No usar librerías que resuelvan juegos | Solo librería estándar; la prueba de arquitectura rechaza cualquier librería externa. |
| Probabilidades exactas, sin estimarlas lanzando dados | Todas las probabilidades son `fractions.Fraction`. El motor no puede importar `random` ni llamar a las funciones que tiran el dado (verificado por la prueba de arquitectura). |
| Sin corte por profundidad ni función de evaluación | El motor no tiene parámetro de profundidad y no puede llamar a `efecto_inmediato` (la puntuación del agente voraz); ambas cosas están verificadas por pruebas. |
| Lógica, IA e interfaz separadas | Cuatro paquetes con reglas de dependencia verificadas automáticamente. |

## 3. El algoritmo: minimax con decisiones aleatorias

El motor (`src/ia/expectiminimax.py`) aplica la fórmula del enunciado desde el estado actual hasta el final de la partida:

```
V(s) = utilidad(s)                          si la partida terminó
V(s) = max_a [ suma_r P(r) · V(s') ]        si juega el PNJ   (nodo MAX)
V(s) = min_a [ suma_r P(r) · V(s') ]        si juega la persona (nodo MIN)
```

- Cada acción genera un **nodo de AZAR** cuyo valor es la suma de los valores de sus ramas multiplicados por su probabilidad. Las acciones sin dado tienen un nodo de azar con una sola rama de probabilidad 1.
- Los resultados del dado que dejan el mismo estado se **agrupan** sumando sus probabilidades (por ejemplo, «sale 4, 5 o 6» es una sola rama de 1/2).
- **Desempate:** si dos acciones tienen el mismo valor, se escoge la primera en el orden de las tablas del enunciado.
- **Conteo de nodos:** se cuentan todos los nodos visitados: MAX, MIN, AZAR y terminales (hojas).
- La partida dura como máximo 6 turnos, así que el árbol se recorre completo: desde el estado inicial de la cripta son 634 631 nodos (11,8 s) y desde el de la guarida, 37 617 nodos (0,7 s).

**Caché para los experimentos.** El experimento 2 exige al menos 10 000 partidas, con una búsqueda completa en cada turno. Para que sea viable, el motor tiene un modo opcional que guarda el valor exacto de cada estado ya calculado. **No es poda ni heurística**: el valor de un estado no depende del camino por el que se llegó a él, así que reutilizarlo da exactamente el mismo número. Una prueba compara ambos modos en todos los estados alcanzables y obtiene valores idénticos. La consola, por defecto, **no** usa caché, para mostrar los nodos reales del árbol completo.

## 4. Opción 1: La cripta del nigromante

### 4.1 Representación del estado

| Campo | Tipo | Valores | Significado |
|---|---|---|---|
| `turno` | entero | 1 a 7 | Turno que se va a jugar; 7 significa que ya se jugaron los 6. Impar: juega el paladín; par: el nigromante. |
| `pv_paladin` | entero | 0 a 12 | Puntos de vida del paladín. |
| `pv_nigromante` | entero | 0 a 11 | Puntos de vida del nigromante. |
| `escudo_paladin` | booleano | | Escudo activo del paladín. |
| `escudo_nigromante` | booleano | | Escudo activo del nigromante. |
| `pocion_usada` | booleano | | La poción solo se puede usar una vez. |
| `drenar_usado` | booleano | | Drenar vida solo se puede usar una vez. |

Estado inicial: `turno = 1`, paladín 12 PV, nigromante 11 PV, sin escudos, poción y drenar disponibles.

El turno es necesario porque la partida termina al completar 6 turnos; los campos de un solo uso son necesarios porque cambian qué acciones son legales. Con estos siete campos se puede reconstruir cualquier situación, y hay 4 114 estados alcanzables.

### 4.2 Nodos de azar y sus probabilidades

| Acción | Dado | Ramas (antes de agrupar) | Probabilidad |
|---|---|---|---|
| Espada / Rayo | d4 | Daño 1, 2, 3 o 4 | 1/4 cada una |
| Golpe sagrado / Maldición | d6: 4 o más | 6 de daño / nada | 1/2 y 1/2 |
| Escudo | sin dado | Escudo activo | 1 |
| Poción | d4 + 2 | Cura 3, 4, 5 o 6 (máximo 12 PV) | 1/4 cada una |
| Drenar vida | d4 | Daño 1 a 4 y cura lo mismo (máximo 11 PV) | 1/4 cada una |

Casos en que se agrupan ramas:

- **Contra un escudo:** Espada o Rayo con d4 = 1, 2 o 3 hacen 0 de daño y dejan el mismo estado, que queda como una rama de 3/4; d4 = 4 hace 1 de daño (1/4).
- **Poción con pocos PV perdidos:** con 10 PV, las cuatro curaciones dejan al paladín en 12, así que queda una sola rama de probabilidad 1.
- **Drenar vida con el nigromante casi lleno:** con 10 PV, toda curación lo deja en 11.

### 4.3 Decisiones de interpretación

Están en `informe/decisiones_de_reglas.md` y cada una tiene su prueba. Las más importantes: una Maldición o Golpe sagrado fallido **no gasta** el escudo (no se recibió daño); Drenar vida cura el daño **real** después del escudo; la Poción es legal aunque el paladín tenga los PV completos.

## 5. Opción 3: La guarida del dragón

### 5.1 Mapa

| Sala | Conecta con | Tesoro | Salas a 2 pasos (Correr) |
|---|---|---|---|
| 1 | 2, 3 | 0 | 4 |
| 2 | 1, 4 | 2 | 3, 5 |
| 3 | 1, 4 | 1 | 2, 5 |
| 4 | 2, 3, 5 | 1 | 1 |
| 5 | 4 | 1 | 2, 3 |

«A exactamente 2 pasos» se interpreta como distancia más corta igual a 2.

### 5.2 Representación del estado

| Campo | Tipo | Valores | Significado |
|---|---|---|---|
| `turno` | entero | 1 a 7 | Igual que en la Opción 1. |
| `sala_picaro` | entero | 1 a 5 | Sala del pícaro. |
| `sala_guardian` | entero | 1 a 5 | Sala del guardián. |
| `ruido` | entero | 0 a 3 | Con 3 despierta el dragón. |
| `tesoros_recogidos` | conjunto | subconjunto de {2, 3, 4, 5} | Salas cuyo tesoro ya se recogió (cada tesoro se recoge una vez). Los puntos son la suma de sus valores. |
| `escondido` | booleano | | El pícaro está escondido hasta que vuelva a moverse. |
| `capturado` | booleano | | El guardián atrapó al pícaro. |

Estado inicial: `turno = 1`, pícaro en la sala 1, guardián en la sala 3, ruido 0, sin tesoros, visible. Hay 1 901 estados alcanzables.

### 5.3 Nodos de azar y sus probabilidades

| Acción | Dado | Ramas | Probabilidad |
|---|---|---|---|
| Caminar | d6: 1 o 2 | El ruido sube 1 / no sube | 1/3 y 2/3 |
| Correr | sin dado | El ruido sube 1 | 1 |
| Esconderse, Patrullar, Esperar | sin dado | | 1 |
| Atrapar (pícaro visible) | d6: 3 o más | Captura / falla | 2/3 y 1/3 |
| Atrapar (pícaro escondido) | d6: 5 o más | Captura / falla | 1/3 y 2/3 |
| Lanzar red (pícaro visible) | d6: 4 o más | Captura / falla | 1/2 y 1/2 |
| Lanzar red (pícaro escondido) | d6: solo 6 | Captura / falla | 1/6 y 5/6 |

En esta opción, las seis caras del d6 siempre se agrupan en dos ramas.

## 6. Árbol de los dos últimos turnos de una partida real

Para cada opción se jugó una partida real en la consola, que quedó guardada en `resultados/partidas/`. Se tomó el estado al inicio del turno 5 y se calculó a mano el árbol completo de los turnos 5 (MIN, la persona) y 6 (MAX, el PNJ). Los valores del cálculo manual coinciden exactamente con los que mostró el programa. La prueba `tests/test_informe.py` vuelve a jugar ambas partidas desde sus registros y comprueba cada valor.

### 6.1 Opción 1 — partida con semilla 5

Para repetirla: `python -m src.consola.main --opcion 1 --semilla 5`, jugando Poción, Golpe sagrado y Escudo.

| Turno | Quién | Acción | Dado | Resultado |
|---|---|---|---|---|
| 1 | Paladín | Poción | d4 = 3 | Sigue en 12 PV (ya estaba lleno) |
| 2 | Nigromante | Rayo (valor 67/128) | d4 = 3 | Paladín 9 PV |
| 3 | Paladín | Golpe sagrado | d6 = 6 | Nigromante 5 PV |
| 4 | Nigromante | Drenar vida (valor 1/4) | d4 = 1 | Paladín 8, nigromante 6 |
| 5 | Paladín | Escudo | sin dado | Paladín con escudo |
| 6 | Nigromante | Maldición (valor 0) | d6 = 2 | Falla: el paladín gana 8 contra 6 |

**Estado al inicio del turno 5:** paladín 8 PV, nigromante 6 PV, sin escudos, poción y Drenar vida ya usados. El nigromante solo puede usar Rayo, Maldición y Escudo. En el turno 6, después de la acción gana quien tenga más PV.

```
MIN (paladín, turno 5)                                            = -3/8  -> Golpe sagrado
|
|-- Espada: AZAR d4 (1/4 cada una): nigromante queda en 5, 4, 3 o 2
|   |-- N = 5: MAX (nigromante, turno 6)
|   |   |-- Rayo       AZAR d4: paladín 7, 6, 5, 4 contra 5
|   |   |              valores: -1 -1 0 +1                       --> -1/4
|   |   |-- Maldición  AZAR d6 4+: paladín 2 (+1) | si no: 8 (-1) --> 0
|   |   +-- Escudo     8 contra 5                                 --> -1
|   |   MAX = 0 (Maldición)
|   |-- N = 4: Rayo: 7,6,5,4 contra 4 = -1 -1 -1 0 --> -3/4 | Maldición --> 0 | Escudo --> -1
|   |   MAX = 0 (Maldición)
|   |-- N = 3: Rayo: todas -1 --> -1 | Maldición: 2 contra 3 (+1), 8 contra 3 (-1) --> 0 | Escudo --> -1
|   |   MAX = 0 (Maldición)
|   +-- N = 2: Rayo --> -1 | Maldición: 2 contra 2 (0), 8 contra 2 (-1) --> -1/2 | Escudo --> -1
|       MAX = -1/2 (Maldición)
|   Espada = 1/4·0 + 1/4·0 + 1/4·0 + 1/4·(-1/2)                   = -1/8
|
|-- Golpe sagrado: AZAR d6 4+
|   |-- (1/2) nigromante 0 PV: gana el paladín (hoja)              --> -1
|   +-- (1/2) nigromante 6 PV: MAX (nigromante, turno 6)
|       |-- Rayo       AZAR d4: paladín 7, 6, 5, 4 contra 6
|       |              valores: -1 0 +1 +1                       --> +1/4
|       |-- Maldición  AZAR d6 4+: paladín 2 (+1) | si no: 8 (-1) --> 0
|       +-- Escudo     8 contra 6                                 --> -1
|       MAX = +1/4 (Rayo)
|   Golpe sagrado = 1/2·(-1) + 1/2·(+1/4)                         = -3/8
|
+-- Escudo: sin dado (probabilidad 1): paladín con escudo, MAX (nigromante, turno 6)
    |-- Rayo       el escudo resta 3: d4 = 1, 2, 3 -> 0 de daño (3/4), paladín 8
    |              d4 = 4 -> 1 de daño (1/4), paladín 7; ambos ganan al nigromante (6) --> -1
    |-- Maldición  AZAR d6 4+: 6 - 3 = 3 de daño, paladín 5 contra 6 (+1)
    |              si no: el escudo sigue, 8 contra 6 (-1)       --> 0
    +-- Escudo     8 contra 6                                     --> -1
    MAX = 0 (Maldición)
    Escudo = 0

Valor del nodo MIN = min(-1/8, -3/8, 0) = -3/8. Lo mejor para el paladín era Golpe sagrado.
```

El árbol tiene 1 nodo MIN, 6 nodos MAX y 41 hojas, lo mismo que cuenta el programa.

**Qué pasó en la partida.** El paladín jugó Escudo (valor 0) en lugar de Golpe sagrado (−3/8), que era su mejor jugada. En el turno 6 el programa mostró `Rayo −1, Maldición 0, Escudo −1` y escogió Maldición, igual que en el cálculo a mano.

**Explicación de la decisión del PNJ.** Contra un paladín con escudo, Rayo nunca alcanza: hace como máximo 1 de daño y el paladín sigue arriba, así que pierde con seguridad. La Maldición, en cambio, hace 6 − 3 = 3 de daño si acierta, y eso deja al paladín en 5 contra 6: es la única acción con alguna posibilidad de ganar. El dado salió 2, la Maldición falló y el paladín ganó 8 contra 6.

### 6.2 Opción 3 — partida con semilla 0

Para repetirla: `python -m src.consola.main --opcion 3 --semilla 0`, jugando las opciones 1, 4 y 4 del menú (Caminar a la sala 2, Correr a la sala 5 y Esconderse).

| Turno | Quién | Acción | Dado | Resultado |
|---|---|---|---|---|
| 1 | Pícaro | Caminar a la sala 2 | d6 = 4 | Sin ruido; recoge 2 puntos |
| 2 | Guardián | Patrullar a la sala 4 (valor 0) | sin dado | Guardián en la sala 4 |
| 3 | Pícaro | Correr a la sala 5 | sin dado | Ruido 1; recoge 1 punto (total 3) |
| 4 | Guardián | Lanzar red (valor +1/6) | d6 = 3 | Falla |
| 5 | Pícaro | Esconderse | sin dado | Escondido en la sala 5 |
| 6 | Guardián | Lanzar red (valor −2/3) | d6 = 4 | Falla (escondido necesita un 6): gana el pícaro |

**Estado al inicio del turno 5:** pícaro visible en la sala 5 con 3 puntos (salas 2 y 5), guardián en la sala 4, ruido 1. Las salas 4 y 5 son vecinas.

```
MIN (pícaro, turno 5)                                             = -2/3  -> Esconderse
|
|-- Caminar a la sala 4: AZAR d6: 1 o 2 -> ruido 2 (1/3) | si no -> ruido 1 (2/3)
|   Recoge el tesoro de la sala 4 (4 puntos) y queda en la sala del guardián.
|   Las dos ramas llevan al mismo tipo de nodo (el ruido no llega a 3):
|   MAX (guardián, turno 6)
|   |-- Patrullar a 2, 3 o 5   el pícaro termina con 4 puntos      --> -1 cada una
|   |-- Atrapar    AZAR d6 3+: captura (2/3, +1) | falla (1/3, -1) --> +1/3
|   +-- Esperar                                                     --> -1
|   MAX = +1/3 (Atrapar)
|   Caminar a la sala 4 = 1/3·(+1/3) + 2/3·(+1/3)                  = +1/3
|
|-- Correr a la sala 2: sin dado: ruido 2; el tesoro de la sala 2 ya se recogió (3 puntos).
|   Sala vecina del guardián. MAX (guardián, turno 6)
|   |-- Patrullar a 2, 3 o 5   (aunque entre a la sala 2, ya no hay más turnos) --> -1
|   |-- Lanzar red AZAR d6 4+: captura (1/2, +1) | falla (1/2, -1) --> 0
|   +-- Esperar                                                     --> -1
|   MAX = 0 (Lanzar red)
|   Correr a la sala 2                                             = 0
|
|-- Correr a la sala 3: sin dado: ruido 2; recoge 1 punto (4 puntos). Sala vecina del guardián.
|   MAX: Patrullar --> -1 | Lanzar red: 1/2·(+1) + 1/2·(-1) --> 0 | Esperar --> -1
|   MAX = 0 (Lanzar red)
|   Correr a la sala 3                                             = 0
|
+-- Esconderse: sin dado: escondido en la sala 5, 3 puntos, ruido 1. MAX (guardián, turno 6)
    |-- Patrullar a 2, 3 o 5                                        --> -1
    |-- Lanzar red AZAR d6 solo 6: captura (1/6, +1) | falla (5/6, -1) --> -2/3
    +-- Esperar                                                     --> -1
    MAX = -2/3 (Lanzar red)
    Esconderse                                                     = -2/3

Valor del nodo MIN = min(+1/3, 0, 0, -2/3) = -2/3. Lo mejor para el pícaro es Esconderse.
```

El árbol tiene 1 nodo MIN, 5 nodos MAX y 30 hojas, lo mismo que cuenta el programa.

**Qué pasó en la partida.** El pícaro jugó Esconderse, que era su mejor jugada. En el turno 6 el programa mostró `Patrullar −1, −1, −1; Lanzar red −2/3; Esperar −1` y escogió Lanzar red, igual que en el cálculo a mano. Salió 4, la red falló y el pícaro escapó con 3 puntos.

**Explicación de las decisiones.** El pícaro ya tiene los 3 puntos que necesita, así que solo le importa no ser capturado en el último turno. Si se queda visible al lado del guardián, la red lo atrapa con probabilidad 1/2; si se esconde, solo con un 6 (1/6). Moverse a la sala del guardián es lo peor, porque Atrapar acierta con 2/3. El guardián, por su parte, sabe que patrullar o esperar pierde con seguridad, así que lanza la red aunque solo tenga 1/6 de probabilidad.

## 7. Resultados de los experimentos

Todos los resultados están en `resultados/`. Cada archivo `.md` indica la fecha, la semilla y el commit del código con que se generó. Para repetirlos: `python -m src.experimentos.correr_todos` (unos 70 segundos).

### 7.1 Experimento 1: valor del estado inicial y de las primeras acciones

Los valores están desde el punto de vista del PNJ: a la persona le conviene la acción de **menor** valor.

**Opción 1 — La cripta del nigromante.** Valor del estado inicial: **27/1024 ≈ +0,026**. Árbol completo: 634 631 nodos en 11,8 s.

| Primera acción del paladín | Valor exacto | Decimal |
|---|---|---|
| Espada | 89/1024 | +0,0869 |
| **Golpe sagrado** | **27/1024** | **+0,0264** |
| Escudo | 59/512 | +0,1152 |
| Poción | 67/128 | +0,5234 |

**Opción 3 — La guarida del dragón.** Valor del estado inicial: **1/18 ≈ +0,056**. Árbol completo: 37 617 nodos en 0,7 s.

| Primera acción del pícaro | Valor exacto | Decimal |
|---|---|---|
| **Caminar a la sala 2** | **1/18** | **+0,0556** |
| Caminar a la sala 3 | 10/27 | +0,3704 |
| **Correr a la sala 4** | **1/18** | **+0,0556** |
| Esconderse | 1/2 | +0,5000 |

**¿Qué le conviene a la persona?**

- **Paladín:** empezar con Golpe sagrado. La Poción es por mucho la peor apertura (+0,52), porque con 12 PV no cura nada: desperdicia el turno y el único uso de la poción. El Escudo tampoco conviene al inicio (+0,115), porque solo sirve contra el siguiente golpe.
- **Pícaro:** Caminar a la sala 2, que da 2 puntos de una vez, o Correr a la sala 4; ambas valen 1/18. Esconderse es la peor apertura (+0,5): con solo 3 turnos propios para juntar 3 puntos, perder uno es muy caro. Caminar a la sala 3 tampoco conviene, porque esa sala solo da 1 punto y está al lado del guardián.

**¿Quién tiene ventaja?**

- **Cripta:** el valor es positivo, así que el nigromante tiene ventaja, pero mínima (+0,026). El juego está casi equilibrado.
- **Guarida:** también tiene ventaja el PNJ (el guardián), un poco mayor (+0,056). Como no hay empates, eso equivale a que el guardián gane con probabilidad (1 + 1/18) / 2 = 19/36 ≈ 52,8 % si ambos juegan perfecto.

### 7.2 Experimento 2: minimax contra minimax (10 000 partidas, semilla 2026)

| | Cripta | Guarida |
|---|---|---|
| Gana el PNJ (+1) | 4 715 (47,1 %) | 5 233 (52,3 %) |
| Empate (0) | 646 (6,5 %) | 0 |
| Gana la persona (−1) | 4 639 (46,4 %) | 4 767 (47,7 %) |
| **Valor del estado inicial V(s0)** | **+0,0264** | **+0,0556** |
| **Promedio observado** | **+0,0076** | **+0,0466** |
| Error estándar | 0,0097 | 0,0100 |
| Intervalo de confianza 95 % | [−0,0114; +0,0266] | [+0,0270; +0,0662] |
| Diferencia promedio − V(s0) | −0,0188 (−1,94 errores estándar) | −0,0090 (−0,90 errores estándar) |
| ¿V(s0) dentro del intervalo? | Sí | Sí |

Promedio acumulado a medida que aumentan las partidas (la serie completa, cada 100 partidas, está en `resultados/exp2_opcionN_convergencia.csv`, lista para graficar):

| Partidas | Cripta | Guarida |
|---|---|---|
| 100 | +0,1500 | +0,1600 |
| 500 | −0,0060 | +0,0440 |
| 1 000 | −0,0170 | +0,0140 |
| 2 000 | +0,0055 | +0,0300 |
| 5 000 | +0,0084 | +0,0360 |
| 10 000 | +0,0076 | +0,0466 |
| V(s0) | +0,0264 | +0,0556 |

**Análisis.**

- Si ambos jugadores siguen exactamente la estrategia que supone el árbol, y los dados salen con las probabilidades exactas, el **valor esperado** del resultado de una partida es, por definición, V(s0). Por la ley de los grandes números, el promedio de muchas partidas debe acercarse a ese valor.
- En ambas opciones **V(s0) queda dentro del intervalo de confianza del 95 %**. Con 100 partidas el error era de unas +0,12 y +0,10; con 10 000 bajó a −0,019 y −0,009.
- Cada partida da +1, 0 o −1, así que la desviación estándar es cercana a 1 y el error estándar con 10 000 partidas es de unos 0,01. Por eso no se puede esperar una coincidencia mayor que unas dos centésimas.
- En la guarida, el porcentaje de victorias del guardián (52,3 %) es muy cercano al 52,8 % que predice V(s0).
- En la cripta, la diferencia (−1,94 errores estándar) está cerca del borde del intervalo. Para descartar un error, repetimos el experimento con otras semillas: con la semilla 1 el promedio fue +0,0279 (+0,16 errores estándar) y con la semilla 99, +0,0323 (+0,61). La desviación de la semilla 2026 es variación normal del azar. Para repetirlo: `python -m src.experimentos.exp2_minimax_vs_minimax --opcion 1 --semilla 1`.

### 7.3 Experimento 3: tres PNJ contra dos personas simuladas (1 000 partidas por combinación)

Todas las combinaciones usan la misma semilla de dados (2026), así que se comparan en igualdad de condiciones. Resultados desde el punto de vista del PNJ.

**Opción 1 — La cripta del nigromante**

| PNJ (nigromante) | Persona (paladín) | Victorias del PNJ | Empates | Derrotas del PNJ | Promedio |
|---|---|---|---|---|---|
| Minimax | Azar | 706 (70,6 %) | 76 (7,6 %) | 218 (21,8 %) | +0,488 |
| Minimax | Voraz | 541 (54,1 %) | 58 (5,8 %) | 401 (40,1 %) | +0,140 |
| Voraz | Azar | 654 (65,4 %) | 77 (7,7 %) | 269 (26,9 %) | +0,385 |
| Voraz | Voraz | 530 (53,0 %) | 40 (4,0 %) | 430 (43,0 %) | +0,100 |
| Azar | Azar | 410 (41,0 %) | 90 (9,0 %) | 500 (50,0 %) | −0,090 |
| Azar | Voraz | 308 (30,8 %) | 70 (7,0 %) | 622 (62,2 %) | −0,314 |

**Opción 3 — La guarida del dragón**

| PNJ (guardián) | Persona (pícaro) | Victorias del PNJ | Empates | Derrotas del PNJ | Promedio |
|---|---|---|---|---|---|
| Minimax | Azar | 875 (87,5 %) | 0 | 125 (12,5 %) | +0,750 |
| Minimax | Voraz | 830 (83,0 %) | 0 | 170 (17,0 %) | +0,660 |
| Voraz | Azar | 808 (80,8 %) | 0 | 192 (19,2 %) | +0,616 |
| Voraz | Voraz | 19 (1,9 %) | 0 | 981 (98,1 %) | −0,962 |
| Azar | Azar | 684 (68,4 %) | 0 | 316 (31,6 %) | +0,368 |
| Azar | Voraz | 155 (15,5 %) | 0 | 845 (84,5 %) | −0,690 |

**Cómo juega el voraz.** Para cada acción calcula el valor esperado exacto de su efecto inmediato y no mira la respuesta del rival. En la cripta ese efecto es cuánto mejora la diferencia de PV (un escudo cuenta como 3 PV). En la guarida es el tesoro ganado menos el ruido hecho (pícaro) o cuánto se acerca al pícaro (guardián). Si una rama termina la partida, vale ±1000.

**Análisis.**

- **Minimax es el mejor PNJ contra ambas personas en las dos opciones.** Es lo esperado: es el único que elige pensando en todas las respuestas posibles del rival y en todos los resultados del dado hasta el final de la partida.
- **En la cripta, minimax supera al voraz por poco** (70,6 % contra 65,4 % frente al azar; 54,1 % contra 53,0 % frente al voraz). La razón es que el efecto inmediato del voraz (ganar PV de diferencia) se parece mucho a la condición de victoria (terminar con más PV). Además, en el último turno todas las ramas terminan la partida, así que el voraz juega ese turno igual de bien que minimax. La ventaja de minimax está en los turnos anteriores al último, donde el efecto inmediato y la probabilidad de ganar no coinciden: por ejemplo, en el turno 2 de la partida de la sección 6.1, el voraz habría escogido Maldición (3 de daño en promedio, contra 2,5 de Rayo), pero minimax escogió Rayo, porque su valor (67/128) es mayor que el de la Maldición (57/128).
- **En la guarida, la diferencia es enorme contra el pícaro voraz:** minimax gana el 83,0 % y el voraz solo el 1,9 %. Al revisar las partidas, el guardián voraz se acerca a la sala donde está el pícaro *en ese momento*, y el pícaro se aleja en su turno siguiente. En 887 de las 1 000 partidas se repite la misma secuencia: el pícaro va a las salas 2, 4 y 3, y el guardián a las salas 1, 2 y 1. En cada uno de sus turnos el guardián queda a 2 salas del pícaro, así que nunca puede intentar Atrapar ni Lanzar red. Minimax, en cambio, elige su posición pensando en todas las jugadas que le quedan al pícaro.
- **El rol de persona también importa.** Contra el paladín voraz, todos los PNJ ganan menos que contra el paladín al azar (por ejemplo, minimax baja de 70,6 % a 54,1 %). Lo mismo ocurre contra el pícaro voraz, que va directo a los tesoros.
- **La guarida favorece al guardián cuando el pícaro juega mal:** incluso un guardián al azar gana el 68,4 % contra un pícaro al azar, porque un pícaro al azar rara vez junta 3 puntos sin hacer ruido.
- **Los empates solo aparecen en la cripta** (entre 4 % y 9 %). El máximo (9,0 %) se da con ambos agentes al azar y el mínimo (4,0 %) con ambos voraces.

## 8. Conclusiones

1. **El motor es correcto.** Reproduce exactamente el ejemplo 3.1 del enunciado, coincide con los árboles calculados a mano de las dos partidas reales (sección 6) y, en el experimento 2, el promedio de 10 000 partidas queda dentro del intervalo de confianza alrededor de V(s0) en ambas opciones.
2. **Ambos juegos están casi equilibrados con juego perfecto**, con una leve ventaja del PNJ: +0,026 en la cripta y +0,056 en la guarida (sección 7.1).
3. **El PNJ no busca hacer más daño, sino tener más probabilidad de ganar.** Eso se ve en las decisiones: Drenar vida en el ejemplo 3.1, Maldición contra el escudo en la sección 6.1 y Lanzar red con 1/6 de probabilidad en la sección 6.2, porque las demás acciones pierden con seguridad.
4. **Mirar solo el efecto inmediato puede ser casi tan bueno o desastroso, según el juego.** En la cripta, el voraz queda a pocos puntos de minimax porque su criterio se parece a la condición de victoria. En la guarida, perseguir al pícaro sin anticiparse lo hace perder el 98,1 % de las partidas contra el pícaro voraz, mientras minimax gana el 83,0 % (sección 7.3).
5. **El tamaño del árbol permite la búsqueda completa.** La decisión más costosa de la consola (el primer turno del PNJ en la cripta) toma entre 1 y 2 segundos sin caché, y la caché hace viables las 10 000 partidas sin cambiar ningún valor.

**Limitaciones.** Algunas reglas admiten más de una lectura (si el escudo se gasta con una Maldición fallida, qué significa «a 2 pasos», entre otras); están documentadas en `informe/decisiones_de_reglas.md`, y cambiar una de ellas cambiaría los valores. La puntuación del agente voraz es una elección del equipo, porque el enunciado no la define. Con 10 000 partidas, el experimento 2 solo puede confirmar el valor inicial con una precisión de unas dos centésimas.

## Anexo: cómo reproducir todo

| Qué | Comando |
|---|---|
| Jugar | `python -m src.consola.main [--opcion 1\|3] [--semilla N] [--cache]` |
| Partida de la sección 6.1 | `python -m src.consola.main --opcion 1 --semilla 5` y jugar 4, 2, 3 |
| Partida de la sección 6.2 | `python -m src.consola.main --opcion 3 --semilla 0` y jugar 1, 4, 4 |
| Los tres experimentos | `python -m src.experimentos.correr_todos` |
| Pruebas automáticas | `python -m unittest discover -s tests -t .` |
