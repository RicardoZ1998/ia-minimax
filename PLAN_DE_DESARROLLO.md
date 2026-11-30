# Plan de Desarrollo — Juego de rol con Minimax con decisiones aleatorias (Expectiminimax)

**Universidad del Valle — Introducción a la Inteligencia Artificial — Grupo 51**
**Entrega y sustentación:** 12 de diciembre · **Equipo:** 3 integrantes · **Lenguaje:** Python (recomendado)

---

## 0. Cómo usar este documento

- Cada tarjeta está escrita para copiar y pegar en Trello: el título va como nombre de la tarjeta, la descripción en el campo de descripción, las subtareas como checklist y el criterio de aceptación al final de la descripción.
- Columnas sugeridas en Trello: **Backlog → Por hacer → En progreso → En revisión → Hecho**.
- Etiquetas sugeridas: `Reglas (25%)`, `Minimax (55%)`, `Experimentos (20%)`, `Informe`, `Sustentación`, `Infraestructura`.
- Ninguna tarjeta pasa a **Hecho** si no cumple su criterio de aceptación y no fue revisada por otro integrante.

### 0.1 Marcadores de las opciones elegidas

El enunciado exige implementar **2 de las 3 opciones**. Hasta decidir, se usan estos marcadores:

| Marcador | Opción elegida |
|---|---|
| `[OPCIÓN A]` | Opción \_\_\_ (1, 2 o 3) |
| `[OPCIÓN B]` | Opción \_\_\_ (1, 2 o 3) |

Pares válidos: **Opción 1 + Opción 2**, **Opción 1 + Opción 3** u **Opción 2 + Opción 3**.

La Fase 2 contiene tarjetas para las tres opciones. Al elegir el par, se **archiva** la tarjeta de la opción descartada y se reemplazan los marcadores en todo el tablero.

> **Nota sobre la Opción 3:** el mapa de salas ya está transcrito en `informe/decisiones_de_reglas.md` (vecindades, tesoros y salas a 2 pasos).

### 0.2 Resumen de lo que exige el enunciado (lista de control global)

| # | Requisito del enunciado | Tarjetas que lo cubren |
|---|---|---|
| R1 | Partida completa persona contra PNJ, reglas de la opción y solo acciones legales | F2, F5 |
| R2 | En cada turno: estado, acción elegida y resultado del dado | F5 |
| R3 | El PNJ aplica minimax con decisiones aleatorias desde el estado actual hasta el final | F3 |
| R4 | En cada turno del PNJ: valor de cada acción, acción elegida, nodos recorridos y tiempo | F3, F5 |
| R5 | Desempate: la primera acción según el orden de las tablas | F1, F2, F3 |
| R6 | Semilla configurable para los dados | F1, F5 |
| R7 | Interfaz de consola | F5 |
| X1 | Sin librerías que resuelvan juegos | F1, F3 |
| X2 | Probabilidades exactas en los nodos de azar (prohibido estimarlas lanzando dados) | F1, F3 |
| X3 | Sin corte por profundidad y sin función de evaluación | F3 |
| X4 | Lógica, IA e interfaz separadas en el código | F1 |
| E1 | Experimento 1: valor del estado inicial y de cada primera acción de la persona | F6 |
| E2 | Experimento 2: minimax contra minimax, al menos 10 000 partidas | F6 |
| E3 | Experimento 3: 3 PNJ × 2 personas simuladas, 1 000 partidas por combinación | F4, F6 |
| D1 | Código fuente con instrucciones para ejecutar juego y experimentos | F8 |
| D2 | Informe: opción, estado, nodos de azar, árbol manual de los 2 últimos turnos, resultados y conclusiones | F7 |
| D3 | Sustentación: jugar una partida, explicar una decisión del PNJ, todos dominan el código | F8 |

---

## 1. Arquitectura obligatoria

Separación total en cuatro módulos. **Ningún módulo de lógica del juego importa nada de IA, consola o experimentos.** La IA solo conoce el contrato genérico del juego, no las reglas concretas.

```
ia-minimax/
├── README.md                     # Instrucciones de instalación y ejecución
├── requirements.txt              # Solo librería estándar (+ opcional pytest)
├── src/
│   ├── juego/                    # LÓGICA DEL JUEGO (no conoce la IA ni la consola)
│   │   ├── contrato.py           # Interfaz común que toda opción implementa
│   │   ├── dados.py              # Distribuciones exactas d4/d6 y muestreo con semilla
│   │   ├── opcion1_cripta.py     # Solo si se elige
│   │   ├── opcion2_puente.py     # Solo si se elige
│   │   └── opcion3_guarida.py    # Solo si se elige
│   ├── ia/                       # MOTOR DE IA (solo usa el contrato)
│   │   ├── expectiminimax.py     # Búsqueda completa, sin poda ni heurísticas
│   │   └── agentes.py            # Agentes: minimax, voraz, azar, humano-minimax
│   ├── consola/                  # INTERFAZ DE CONSOLA
│   │   └── main.py               # Menú, partida interactiva, impresión de estado
│   └── experimentos/             # MÓDULO DE EXPERIMENTOS
│       ├── exp1_valores_iniciales.py
│       ├── exp2_minimax_vs_minimax.py
│       ├── exp3_torneo_agentes.py
│       └── simulador.py          # Juega partidas automáticas entre dos agentes
├── tests/                        # Pruebas automáticas
├── resultados/                   # CSV/JSON generados por los experimentos
└── informe/                      # Informe escrito, tablas y árbol manual
```

### 1.1 Contrato del juego (lo que cada opción debe implementar)

| Función | Qué devuelve |
|---|---|
| `estado_inicial()` | El estado de inicio de la opción. |
| `jugador_actual(estado)` | `PERSONA` (nodo MIN) o `PNJ` (nodo MAX). |
| `acciones_legales(estado)` | Lista de acciones legales **en el orden de las tablas del enunciado**. |
| `resultados(estado, accion)` | Lista de pares `(probabilidad exacta, estado_siguiente)`, con estados iguales ya agrupados y probabilidades que suman exactamente 1. |
| `es_terminal(estado)` | `True` si alguien ganó, hubo empate o pasaron los 6 turnos. |
| `utilidad(estado)` | `+1` gana el PNJ, `−1` gana la persona, `0` empate (desde el punto de vista del PNJ). |
| `describir(estado)` | Texto legible del estado para la consola. |

Reglas de diseño del contrato:
- El estado es **inmutable y comparable** (por ejemplo `dataclass(frozen=True)`), para poder agrupar resultados iguales y comparar estados.
- Las probabilidades se manejan con `fractions.Fraction` (exactas: 1/4, 1/6, 1/2…), nunca con simulación.
- El estado incluye el **número de turno** (1 a 6), porque la partida termina al completar 6 turnos.
- Para jugar una partida real se **muestrea** un resultado de `resultados(...)` con un generador aleatorio con semilla. Eso es tirar el dado en la partida; la IA **nunca** muestrea, siempre usa la lista exacta.

---

## 2. Cronograma sugerido (30 de noviembre → 12 de diciembre)

| Fechas | Fase |
|---|---|
| 30 nov – 1 dic | Fase 0 (decisiones) y Fase 1 (arquitectura y contratos) |
| 1 dic – 4 dic | Fase 2 (lógica de las dos opciones elegidas) |
| 3 dic – 5 dic | Fase 3 (motor Expectiminimax) |
| 5 dic – 6 dic | Fase 4 (agentes voraz y azar) y Fase 5 (consola) |
| 6 dic – 8 dic | Fase 6 (experimentos) |
| 7 dic – 10 dic | Fase 7 (informe, árbol manual, tablas, análisis) |
| 10 dic – 11 dic | Fase 8 (revisión final, README, ensayo de sustentación) |
| 12 dic | Entrega y sustentación |

---

## 3. Tarjetas Kanban

---

## FASE 0 — Organización y decisiones

### [FASE 0] Elegir el par de opciones del equipo

**Descripción:** Decidir cuáles 2 de las 3 opciones se implementan y reemplazar los marcadores `[OPCIÓN A]` y `[OPCIÓN B]` en todo el tablero.

**Subtareas (Checklist):**
- [ ] Leer en equipo las secciones 4, 5 y 6 del enunciado.
- [ ] Revisar si el mapa de salas de la Opción 3 está disponible (figura del PDF) antes de considerarla.
- [ ] Votar el par: Opción 1 + Opción 2, Opción 1 + Opción 3 u Opción 2 + Opción 3.
- [ ] Registrar la decisión en este documento (tabla 0.1) y en el README.
- [ ] Archivar en Trello la tarjeta de lógica de la opción descartada.

**Criterio de Aceptación:** La tabla 0.1 tiene ambas opciones escritas, el tablero ya no contiene marcadores sin reemplazar y queda archivada la tarjeta de la opción no elegida.

---

### [FASE 0] Repartir roles y configurar el tablero

**Descripción:** Asignar responsables por módulo sin perder que los 3 integrantes deben dominar todo el código (la sustentación lo exige).

**Subtareas (Checklist):**
- [ ] Crear el tablero de Trello con las columnas y etiquetas de la sección 0.
- [ ] Asignar un responsable principal por módulo: Lógica `[OPCIÓN A]`, Lógica `[OPCIÓN B]`, Motor IA + Experimentos.
- [ ] Asignar a cada tarjeta un revisor distinto del responsable.
- [ ] Acordar una reunión corta de avance cada 2 días.

**Criterio de Aceptación:** Cada tarjeta del tablero tiene responsable y revisor distintos, y todas las tarjetas tienen etiqueta y fecha límite.

---

### [FASE 0] Documentar las decisiones de interpretación de reglas

**Descripción:** Algunas reglas admiten más de una lectura. Hay que fijar una interpretación por escrito, aplicarla igual en el código y explicarla en el informe.

**Subtareas (Checklist):**
- [ ] Crear `informe/decisiones_de_reglas.md`.
- [ ] Opción 1: definir si el Escudo se gasta cuando la Maldición falla (lectura propuesta: no, porque no se recibió daño).
- [ ] Opción 1: definir si «Drenar vida» cura el daño real después de aplicar el escudo (lectura propuesta: sí, «tanto como daño haya causado»), y que la curación no supera los PV iniciales.
- [ ] Opción 1: confirmar que la Poción no puede superar los 12 PV del paladín.
- [ ] Opción 2: definir el orden de las direcciones para «Moverse» (propuesto: arriba, abajo, izquierda, derecha, tal como lo lista el enunciado).
- [ ] Opción 2: confirmar que «Disparar» no necesita línea de visión (el enunciado solo pide distancia 2 o 3).
- [ ] Opción 3: transcribir el mapa de salas (vecindades, salas a 2 pasos, tesoros y su valor) desde la figura del PDF.
- [ ] Opción 3: definir si el tesoro de la sala inicial se recoge al empezar y qué pasa con las salas intermedias al «Correr» (el enunciado dice que solo recoge el de llegada).
- [ ] Validar las decisiones con el profesor o monitor si hay dudas.

**Criterio de Aceptación:** Existe el archivo con cada decisión justificada, y cada decisión tiene al menos una prueba automática asociada en la Fase 2.

---

## FASE 1 — Arquitectura, contratos y base técnica

### [FASE 1] Crear la estructura del repositorio y del entorno

**Descripción:** Crear las carpetas de la sección 1, el entorno de Python y las convenciones del equipo.

**Subtareas (Checklist):**
- [ ] Crear las carpetas `src/juego`, `src/ia`, `src/consola`, `src/experimentos`, `tests`, `resultados`, `informe`.
- [ ] Crear `requirements.txt` (solo librería estándar; `pytest` opcional para pruebas).
- [ ] Crear `.gitignore` (entornos virtuales, `__pycache__`, resultados temporales).
- [ ] Fijar la versión de Python (3.10 o superior) en el README.
- [ ] Verificar que **no** se usa ninguna librería que resuelva juegos.

**Criterio de Aceptación:** El repositorio clona y corre `python -m pytest` (aunque no haya pruebas aún) sin errores, y la estructura coincide con la sección 1.

---

### [FASE 1] Definir el contrato común del juego

**Descripción:** Escribir `src/juego/contrato.py` con la interfaz de la tabla 1.1 que implementarán todas las opciones y que la IA usará sin conocer reglas concretas.

**Subtareas (Checklist):**
- [ ] Definir las constantes `PERSONA` y `PNJ`.
- [ ] Definir la clase base o protocolo con `estado_inicial`, `jugador_actual`, `acciones_legales`, `resultados`, `es_terminal`, `utilidad` y `describir`.
- [ ] Documentar que `acciones_legales` respeta el orden de las tablas (regla de desempate).
- [ ] Documentar que `resultados` devuelve probabilidades `Fraction` agrupadas por estado y que suman 1.
- [ ] Documentar que la utilidad es +1 / 0 / −1 desde el punto de vista del PNJ.

**Criterio de Aceptación:** El archivo existe, no importa nada de `ia`, `consola` ni `experimentos`, y otro integrante puede explicar cada función solo leyendo su documentación.

---

### [FASE 1] Módulo de dados exactos y semilla

**Descripción:** Crear `src/juego/dados.py` con las distribuciones exactas de los dados y un generador aleatorio con semilla para las partidas reales.

**Subtareas (Checklist):**
- [ ] Función que devuelve la distribución exacta de d4: `{1:1/4, 2:1/4, 3:1/4, 4:1/4}`.
- [ ] Función que devuelve la distribución exacta de d6: `{1..6: 1/6}`.
- [ ] Función para «d6: N o más» que devuelve dos ramas: éxito con probabilidad `(7−N)/6` y fallo con el resto.
- [ ] Función para «d4 + 2» (valores 3 a 6, 1/4 cada uno).
- [ ] Función que agrupa resultados que dejan el mismo estado sumando probabilidades.
- [ ] Clase `Dado` con semilla configurable (`random.Random(semilla)`) solo para elegir un resultado en partidas reales.
- [ ] Pruebas: cada distribución suma exactamente 1; misma semilla produce la misma secuencia.

**Criterio de Aceptación:** Todas las probabilidades son `Fraction` y suman exactamente 1; dos ejecuciones con la misma semilla dan la misma secuencia de tiradas; la IA no tiene forma de llamar al muestreo.

---

### [FASE 1] Verificar la separación de módulos

**Descripción:** Asegurar con una prueba automática que la arquitectura no se rompe durante el desarrollo.

**Subtareas (Checklist):**
- [ ] Prueba que revisa que ningún archivo de `src/juego` importa `ia`, `consola` ni `experimentos`.
- [ ] Prueba que revisa que `src/ia` no importa `consola` ni `experimentos`, ni un módulo de opción concreto.
- [ ] Prueba que revisa que `src/consola` y `src/experimentos` no contienen reglas del juego (solo usan el contrato y los agentes).

**Criterio de Aceptación:** Las pruebas de dependencias pasan y fallan si se agrega a propósito un import prohibido.

---

## FASE 2 — Lógica del juego (implementar solo las 2 opciones elegidas)

### [FASE 2] Lógica de la Opción 1: La cripta del nigromante

**Descripción:** Implementar `src/juego/opcion1_cripta.py` cumpliendo el contrato. Duelo sin movimiento: paladín (persona) con 12 PV contra nigromante (PNJ) con 11 PV. Máximo 6 turnos alternados, empieza la persona.

**Subtareas (Checklist):**
- [ ] Representar el estado: turno, PV del paladín, PV del nigromante, escudo activo de cada uno, poción usada, drenar vida usada.
- [ ] Acciones del paladín en este orden: Espada, Golpe sagrado, Escudo, Poción.
- [ ] Acciones del nigromante en este orden: Rayo, Maldición, Escudo, Drenar vida.
- [ ] Espada / Rayo: daño d4, siempre acierta (4 ramas de 1/4).
- [ ] Golpe sagrado / Maldición: d6 con 4 o más hace 6 de daño (rama 1/2); si no, nada (rama 1/2).
- [ ] Escudo: el siguiente daño recibido se reduce en 3 (mínimo 0) y el escudo se gasta; no es legal si ya está activo.
- [ ] Poción (una vez): el paladín recupera d4 + 2 PV, sin superar 12.
- [ ] Drenar vida (una vez): daño d4; el nigromante recupera tantos PV como daño causó, sin superar 11.
- [ ] Aplicar las decisiones de interpretación de la Fase 0 (escudo y drenar).
- [ ] Fin: quien llegue a 0 PV pierde de inmediato; tras 6 turnos gana quien tenga más PV; igualdad es empate.
- [ ] Agrupar ramas que dejan el mismo estado (por ejemplo, con escudo varios daños pueden quedar en 0).
- [ ] Pruebas por cada acción, por cada condición de legalidad y por cada final.
- [ ] Prueba con el ejemplo 3.1 del enunciado: turno 6, paladín 10 PV, nigromante 7 PV, sin escudos, Drenar disponible.

**Criterio de Aceptación:** Todas las pruebas pasan; nunca se ofrece una acción ilegal; los PV nunca superan el valor inicial; en el ejemplo 3.1 los estados resultantes coinciden con el enunciado (Rayo deja al paladín en 9, 8, 7, 6; Drenar deja 9/8, 8/9, 7/10, 6/11).

---

### [FASE 2] Lógica de la Opción 2: Emboscada en el puente

**Descripción:** Implementar `src/juego/opcion2_puente.py` cumpliendo el contrato. Puente de 3 filas × 5 columnas; la exploradora (persona) empieza en fila 2, columna 1 con 7 PV; el capitán goblin (PNJ) en fila 2, columna 2 con 4 PV. La columna 5 es la salida.

**Subtareas (Checklist):**
- [ ] Representar el estado: turno, posición y PV de cada personaje.
- [ ] Distancia = diferencia de filas + diferencia de columnas; adyacentes si la distancia es 1.
- [ ] Moverse (ambos): a una casilla vecina libre (arriba, abajo, izquierda, derecha) dentro del tablero; el goblin no puede entrar en la columna 5. Cada dirección legal es una acción separada.
- [ ] Correr (solo exploradora): legal si las 2 casillas a su derecha existen y están libres; d6 con 3 o más avanza 2 (rama 4/6), si no avanza 1 (rama 2/6).
- [ ] Atacar de cerca (ambos): legal si el rival está adyacente; daño d4.
- [ ] Disparar (ambos): legal si el rival está a distancia 2 o 3; d6 con 4 o más hace 2 de daño (rama 1/2), si no nada.
- [ ] Esperar (ambos): no hace nada.
- [ ] Orden de acciones para desempate: Moverse (arriba, abajo, izquierda, derecha), Correr, Atacar de cerca, Disparar, Esperar.
- [ ] Fin: la exploradora gana de inmediato al llegar a la columna 5; quien llegue a 0 PV pierde de inmediato; tras 6 turnos sin cruzar gana el goblin; no hay empates.
- [ ] Pruebas de legalidad en bordes del tablero, casillas ocupadas y columna 5 para el goblin.
- [ ] Pruebas de cada final.

**Criterio de Aceptación:** Todas las pruebas pasan; el goblin nunca puede quedar en la columna 5; dos personajes nunca ocupan la misma casilla; la utilidad nunca es 0.

---

### [FASE 2] Lógica de la Opción 3: La guarida del dragón

**Descripción:** Implementar `src/juego/opcion3_guarida.py` cumpliendo el contrato. El pícaro (persona) empieza en la sala 1 y el guardián (PNJ) en la sala 3. Ambos ven la posición del otro. El ruido empieza en 0.

**Subtareas (Checklist):**
- [ ] Cargar el mapa de salas transcrito en la Fase 0 (vecinas, salas a exactamente 2 pasos, tesoros y valor).
- [ ] Representar el estado: turno, sala del pícaro, sala del guardián, ruido, tesoros recogidos, puntos de tesoro, pícaro escondido, pícaro capturado.
- [ ] Caminar (pícaro): va a una sala vecina; d6 con 1 o 2 el ruido sube 1 (rama 2/6), si no no sube (rama 4/6); recoge el tesoro de la sala.
- [ ] Correr (pícaro): va a una sala a exactamente 2 pasos; el ruido sube 1 (sin dado); solo recoge el tesoro de la sala de llegada.
- [ ] Esconderse (pícaro): no se mueve; queda escondido hasta que vuelva a moverse.
- [ ] Moverse deja de estar escondido.
- [ ] Recogida automática: cada tesoro se recoge una sola vez.
- [ ] Patrullar (guardián): va a una sala vecina.
- [ ] Atrapar (guardián): legal en la misma sala que el pícaro; éxito con d6 de 3 o más si está visible (4/6) o de 5 o más si está escondido (2/6).
- [ ] Lanzar red (guardián): legal si el pícaro está en una sala vecina; éxito con d6 de 4 o más si está visible (3/6) o solo con 6 si está escondido (1/6).
- [ ] Esperar (guardián): no hace nada.
- [ ] Orden para desempate: Caminar, Correr, Esconderse (pícaro); Patrullar, Atrapar, Lanzar red, Esperar (guardián). Dentro de cada acción con destino, ordenar por número de sala.
- [ ] Fin: captura gana el guardián; ruido 3 despierta al dragón y gana el guardián; tras 6 turnos gana el pícaro si tiene 3 o más puntos de tesoro, si no gana el guardián; no hay empates.
- [ ] Pruebas de cada acción, legalidad y final.

**Criterio de Aceptación:** Todas las pruebas pasan; un tesoro nunca se cuenta dos veces; el ruido nunca pasa de 3 sin terminar la partida; la utilidad nunca es 0.

---

### [FASE 2] Pruebas de propiedades comunes de la lógica

**Descripción:** Pruebas genéricas que se aplican igual a `[OPCIÓN A]` y `[OPCIÓN B]` para garantizar el 25 % de «Reglas del juego».

**Subtareas (Checklist):**
- [ ] Para miles de estados alcanzables: las probabilidades de `resultados` suman exactamente 1.
- [ ] No hay dos ramas con el mismo estado resultante (ya agrupadas).
- [ ] Ningún estado no terminal se queda sin acciones legales (al menos «Esperar» o equivalente).
- [ ] Ningún estado supera 6 turnos; todo estado con turno 6 completado es terminal.
- [ ] Los turnos alternan persona, PNJ, persona… y empieza la persona.
- [ ] Recorrido completo del árbol desde el estado inicial sin errores.

**Criterio de Aceptación:** Todas las pruebas pasan para las dos opciones elegidas y se ejecutan con un solo comando.

---

## FASE 3 — Motor de IA: Expectiminimax (55 % de la nota)

### [FASE 3] Implementar Expectiminimax completo

**Descripción:** Crear `src/ia/expectiminimax.py` con la búsqueda completa hasta el final de la partida, usando solo el contrato del juego. Sin poda, sin corte por profundidad y sin función de evaluación.

**Subtareas (Checklist):**
- [ ] Función `valor(estado)` que aplica la fórmula del enunciado:
  - si es terminal: `utilidad(estado)`;
  - si juega el PNJ (MAX): máximo sobre acciones de `Σ P(r) · valor(s')`;
  - si juega la persona (MIN): mínimo sobre acciones de `Σ P(r) · valor(s')`.
- [ ] Nodo de AZAR explícito por cada acción: suma ponderada con `Fraction`.
- [ ] Cuando una acción no usa dado (por ejemplo Escudo o Esperar), el nodo de azar tiene una sola rama de probabilidad 1.
- [ ] Función `valores_de_acciones(estado)` que devuelve el valor de **cada** acción legal en orden de la tabla.
- [ ] Función `decidir(estado)` que elige la acción de mayor valor (PNJ) o menor valor (persona simulada); en empate escoge la **primera** según el orden de las tablas.
- [ ] Contador de nodos recorridos (MAX, MIN, AZAR y terminales), con el desglose por tipo.
- [ ] Medición del tiempo de cada decisión con `time.perf_counter()`.
- [ ] Verificar que no existe ningún parámetro de profundidad máxima ni función heurística.

**Criterio de Aceptación:** El motor no importa ningún módulo de opción concreto; los valores son fracciones exactas; con el ejemplo 3.1 da exactamente Rayo = −1/4, Maldición = 0, Escudo = −1, Drenar = +1/2, valor del nodo = +1/2 y elige Drenar vida (si se implementa la Opción 1).

---

### [FASE 3] Caché de estados repetidos (memorización) para experimentos

**Descripción:** El experimento 2 exige al menos 10 000 partidas con búsqueda completa en cada turno. Para que sea viable, se agrega una caché opcional que guarda el valor exacto de cada estado ya calculado. No es poda ni heurística: el valor obtenido es idéntico al de la búsqueda completa.

**Subtareas (Checklist):**
- [ ] Añadir un modo con caché (diccionario estado → valor exacto) activable por parámetro.
- [ ] Mantener el modo sin caché como el usado en la partida de consola, para reportar los nodos recorridos reales del árbol completo.
- [ ] Prueba que compara, para muchos estados, que el valor con caché y sin caché es exactamente el mismo.
- [ ] Explicar en el informe por qué la caché no viola la restricción (no corta ramas ni estima valores).

**Criterio de Aceptación:** La prueba de equivalencia pasa; el experimento 2 corre en un tiempo razonable (menos de unos minutos); la consola sigue mostrando los nodos recorridos sin caché.

---

### [FASE 3] Pruebas del motor con árboles pequeños conocidos

**Descripción:** Verificar que MAX, MIN y AZAR se calculan bien con casos calculables a mano.

**Subtareas (Checklist):**
- [ ] Juego de prueba mínimo (falso) con valores conocidos para validar MAX, MIN y AZAR por separado.
- [ ] Caso del ejemplo 3.1 (si se elige la Opción 1).
- [ ] Un caso de último turno calculado a mano para cada opción elegida.
- [ ] Un caso de los dos últimos turnos para cada opción elegida (servirá también para el informe).
- [ ] Prueba de desempate: cuando dos acciones valen igual, se elige la primera de la tabla.
- [ ] Prueba de que el contador de nodos coincide con un conteo hecho a mano en un árbol pequeño.

**Criterio de Aceptación:** Todas las pruebas pasan y cada caso tiene su cálculo manual documentado en el código de la prueba.

---

## FASE 4 — Agentes alternativos (para el experimento 3)

### [FASE 4] Agente Minimax para ambos roles

**Descripción:** En `src/ia/agentes.py`, envolver el motor en agentes intercambiables: PNJ minimax (maximiza) y persona minimax (escoge la acción de menor valor), usados en los experimentos 2 y 3.

**Subtareas (Checklist):**
- [ ] Definir una interfaz común de agente: `elegir_accion(juego, estado) -> accion`.
- [ ] `AgenteMinimaxPNJ`: elige la acción de mayor valor, desempate por orden de tabla.
- [ ] `AgenteMinimaxPersona`: elige la acción de menor valor, desempate por orden de tabla.
- [ ] Ambos usan el motor con caché para los experimentos.

**Criterio de Aceptación:** Ambos agentes funcionan con `[OPCIÓN A]` y `[OPCIÓN B]` sin cambiar su código.

---

### [FASE 4] Agente Voraz

**Descripción:** Agente que solo mira el **efecto inmediato** de su acción (un turno), sin mirar lo que hará el rival. Es el único lugar donde se permite una puntuación inmediata, y vive separado del motor Expectiminimax.

**Subtareas (Checklist):**
- [ ] Definir por cada opción una puntuación del efecto inmediato, calculada como valor esperado exacto sobre los resultados del dado:
  - Opción 1: daño esperado causado + PV esperados recuperados (y reducción esperada por escudo).
  - Opción 2: avance esperado hacia la salida (exploradora) o bloqueo/daño esperado (goblin); daño esperado causado.
  - Opción 3: tesoro esperado recogido menos ruido esperado (pícaro); probabilidad de captura inmediata (guardián).
- [ ] Si el estado siguiente es terminal, usar la utilidad real (ganar inmediato es lo mejor).
- [ ] Desempate por orden de la tabla.
- [ ] Versión para el rol de PNJ y para el rol de persona.
- [ ] Documentar la puntuación elegida en el informe.

**Criterio de Aceptación:** El agente nunca llama a la búsqueda completa; su puntuación está documentada; tiene pruebas con al menos 2 estados donde se verifica la acción que elige.

---

### [FASE 4] Agente al Azar

**Descripción:** Agente que elige una acción legal al azar con probabilidad uniforme, usando un generador con semilla.

**Subtareas (Checklist):**
- [ ] Elegir uniformemente entre `acciones_legales(estado)`.
- [ ] Generador propio con semilla (independiente del generador de los dados).
- [ ] Versión para rol de PNJ y de persona.

**Criterio de Aceptación:** Con la misma semilla produce la misma secuencia de acciones; nunca elige una acción ilegal.

---

## FASE 5 — Interfaz de consola

### [FASE 5] Menú principal y configuración de partida

**Descripción:** Crear `src/consola/main.py` con un menú para escoger la opción del juego y la semilla de los dados.

**Subtareas (Checklist):**
- [ ] Menú para escoger `[OPCIÓN A]` o `[OPCIÓN B]`.
- [ ] Parámetro de semilla por línea de comandos (`--semilla 123`) y por menú.
- [ ] Si no se da semilla, generar una y mostrarla para poder repetir la partida.
- [ ] Opción de salir limpiamente.

**Criterio de Aceptación:** Ejecutar dos veces con la misma semilla y las mismas elecciones de la persona produce exactamente la misma partida (mismas tiradas y mismas decisiones del PNJ).

---

### [FASE 5] Turno de la persona en consola

**Descripción:** Mostrar el estado, listar solo las acciones legales y leer la elección de la persona.

**Subtareas (Checklist):**
- [ ] Mostrar número de turno y estado completo (PV, escudos, posiciones/tablero, ruido, tesoros, según la opción).
- [ ] Para la Opción 2, dibujar el puente de 3 × 5 con las posiciones.
- [ ] Listar numeradas solo las acciones legales.
- [ ] Validar la entrada (número fuera de rango o texto no válido se vuelve a pedir).
- [ ] Mostrar la acción elegida y el resultado del dado (o «sin dado»).

**Criterio de Aceptación:** Es imposible ejecutar una acción ilegal desde la consola; cada turno imprime estado, acción y resultado del dado.

---

### [FASE 5] Turno del PNJ en consola

**Descripción:** En cada turno del PNJ, mostrar el razonamiento del motor como exige el requisito 7.1.4.

**Subtareas (Checklist):**
- [ ] Mostrar el valor exacto de **cada** acción posible (como fracción y como decimal).
- [ ] Mostrar la acción elegida y aclarar si hubo empate y se aplicó el orden de la tabla.
- [ ] Mostrar los nodos recorridos (total y por tipo MAX, MIN, AZAR, terminal).
- [ ] Mostrar el tiempo de la decisión.
- [ ] Mostrar el resultado del dado y el nuevo estado.

**Criterio de Aceptación:** Cada turno del PNJ imprime las cinco cosas: valores de todas las acciones, acción elegida, nodos, tiempo y resultado del dado.

---

### [FASE 5] Fin de partida y registro

**Descripción:** Mostrar el resultado final y guardar un registro de la partida, útil para el árbol manual del informe.

**Subtareas (Checklist):**
- [ ] Mostrar quién ganó (o empate) y por qué (0 PV, cruce del puente, captura, ruido, fin de turnos).
- [ ] Guardar el registro de la partida (semilla, estados, acciones, tiradas, valores) en `resultados/partidas/`.
- [ ] Ofrecer jugar otra partida.

**Criterio de Aceptación:** Al terminar se muestra el motivo del final y queda un archivo con todos los turnos que permite reconstruir la partida.

---

## FASE 6 — Módulo de experimentos (20 % de la nota)

### [FASE 6] Simulador de partidas automáticas

**Descripción:** Crear `src/experimentos/simulador.py` que juega una partida entre dos agentes cualesquiera, con semilla, sin interfaz.

**Subtareas (Checklist):**
- [ ] Función `jugar(juego, agente_persona, agente_pnj, semilla) -> utilidad final`.
- [ ] Tiradas de dado con el generador con semilla, muestreando sobre las probabilidades exactas.
- [ ] Función para correr N partidas y devolver conteos de victorias, empates y derrotas, y el promedio.
- [ ] Guardar resultados en CSV/JSON en `resultados/`.
- [ ] Mostrar el progreso en consola.

**Criterio de Aceptación:** Con la misma semilla, N partidas dan siempre los mismos totales; el simulador no contiene ninguna regla del juego.

---

### [FASE 6] Experimento 1: valor del estado inicial y de las primeras acciones

**Descripción:** Para `[OPCIÓN A]` y `[OPCIÓN B]`, calcular el valor exacto del estado inicial y el valor de cada primera acción posible de la persona. Responder: ¿qué le conviene hacer a la persona? ¿Quién tiene ventaja?

**Subtareas (Checklist):**
- [ ] Script `exp1_valores_iniciales.py` que calcula `V(s0)` con búsqueda completa.
- [ ] Calcular el valor de cada primera acción de la persona (nodo MIN raíz) en orden de la tabla.
- [ ] Reportar nodos recorridos y tiempo del cálculo.
- [ ] Tabla con: acción, valor exacto (fracción), valor decimal.
- [ ] Identificar la mejor primera acción para la persona (la de menor valor).
- [ ] Interpretar el signo de `V(s0)`: positivo = ventaja del PNJ; negativo = ventaja de la persona; 0 = equilibrado.

**Criterio de Aceptación:** Para cada opción elegida existe una tabla guardada en `resultados/` con todas las primeras acciones, el valor del estado inicial y una respuesta escrita a las dos preguntas apoyada en esos números.

---

### [FASE 6] Experimento 2: minimax contra minimax (al menos 10 000 partidas)

**Descripción:** Para `[OPCIÓN A]` y `[OPCIÓN B]`, jugar al menos 10 000 partidas de PNJ minimax contra persona minimax (que escoge la acción de menor valor) y comprobar que el promedio de los resultados se acerca a `V(s0)`.

**Subtareas (Checklist):**
- [ ] Script `exp2_minimax_vs_minimax.py` con parámetro de número de partidas (mínimo 10 000) y semilla.
- [ ] Contar victorias del PNJ (+1), empates (0) y victorias de la persona (−1).
- [ ] Calcular el promedio, la desviación estándar y el intervalo de confianza del 95 % (`promedio ± 1,96 · desviación / √N`).
- [ ] Comparar con `V(s0)` del experimento 1: diferencia absoluta y si `V(s0)` cae dentro del intervalo.
- [ ] Gráfica opcional del promedio acumulado contra el número de partidas, con una línea horizontal en `V(s0)`.
- [ ] Guardar la tabla de resultados.

**Criterio de Aceptación:** Hay al menos 10 000 partidas por opción; la tabla muestra conteos, promedio, intervalo y `V(s0)`; el informe explica por qué el promedio se acerca al valor (ley de los grandes números) y comenta la diferencia observada.

---

### [FASE 6] Experimento 3: torneo de agentes (1 000 partidas por combinación)

**Descripción:** Para `[OPCIÓN A]` y `[OPCIÓN B]`, enfrentar tres PNJ (minimax, voraz, al azar) contra dos personas simuladas (al azar y voraz). Son 6 combinaciones por opción, 1 000 partidas cada una (12 combinaciones y 12 000 partidas en total).

**Subtareas (Checklist):**
- [ ] Script `exp3_torneo_agentes.py` que recorre las 6 combinaciones por opción.
- [ ] Combinaciones: PNJ minimax / voraz / azar × persona azar / voraz.
- [ ] 1 000 partidas por combinación con semillas fijas y documentadas.
- [ ] Reportar por combinación: victorias del PNJ, empates y derrotas del PNJ (cantidad y porcentaje).
- [ ] Reportar el promedio de utilidad por combinación.
- [ ] Tabla resumen por opción (filas: PNJ; columnas: persona).
- [ ] Gráfica opcional de barras apiladas (victorias, empates, derrotas).
- [ ] Redactar la explicación de las diferencias: por qué minimax supera al voraz y al azar, cuándo el voraz se acerca a minimax y cuándo falla (ejemplo: daño contra curación en el ejemplo 3.1).

**Criterio de Aceptación:** Existen las 12 tablas de resultados (6 por opción) con 1 000 partidas cada una; el informe explica las diferencias citando números concretos de las tablas.

---

### [FASE 6] Reproducibilidad de los experimentos

**Descripción:** Que cualquier persona pueda repetir los tres experimentos y obtener los mismos números.

**Subtareas (Checklist):**
- [ ] Un comando por experimento documentado en el README.
- [ ] Un comando que corre los tres experimentos de las dos opciones.
- [ ] Guardar la semilla, la fecha y la versión del código junto con cada resultado.

**Criterio de Aceptación:** Otro integrante, en otro computador, corre los comandos del README y obtiene exactamente los mismos números del informe.

---

## FASE 7 — Informe escrito

### [FASE 7] Estructura del informe y secciones descriptivas

**Descripción:** Armar el informe con las secciones exigidas por el entregable 8.2.

**Subtareas (Checklist):**
- [ ] Portada: universidad, curso, integrantes, grupo 51, fecha.
- [ ] Opciones elegidas (`[OPCIÓN A]` y `[OPCIÓN B]`) y motivo de la elección.
- [ ] Decisiones de interpretación de reglas (desde la Fase 0).
- [ ] Arquitectura del código: los cuatro módulos y cómo se comunican.
- [ ] Explicación del algoritmo Expectiminimax con la fórmula del enunciado, y por qué no hay poda, corte ni evaluación.
- [ ] Explicación de la caché y por qué no cambia los valores.

**Criterio de Aceptación:** El informe tiene todas las secciones con contenido real y cada decisión de reglas aparece explicada.

---

### [FASE 7] Representación del estado

**Descripción:** Describir, para cada opción elegida, qué campos forman el estado y por qué son suficientes para decidir.

**Subtareas (Checklist):**
- [ ] Tabla de campos del estado por opción (nombre, tipo, rango de valores, significado).
- [ ] Explicar por qué se incluye el turno.
- [ ] Explicar por qué se incluyen las acciones de un solo uso (poción, drenar) o tesoros recogidos, según la opción.
- [ ] Ejemplo del estado inicial escrito con esa representación.

**Criterio de Aceptación:** Con solo leer la tabla se puede reconstruir cualquier situación del juego, y el estado inicial coincide con el enunciado.

---

### [FASE 7] Nodos de azar y sus probabilidades

**Descripción:** Listar, para cada opción elegida, todas las acciones con dado, sus ramas y sus probabilidades exactas, incluyendo las ramas agrupadas.

**Subtareas (Checklist):**
- [ ] Tabla por acción: dado usado, ramas, probabilidad de cada rama.
- [ ] Explicar la agrupación de resultados que dejan el mismo estado (ejemplo: «sale 4, 5 o 6» = una rama de 1/2).
- [ ] Mostrar casos donde el escudo agrupa ramas (Opción 1) o donde el ruido agrupa ramas (Opción 3), según corresponda.
- [ ] Indicar las acciones sin dado (una sola rama con probabilidad 1).

**Criterio de Aceptación:** Todas las acciones con dado aparecen; las probabilidades de cada acción suman 1; coinciden con las del código.

---

### [FASE 7] Árbol manual de los dos últimos turnos de una partida real

**Descripción:** Tomar una partida real jugada en la consola (con semilla guardada) y calcular **a mano** el árbol de los turnos 5 y 6 (MIN de la persona en el turno 5 y MAX del PNJ en el turno 6, con sus nodos de azar).

**Subtareas (Checklist):**
- [ ] Jugar una partida real por opción y guardar el registro con su semilla.
- [ ] Tomar el estado al inicio del turno 5.
- [ ] Dibujar el nodo MIN (persona, turno 5) con todas sus acciones legales.
- [ ] Bajo cada acción, dibujar el nodo de AZAR con sus ramas y probabilidades.
- [ ] Para cada estado resultante, dibujar el nodo MAX (PNJ, turno 6) con sus acciones y sus nodos de AZAR.
- [ ] Poner la utilidad (+1, 0, −1) en cada hoja.
- [ ] Calcular hacia arriba: AZAR = suma ponderada, MAX = mayor, MIN = menor.
- [ ] Marcar la acción elegida en cada nodo, aplicando el desempate por orden de la tabla.
- [ ] Comparar con lo que mostró el programa en esa partida (valores por acción) y confirmar que coinciden.
- [ ] Dibujar el árbol (a mano escaneado, o en formato de texto como el ejemplo 3.1, o con una herramienta de diagramas).

**Criterio de Aceptación:** Hay un árbol completo de los dos últimos turnos de una partida real con todos los valores calculados a mano, y los valores coinciden exactamente con los que imprimió el programa.

---

### [FASE 7] Resultados de los experimentos: tablas y análisis

**Descripción:** Pasar al informe las tablas de los tres experimentos con su análisis.

**Subtareas (Checklist):**
- [ ] Experimento 1: tabla de valores de las primeras acciones y `V(s0)`; respuesta a «¿qué le conviene a la persona?» y «¿quién tiene ventaja?».
- [ ] Experimento 2: tabla con conteos, promedio, intervalo de confianza y `V(s0)`; gráfica de convergencia si existe; análisis de la cercanía.
- [ ] Experimento 3: tabla 3 × 2 por opción con victorias, empates y derrotas; análisis de las diferencias entre agentes.
- [ ] Comparar las dos opciones entre sí (cuál está más equilibrada, en cuál pesa más el azar).

**Criterio de Aceptación:** Cada tabla tiene título, unidades y fuente (comando y semilla); cada afirmación del análisis cita un número de las tablas.

---

### [FASE 7] Conclusiones

**Descripción:** Cerrar el informe con conclusiones apoyadas en los datos.

**Subtareas (Checklist):**
- [ ] Conclusión sobre el equilibrio de cada opción según `V(s0)`.
- [ ] Conclusión sobre la convergencia del experimento 2.
- [ ] Conclusión sobre minimax frente a voraz y azar (maximizar la probabilidad de ganar frente a maximizar el efecto inmediato).
- [ ] Limitaciones (tamaño del árbol, tiempo, interpretaciones de reglas).
- [ ] Revisión de ortografía y formato.

**Criterio de Aceptación:** Cada conclusión menciona el experimento y el dato que la sostiene; ningún integrante encuentra una conclusión sin respaldo.

---

## FASE 8 — Entrega y sustentación

### [FASE 8] README con instrucciones de ejecución

**Descripción:** Documentar cómo instalar, jugar y correr los experimentos (entregable 8.1).

**Subtareas (Checklist):**
- [ ] Requisitos (versión de Python) e instalación.
- [ ] Cómo jugar cada opción con y sin semilla.
- [ ] Cómo correr cada experimento y dónde quedan los resultados.
- [ ] Cómo correr las pruebas.
- [ ] Descripción breve de la arquitectura.

**Criterio de Aceptación:** Un compañero que no participó sigue el README desde cero en un computador limpio y logra jugar y correr los tres experimentos sin ayuda.

---

### [FASE 8] Revisión final contra la rúbrica

**Descripción:** Revisar punto por punto la tabla 0.2 y la rúbrica antes de entregar.

**Subtareas (Checklist):**
- [ ] Reglas del juego (25 %): reglas completas, solo acciones legales y finales correctos en ambas opciones.
- [ ] Minimax (55 %): MAX, MIN y AZAR correctos, probabilidades exactas, búsqueda hasta el final, desempate por orden de tabla.
- [ ] Experimentos (20 %): los tres experimentos con conclusiones apoyadas en datos.
- [ ] Restricciones: sin librerías de juegos, sin estimación por simulación en la IA, sin corte ni evaluación, módulos separados.
- [ ] Todas las pruebas automáticas pasan.
- [ ] Informe completo y exportado a PDF.

**Criterio de Aceptación:** Todas las filas de la tabla 0.2 están marcadas como cumplidas, con la tarjeta que lo demuestra.

---

### [FASE 8] Preparar la sustentación

**Descripción:** El equipo jugará una partida en vivo y explicará una decisión del PNJ. Todos deben poder explicar cualquier parte del código; no responder puede llevar a nota 0.

**Subtareas (Checklist):**
- [ ] Elegir una semilla de demostración con una decisión interesante del PNJ (por ejemplo, una acción que hace menos daño pero da más probabilidad de ganar).
- [ ] Ensayar la explicación de esa decisión usando los valores que imprime la consola.
- [ ] Rotación: cada integrante explica un módulo que **no** programó (lógica, motor, consola, experimentos).
- [ ] Lista de preguntas probables y sus respuestas: ¿por qué profundidad 6?, ¿qué es un nodo de azar?, ¿cómo se agrupan ramas?, ¿por qué la caché no es poda?, ¿cómo se desempata?, ¿qué hace el voraz?
- [ ] Ensayo completo cronometrado al menos una vez.

**Criterio de Aceptación:** En el ensayo, cada integrante responde sin ayuda al menos una pregunta de cada módulo y la partida de demostración corre sin errores.

---

### [FASE 8] Entrega final

**Descripción:** Subir código, informe y resultados antes del 12 de diciembre.

**Subtareas (Checklist):**
- [ ] Etiquetar la versión final en git.
- [ ] Verificar que el repositorio incluye código, pruebas, README, resultados e informe en PDF.
- [ ] Entregar en la plataforma del curso dentro del plazo.

**Criterio de Aceptación:** La entrega está registrada antes de la fecha límite y el contenido descargado coincide con la versión etiquetada.

---

## 4. Riesgos y cómo mitigarlos

| Riesgo | Mitigación |
|---|---|
| El árbol completo es lento en Python para 10 000 partidas | Caché de estados con prueba de equivalencia (Fase 3). |
| Errores de redondeo en probabilidades | Usar `fractions.Fraction` en todo el motor. |
| Interpretaciones distintas de las reglas entre integrantes | Archivo de decisiones de reglas (Fase 0) con pruebas asociadas. |
| Falta el mapa de salas de la Opción 3 en el texto | Transcribir la figura antes de elegirla, o escoger Opción 1 + Opción 2. |
| Un integrante no domina parte del código | Revisión cruzada en cada tarjeta y rotación en el ensayo de sustentación. |
| El árbol manual no coincide con el programa | Elegir la partida pronto (Fase 7) y usarla como prueba automática en la Fase 3. |
