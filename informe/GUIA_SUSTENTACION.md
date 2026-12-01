# Guía de sustentación

En la sustentación el equipo juega una partida y explica una decisión del PNJ. Cualquier integrante debe poder explicar cualquier parte del código; no responder puede llevar a nota 0.

## 1. Antes de empezar

```
python -m unittest discover -s tests -t .
```

Deben pasar las 175 pruebas. Tener abiertos `informe/INFORME.pdf` (secciones 6 y 7) y este documento.

## 2. Partida de demostración

Se usa la misma partida del árbol manual del informe (sección 6.1), así que todos los valores ya están calculados a mano.

```
python -m src.consola.main --opcion 1 --semilla 5
```

| Turno | Qué escribir | Qué señalar en pantalla |
|---|---|---|
| 1 | `4` (Poción) | La persona solo ve acciones legales. La poción no cura nada con 12 PV; el experimento 1 muestra que es la peor apertura (67/128). |
| 2 | (PNJ) | Valor de cada acción, acción elegida, nodos (unos 58 000) y tiempo. El nigromante escoge **Rayo** (67/128) aunque la Maldición hace más daño en promedio (3 contra 2,5): no busca daño, sino probabilidad de ganar. |
| 3 | `2` (Golpe sagrado) | Resultado del dado d6 = 6: hace 6 de daño. |
| 4 | (PNJ) | Escoge **Drenar vida** (+1/4): daña y cura a la vez. Los nodos bajan a menos de 1 000 porque quedan menos turnos. |
| 5 | `3` (Escudo) | Según el árbol del informe, lo mejor era Golpe sagrado (−3/8); el Escudo vale 0. |
| 6 | (PNJ) | **Decisión para explicar:** Rayo −1, Maldición 0, Escudo −1. Escoge Maldición. |

Si se quiere mostrar que la semilla repite la partida, se juega dos veces con las mismas entradas.

Alternativa con la Opción 3: `python -m src.consola.main --opcion 3 --semilla 0`, jugando `1`, `4`, `4` (sección 6.2 del informe).

## 3. Cómo explicar la decisión del turno 6

1. **Estado:** paladín 8 PV con escudo, nigromante 6 PV, último turno. Después de esta acción gana quien tenga más PV.
2. **Es un nodo MAX:** juega el PNJ y escoge la acción de mayor valor. El valor es +1 si gana el PNJ, −1 si gana la persona y 0 si empatan.
3. **Cada acción es un nodo de AZAR:**
   - **Rayo:** el escudo resta 3. Con d4 = 1, 2 o 3 no hace daño (probabilidad 3/4) y con d4 = 4 hace 1 (1/4). El paladín queda con 8 o 7 PV, más que 6: siempre pierde, **−1**.
   - **Maldición:** con d6 de 4 o más (1/2) hace 6 − 3 = 3 de daño; el paladín queda con 5 contra 6 y gana el nigromante, +1. Si falla (1/2), el paladín sigue con 8 y gana, −1. Valor: 1/2·(+1) + 1/2·(−1) = **0**.
   - **Escudo:** no hace daño, 8 contra 6: **−1**.
4. **MAX = 0:** escoge Maldición, la única acción con alguna posibilidad de ganar.
5. **Mismo principio que el ejemplo 3.1 del enunciado:** el PNJ no maximiza el daño, sino la probabilidad de ganar.

## 4. Mapa del código: dónde está cada cosa

| Pregunta típica | Archivo y función |
|---|---|
| ¿Dónde está la fórmula de minimax? | `src/ia/expectiminimax.py`: `Expectiminimax.valor` (MAX, MIN y terminales) y `valor_de_accion` (nodo de AZAR) |
| ¿Dónde se desempata? | `Expectiminimax.decidir`: `next(a for a, v in valores if v == mejor)` toma la primera |
| ¿Dónde se cuentan los nodos y el tiempo? | `ContadorNodos` y `decidir` (`time.perf_counter`) |
| ¿Dónde se agrupan las ramas iguales? | `src/juego/contrato.py`: `agrupar`, usado por `Juego.ramas` |
| ¿Dónde se valida que las probabilidades sean exactas? | `contrato.py`: `validar_distribucion` (exige `Fraction` y suma exacta 1) |
| ¿Dónde se tira el dado en una partida real? | `src/juego/dados.py`: `Dado.elegir` (solo lo usan la consola y los experimentos) |
| ¿Dónde están las reglas de la cripta? | `src/juego/opcion1_cripta.py`: `acciones_legales`, `resultados`, `recibir_dano`, `es_terminal`, `utilidad` |
| ¿Dónde están las reglas de la guarida? | `src/juego/opcion3_guarida.py`: `MAPA`, `TESOROS`, `A_DOS_PASOS`, `llegar`, `resultados` |
| ¿Cómo juega el voraz? | `src/ia/agentes.py`: `AgenteVoraz.puntuaciones`, con `efecto_inmediato` de cada opción |
| ¿Cómo se garantiza la separación de módulos? | `tests/test_arquitectura.py` |
| ¿Dónde están los experimentos? | `src/experimentos/exp1_*.py`, `exp2_*.py`, `exp3_*.py` y `simulador.py` |

## 5. Rotación: cada integrante explica algo que no programó

| Integrante | Explica |
|---|---|
| _Nombre 1_ | Motor Expectiminimax y la decisión del turno 6 |
| _Nombre 2_ | Reglas de una opción, representación del estado y nodos de azar |
| _Nombre 3_ | Experimentos y sus conclusiones |

Ensayar al menos una vez cambiando los papeles.

## 6. Preguntas probables y respuestas

**¿Por qué se puede recorrer el árbol completo?**
La partida dura como máximo 6 turnos y hay pocas acciones por turno. Desde el estado inicial de la cripta son 634 631 nodos (unos 12 s); la primera decisión del PNJ en la consola toma entre 1 y 2 segundos.

**¿Qué es un nodo de azar y cómo se calcula?**
Representa el dado después de escoger una acción. Su valor es la suma de los valores de sus ramas multiplicados por su probabilidad exacta, por ejemplo 1/2·(+1) + 1/2·(−1) = 0.

**¿Por qué se agrupan las ramas?**
Si dos resultados del dado dejan el mismo estado, su valor es el mismo, así que se suman sus probabilidades y se calcula una sola vez. Ejemplo: «d6 de 4 o más» es una rama de 1/2 en lugar de tres de 1/6.

**¿La profundidad cuenta los nodos de azar?**
No. La profundidad cuenta turnos (MAX y MIN); los nodos de azar están entre turnos.

**¿Por qué `Fraction` y no `float`?**
El enunciado exige probabilidades exactas, y con `Fraction` los valores dan exactamente 1/2, −3/8, etc., sin errores de redondeo. Por eso el desempate funciona: dos valores iguales son exactamente iguales.

**¿La caché no es una forma de poda?**
No. La poda deja de explorar ramas; la caché guarda el valor exacto de un estado ya calculado y lo reutiliza si se vuelve a llegar a él por otro camino. El valor de un estado no depende del camino, así que el resultado es idéntico; una prueba lo verifica en todos los estados. La consola no usa caché por defecto, para mostrar los nodos reales.

**¿Cómo se desempata?**
`acciones_legales` devuelve las acciones en el orden de las tablas del enunciado, y `decidir` toma la primera que alcanza el mejor valor.

**¿Qué cuenta como nodo recorrido?**
Cada nodo MAX, MIN, de AZAR y cada hoja (terminal) que el motor visita.

**¿Cómo se asegura que la IA no simule dados ni use una función de evaluación?**
El motor solo usa `ramas`, que devuelve probabilidades exactas, y una prueba de arquitectura falla si importa `random`, llama a funciones que tiran el dado o usa `efecto_inmediato`.

**¿Qué hace el agente voraz?**
Puntúa cada acción por el valor esperado de su efecto inmediato: diferencia de PV en la cripta; tesoro menos ruido (pícaro) o acercamiento (guardián) en la guarida. Si una rama termina la partida, vale ±1000. No mira la respuesta del rival.

**¿Por qué el promedio del experimento 2 no da exactamente V(s0)?**
Porque los dados son aleatorios. El valor esperado es V(s0), pero con 10 000 partidas el error estándar es de unos 0,01, y V(s0) queda dentro del intervalo de confianza del 95 % en ambas opciones.

**¿Quién tiene ventaja y qué le conviene a la persona al inicio?**
El PNJ, levemente: +0,026 en la cripta y +0,056 en la guarida. Al paladín le conviene Golpe sagrado; al pícaro, Caminar a la sala 2 o Correr a la sala 4.

**¿Por qué el guardián voraz pierde el 98 % contra el pícaro voraz?**
Se acerca al pícaro donde está en ese momento, y el pícaro se aleja en su turno; en cada turno del guardián quedan a 2 salas, así que nunca puede atrapar ni lanzar la red.

**¿Qué pasa si el profesor interpreta una regla de otra forma?**
Cada interpretación está en `informe/decisiones_de_reglas.md` y en un solo lugar del código, con su prueba. Por ejemplo, si el escudo sí se gastara con una Maldición fallida, se cambia la condición `dano > 0` en `recibir_dano`.

**¿Cómo se repite una partida?**
Con la misma semilla (`--semilla N`) y las mismas jugadas de la persona: los dados salen igual y el PNJ es determinista.

## 7. Lista para el día de la sustentación

- [ ] Las pruebas pasan en el computador que se va a usar.
- [ ] La partida de demostración se jugó al menos una vez ese día.
- [ ] El PDF del informe está abierto en las secciones 6 y 7.
- [ ] Cada integrante repasó la sección 6 de esta guía.
