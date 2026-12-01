# Revisión final contra el enunciado y la rúbrica

Revisión hecha el 1 de diciembre de 2026 sobre el commit `b1df1f0`, más los cambios de la Fase 8. Resultado: **175 pruebas automáticas pasan**. Un clon limpio del repositorio, siguiendo solo el README, juega la partida del informe y reproduce los mismos números de los experimentos.

## Requisitos del juego (sección 7.1)

| # | Requisito | Estado | Evidencia |
|---|---|---|---|
| 1 | Partida completa contra el PNJ, con las reglas de la opción y solo acciones legales | Cumplido | `src/juego/opcion1_cripta.py`, `src/juego/opcion3_guarida.py`; la consola solo ofrece `acciones_legales` y `aplicar` rechaza cualquier otra. Pruebas: `test_opcion1_cripta.py`, `test_opcion3_guarida.py`, `test_propiedades_juegos.py` (todos los estados alcanzables). |
| 2 | En cada turno: estado, acción elegida y resultado del dado | Cumplido | `src/consola/main.py`; prueba `test_partida_completa_muestra_todo_lo_exigido`. |
| 3 | El PNJ aplica minimax con decisiones aleatorias hasta el final de la partida | Cumplido | `src/ia/expectiminimax.py`; pruebas en `test_expectiminimax.py`. |
| 4 | En cada turno del PNJ: valor de cada acción, la elegida, nodos recorridos y tiempo; empate → la primera de la tabla | Cumplido | `Consola.turno_pnj`; pruebas `test_ejemplo_del_enunciado_en_pantalla` y `PruebasDesempate`. |
| 5 | Semilla configurable para repetir una partida | Cumplido | `--semilla N` o por menú; prueba `test_misma_semilla_y_mismas_jugadas_dan_la_misma_partida`. |
| 6 | Interfaz de consola | Cumplido | `python -m src.consola.main`. |

## Restricciones (sección 7.2)

| Restricción | Estado | Evidencia |
|---|---|---|
| Sin librerías que resuelvan juegos | Cumplido | `src/` solo usa la librería estándar; `test_no_hay_dependencias_prohibidas` lo verifica. (`herramientas/exportar_pdf.py` usa `markdown` solo para generar el PDF y no forma parte del juego.) |
| Probabilidades exactas, sin estimar lanzando dados | Cumplido | `Fraction` en todo el motor; el motor no puede importar `random` ni llamar a `aplicar`, `elegir` o `tirar` (`test_motor_no_puede_muestrear_dados`). |
| Sin corte por profundidad ni función de evaluación | Cumplido | `test_el_motor_no_tiene_parametros_de_profundidad_ni_evaluacion`, `test_motor_no_puede_usar_funcion_de_evaluacion`, `test_recorre_todas_las_hojas_del_ultimo_turno`. |
| Lógica, IA e interfaz separadas | Cumplido | Cuatro paquetes en `src/`; `tests/test_arquitectura.py`. |

## Experimentos (sección 7.3)

| # | Experimento | Estado | Evidencia |
|---|---|---|---|
| 1 | Valor del estado inicial y de cada primera acción; qué conviene y quién tiene ventaja | Cumplido | `resultados/exp1_opcion1.md`, `resultados/exp1_opcion3.md`; informe, sección 7.1. |
| 2 | Minimax contra minimax, al menos 10 000 partidas; el promedio se acerca a V(s0) | Cumplido | `resultados/exp2_opcion*.md` y `_convergencia.csv`; informe, sección 7.2. V(s0) dentro del intervalo del 95 % en ambas opciones. |
| 3 | PNJ minimax, voraz y azar contra persona azar y voraz, 1 000 partidas por combinación; victorias, empates, derrotas y explicación | Cumplido | `resultados/exp3_opcion*.md`; informe, sección 7.3. |

## Entregables (sección 8)

| # | Entregable | Estado | Evidencia |
|---|---|---|---|
| 1 | Código fuente con instrucciones para ejecutar el juego y los experimentos | Cumplido | `README.md`, verificado con un clon limpio. |
| 2 | Informe: opción, estado, nodos de azar, árbol manual de los dos últimos turnos de una partida real, resultados y conclusiones | Cumplido, falta la portada | `informe/INFORME.md` e `informe/INFORME.pdf`. **Pendiente:** escribir los nombres de los integrantes y volver a exportar el PDF. |
| 3 | Sustentación: jugar una partida, explicar una decisión del PNJ y que todos dominen el código | En preparación | `informe/GUIA_SUSTENTACION.md`. **Pendiente:** ensayo del equipo. |

## Rúbrica (sección 9)

| Criterio | % | Qué se revisa | Estado |
|---|---|---|---|
| Reglas del juego | 25 | Reglas completas, acciones legales y finales correctos | Cumplido. Cada regla y cada final tienen prueba; las propiedades comunes se revisan en los 4 114 estados de la cripta y los 1 901 de la guarida. |
| Minimax con decisiones aleatorias | 55 | MAX, MIN y azar correctos, probabilidades exactas, búsqueda hasta el final | Cumplido. Reproduce el ejemplo 3.1 del enunciado, árboles calculados a mano de ambas opciones y la convergencia del experimento 2. |
| Experimentos y análisis | 20 | Los tres experimentos, con conclusiones apoyadas en datos | Cumplido. Cada afirmación del análisis cita un número de las tablas. |

## Pendientes antes de entregar

- [ ] Escribir los nombres de los integrantes en la portada de `informe/INFORME.md`.
- [ ] Volver a exportar el PDF: `python -m pip install markdown` y luego `python herramientas/exportar_pdf.py`.
- [ ] Confirmar con el profesor las interpretaciones marcadas «por confirmar» en `informe/decisiones_de_reglas.md`. Si alguna cambia, hay que ajustar la regla, volver a correr las pruebas y los experimentos, y actualizar el informe.
- [ ] Ensayar la sustentación con `informe/GUIA_SUSTENTACION.md`.
- [ ] Hacer el commit final, etiquetar la versión y entregar antes del 12 de diciembre.
