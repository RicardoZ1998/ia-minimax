"""Experimento 2: minimax contra minimax; el promedio debe acercarse al valor inicial.

La persona también usa minimax: escoge la acción de menor valor.

Uso:
    python -m src.experimentos.exp2_minimax_vs_minimax [--opcion 1|3] [--partidas 10000] [--semilla 2026]
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB argparse: lee los parámetros de la línea de comandos (--opcion, --partidas, --semilla).
import argparse
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path
# LIB typing.Callable: solo anotación de tipos.
from typing import Callable

# Agente que usa Expectiminimax (juega tanto de persona como de PNJ).
from ..ia.agentes import AgenteMinimax
# Motor Expectiminimax (para calcular el valor inicial exacto).
from ..ia.expectiminimax import Expectiminimax
# Clase base Juego (solo para anotar tipos).
from ..juego.contrato import Juego
# Diccionario de opciones disponibles (1 y 3).
from ..juego.opciones import OPCIONES
# Funciones de apoyo para guardar y formatear resultados.
from .reporte import (
    # Carpeta de resultados por defecto.
    CARPETA_RESULTADOS,
    # Guarda .json y .md.
    guardar,
    # Metadatos del experimento.
    metadatos,
    # Opciones a correr.
    opciones_a_correr,
    # Pie con fecha y parámetros.
    pie_de_metadatos,
    # Formatea porcentajes.
    porcentaje,
    # Construye tablas Markdown.
    tabla_markdown,
)
# Funciones para simular y resumir partidas.
from .simulador import correr_partidas, promedios_acumulados, resumir

# Número mínimo de partidas que pide el enunciado.
# [C1] MODIFICABLE: si se requiere otro mínimo/por defecto de partidas, se cambia el 10_000.
PARTIDAS_MINIMAS = 10_000
# Cortes de partidas que se muestran en la tabla de convergencia.
# [C2] MODIFICABLE: si se requieren otros puntos de la tabla de convergencia, se editan estos números.
CORTES_DE_CONVERGENCIA = (100, 500, 1_000, 2_000, 5_000, 10_000, 20_000, 50_000)


# Calcula el experimento 2 para un juego.
def experimento2(juego: Juego, codigo: str, partidas: int, semilla: int,
                 salida: Callable[[str], None] = print) -> dict:
    # Valor exacto del estado inicial V(s0) calculado con Expectiminimax (con caché para ir más rápido).
    valor_inicial = Expectiminimax(juego, usar_cache=True).valor(juego.estado_inicial())
    # Un solo agente minimax que juega ambos roles.
    agente = AgenteMinimax(usar_cache=True)
    # Juega todas las partidas con minimax contra minimax.
    resultados = correr_partidas(
        # Juego, persona, PNJ, número de partidas y semilla.
        juego, agente, agente, partidas, semilla,
        # Función que muestra "X/Y partidas" a medida que avanza.
        lambda hechas, total: salida(f"  {hechas}/{total} partidas"),
    )
    # Resumen estadístico (promedio, desviación, intervalo de confianza...).
    resumen = resumir(resultados)
    # Diferencia entre el promedio observado y el valor teórico V(s0).
    diferencia = resumen.promedio - float(valor_inicial)
    # Promedios acumulados cada 100 partidas (para la gráfica de convergencia).
    acumulados = promedios_acumulados(resultados, cada=100)
    # Devuelve el diccionario con todos los datos del experimento.
    return {
        # Número de opción.
        "opcion": codigo,
        # Nombre del juego.
        "juego": juego.nombre,
        # Semilla usada.
        "semilla": semilla,
        # V(s0) exacto como texto.
        "valor_inicial": str(valor_inicial),
        # V(s0) como decimal.
        "valor_inicial_decimal": float(valor_inicial),
        # Resumen estadístico como diccionario.
        "resumen": resumen.como_dict(),
        # Diferencia promedio - V(s0).
        "diferencia": diferencia,
        # Diferencia medida en errores estándar (0.0 si el error estándar es 0, para no dividir entre cero).
        "diferencia_en_errores_estandar": (diferencia / resumen.error_estandar
                                           if resumen.error_estandar else 0.0),
        # True si V(s0) cae dentro del intervalo de confianza del 95 %.
        "valor_dentro_del_ic95": resumen.ic95_inferior <= float(valor_inicial) <= resumen.ic95_superior,
        # Lista de puntos de la convergencia.
        "convergencia": [{"partidas": k, "promedio": p} for k, p in acumulados],
    }


# Arma el texto Markdown (tablas) del experimento 2.
def markdown(resultado: dict, juego: Juego, meta: dict) -> str:
    # Resumen estadístico del resultado.
    r = resultado["resumen"]
    # Número de partidas.
    n = r["partidas"]
    # Tabla de conteos de victorias, empates y derrotas.
    conteos = tabla_markdown(
        # Encabezados.
        ["Resultado", "Partidas", "Porcentaje"],
        # Una fila por posible resultado.
        [[f"Gana {juego.nombre_pnj} (+1)", r["gana_pnj"], porcentaje(r["gana_pnj"], n)],
         ["Empate (0)", r["empates"], porcentaje(r["empates"], n)],
         [f"Gana {juego.nombre_persona} (−1)", r["gana_persona"], porcentaje(r["gana_persona"], n)]],
    )
    # Tabla de estadísticas del experimento.
    estadisticas = tabla_markdown(
        # Encabezados.
        ["Medida", "Valor"],
        # Filas de medidas.
        [["Partidas", n],
         ["Valor del estado inicial V(s0)",
          f"{resultado['valor_inicial']} ({resultado['valor_inicial_decimal']:+.4f})"],
         ["Promedio observado", f"{r['promedio']:+.4f}"],
         ["Desviación estándar", f"{r['desviacion']:.4f}"],
         ["Error estándar", f"{r['error_estandar']:.4f}"],
         ["Intervalo de confianza 95 %", f"[{r['ic95_inferior']:+.4f}, {r['ic95_superior']:+.4f}]"],
         ["Diferencia promedio − V(s0)",
          f"{resultado['diferencia']:+.4f} ({resultado['diferencia_en_errores_estandar']:+.2f} errores estándar)"],
         ["¿V(s0) dentro del intervalo?", "Sí" if resultado["valor_dentro_del_ic95"] else "No"]],
    )
    # Diccionario partidas -> promedio acumulado.
    por_partidas = {p["partidas"]: p["promedio"] for p in resultado["convergencia"]}
    # Cortes que sí existen en los datos.
    cortes = [k for k in CORTES_DE_CONVERGENCIA if k in por_partidas]
    # Si el total de partidas no está entre los cortes...
    if n not in cortes:
        # ...lo agrega al final.
        cortes.append(n)
    # Tabla de convergencia.
    convergencia = tabla_markdown(
        # Encabezados.
        ["Partidas jugadas", "Promedio acumulado", "Diferencia con V(s0)"],
        # Una fila por corte.
        [[k, f"{por_partidas[k]:+.4f}", f"{por_partidas[k] - resultado['valor_inicial_decimal']:+.4f}"]
         for k in cortes],
    )
    # Líneas del documento Markdown.
    texto = [
        # Título.
        f"# Experimento 2 — Opción {resultado['opcion']}: {resultado['juego']}",
        # Línea en blanco.
        "",
        # Descripción.
        "Minimax contra minimax (la persona escoge la acción de menor valor).",
        # Línea en blanco.
        "",
        # Tablas de conteos y estadísticas.
        conteos, "", estadisticas, "",
        # Título de la sección de convergencia.
        "## Convergencia del promedio", "",
        # Tabla de convergencia.
        convergencia, "",
        # Nombre del archivo CSV con la serie completa.
        f"La serie completa (cada 100 partidas) está en `exp2_opcion{resultado['opcion']}_convergencia.csv`.",
    ]
    # Une las líneas y agrega el pie con fecha, versión y parámetros.
    return "\n".join(texto) + pie_de_metadatos(meta)


# Guarda la serie de convergencia en un CSV (para graficar en Excel o Python).
def guardar_convergencia(resultado: dict, carpeta: Path | None) -> Path:
    # Ruta del CSV: exp2_opcionN_convergencia.csv.
    ruta = Path(carpeta or CARPETA_RESULTADOS) / f"exp2_opcion{resultado['opcion']}_convergencia.csv"
    # Primera línea: los nombres de las columnas.
    lineas = ["partidas,promedio_acumulado,valor_inicial"]
    # Una línea por punto: partidas, promedio acumulado y valor inicial (6 decimales).
    lineas += [f"{p['partidas']},{p['promedio']:.6f},{resultado['valor_inicial_decimal']:.6f}"
               for p in resultado["convergencia"]]
    # Escribe el archivo.
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    # Devuelve la ruta.
    return ruta


# Función principal del experimento 2.
def main(argv: list[str] | None = None, carpeta: Path | None = None,
         salida: Callable[[str], None] = print) -> list[dict]:
    # LIB argparse.ArgumentParser: define los parámetros que acepta el programa.
    parser = argparse.ArgumentParser(description="Experimento 2: minimax contra minimax.")
    # --opcion: solo 1 o 3; si no se da, corre ambas.
    parser.add_argument("--opcion", choices=list(OPCIONES))
    # --partidas: cantidad de partidas (por defecto 10 000).
    parser.add_argument("--partidas", type=int, default=PARTIDAS_MINIMAS)
    # --semilla: semilla de los dados (por defecto 2026).
    # [C3] MODIFICABLE: si se requiere otra semilla por defecto, se cambia el 2026.
    parser.add_argument("--semilla", type=int, default=2026)
    # LIB argparse.parse_args: lee los argumentos reales (o los de "argv" si vienen de pruebas).
    argumentos = parser.parse_args(argv)
    # Si piden menos partidas del mínimo del enunciado...
    if argumentos.partidas < PARTIDAS_MINIMAS:
        # ...solo se avisa (no se bloquea).
        salida(f"Aviso: el enunciado pide al menos {PARTIDAS_MINIMAS} partidas.")

    # Lista de resultados de cada opción.
    resultados = []
    # Recorre la(s) opción(es) a correr.
    for codigo in opciones_a_correr(argumentos.opcion):
        # Crea el juego de esa opción.
        juego = OPCIONES[codigo]()
        # Avisa que empieza.
        salida(f"Experimento 2, opción {codigo} ({juego.nombre}): {argumentos.partidas} partidas...")
        # Calcula el experimento.
        resultado = experimento2(juego, codigo, argumentos.partidas, argumentos.semilla, salida)
        # Metadatos: fecha, versión del código y parámetros.
        meta = metadatos(opcion=codigo, partidas=argumentos.partidas, semilla=argumentos.semilla)
        # Texto Markdown con las tablas.
        texto = markdown(resultado, juego, meta)
        # Guarda exp2_opcionN.json y exp2_opcionN.md.
        guardar({"metadatos": meta, **resultado}, texto, f"exp2_opcion{codigo}", carpeta)
        # Guarda el CSV de convergencia.
        guardar_convergencia(resultado, carpeta)
        # Muestra el texto en pantalla.
        salida(texto)
        # Guarda el resultado en la lista.
        resultados.append(resultado)
    # Devuelve todos los resultados.
    return resultados


# Solo se ejecuta si el archivo se corre directamente, no si se importa.
if __name__ == "__main__":
    # Arranca el experimento.
    main()
