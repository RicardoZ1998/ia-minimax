"""Experimento 1: valor del estado inicial y de cada primera acción de la persona.

Uso:
    python -m src.experimentos.exp1_valores_iniciales [--opcion 1|3] [--cache]
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB argparse: lee los parámetros de la línea de comandos (--opcion, --cache).
import argparse
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path
# LIB typing.Callable: solo anotación de tipos.
from typing import Callable

# Motor Expectiminimax.
from ..ia.expectiminimax import Expectiminimax
# Clase base Juego (solo para anotar tipos).
from ..juego.contrato import Juego
# Diccionario de opciones disponibles (1 y 3).
from ..juego.opciones import OPCIONES
# Funciones de apoyo para guardar y formatear resultados.
from .reporte import guardar, metadatos, opciones_a_correr, pie_de_metadatos, tabla_markdown


# Dice quién tiene ventaja según el signo del valor del estado inicial.
def quien_tiene_ventaja(juego: Juego, valor) -> str:
    # Valor positivo: ventaja del PNJ.
    if valor > 0:
        # Nombre del PNJ.
        return f"{juego.nombre_pnj} (PNJ)"
    # Valor negativo: ventaja de la persona.
    if valor < 0:
        # Nombre de la persona.
        return f"{juego.nombre_persona} (persona)"
    # Valor 0: equilibrado.
    return "Nadie: el juego está equilibrado"


# Calcula el experimento 1 para un juego: valor inicial y valor de cada primera acción.
def experimento1(juego: Juego, codigo: str, usar_cache: bool = False) -> dict:
    # Crea el motor y decide en el estado inicial (recorre el árbol completo).
    decision = Expectiminimax(juego, usar_cache=usar_cache).decidir(juego.estado_inicial())
    # Acciones cuyo valor es igual al mejor valor (puede haber varias empatadas).
    mejores = [juego.describir_accion(a) for a, v in decision.valores if v == decision.valor]
    # Devuelve un diccionario con todos los datos del experimento.
    return {
        # Número de opción.
        "opcion": codigo,
        # Nombre del juego.
        "juego": juego.nombre,
        # Valor exacto del estado inicial, como texto ("1/2").
        "valor_inicial": str(decision.valor),
        # Valor del estado inicial como decimal.
        "valor_inicial_decimal": float(decision.valor),
        # Quién tiene la ventaja.
        "ventaja": quien_tiene_ventaja(juego, decision.valor),
        # Lista con el valor exacto y decimal de cada primera acción.
        "acciones": [
            # Un diccionario por acción.
            {"accion": juego.describir_accion(a), "valor": str(v), "decimal": float(v)}
            # Recorre todas las acciones con su valor.
            for a, v in decision.valores
        ],
        # Acción escogida.
        "mejor_accion": juego.describir_accion(decision.accion),
        # Todas las acciones empatadas en el mejor valor.
        "mejores_acciones": mejores,
        # Nodos recorridos por tipo.
        "nodos": {"total": decision.nodos.total, "max": decision.nodos.max,
                  "min": decision.nodos.min, "azar": decision.nodos.azar,
                  "terminal": decision.nodos.terminal},
        # Tiempo en segundos.
        "segundos": decision.segundos,
    }


# Arma el texto Markdown (tablas) del experimento 1.
def markdown(resultado: dict, juego: Juego, meta: dict) -> str:
    # Filas de la tabla: acción, valor exacto, decimal y la marca "mejor".
    filas = [[f["accion"], f["valor"], f"{f['decimal']:+.4f}",
              # Escribe "mejor" si la acción está entre las mejores; si no, vacío.
              "mejor" if f["accion"] in resultado["mejores_acciones"] else ""]
             # Recorre cada acción del resultado.
             for f in resultado["acciones"]]
    # Diccionario de nodos para acortar el código de abajo.
    nodos = resultado["nodos"]
    # Líneas del documento Markdown.
    texto = [
        # Título.
        f"# Experimento 1 — Opción {resultado['opcion']}: {resultado['juego']}",
        # Línea en blanco.
        "",
        # Valor inicial exacto y decimal.
        f"Valor del estado inicial: **{resultado['valor_inicial']}** "
        f"({resultado['valor_inicial_decimal']:+.4f}), desde el punto de vista del PNJ.",
        # Línea en blanco.
        "",
        # Explicación de la tabla.
        f"Primera acción de {juego.nombre_persona} (nodo MIN: le conviene el menor valor):",
        # Línea en blanco.
        "",
        # La tabla de acciones.
        tabla_markdown(["Acción", "Valor exacto", "Decimal", ""], filas),
        # Línea en blanco.
        "",
        # Mejor(es) acción(es) para la persona.
        f"- Le conviene: **{', '.join(resultado['mejores_acciones'])}**"
        # Si hay varias empatadas lo aclara; si no, termina con punto.
        + (" (empatadas; por el orden de la tabla se escoge la primera)."
           if len(resultado["mejores_acciones"]) > 1 else "."),
        # Quién tiene la ventaja.
        f"- Ventaja: **{resultado['ventaja']}**.",
        # Nodos recorridos y tiempo.
        f"- Nodos recorridos: {nodos['total']} (MAX {nodos['max']}, MIN {nodos['min']}, "
        f"AZAR {nodos['azar']}, terminales {nodos['terminal']}); tiempo {resultado['segundos']:.2f} s.",
    ]
    # Une las líneas y agrega el pie con fecha, versión y parámetros.
    return "\n".join(texto) + pie_de_metadatos(meta)


# Función principal del experimento 1.
def main(argv: list[str] | None = None, carpeta: Path | None = None,
         salida: Callable[[str], None] = print) -> list[dict]:
    # LIB argparse.ArgumentParser: define los parámetros que acepta el programa.
    parser = argparse.ArgumentParser(description="Experimento 1: valores iniciales.")
    # --opcion: solo 1 o 3; si no se da, corre ambas.
    parser.add_argument("--opcion", choices=list(OPCIONES))
    # --cache: bandera; si se escribe, activa la caché (mismos valores, menos nodos).
    parser.add_argument("--cache", action="store_true",
                        help="Usa caché (mismos valores, menos nodos recorridos).")
    # LIB argparse.parse_args: lee los argumentos reales (o los de "argv" si vienen de pruebas).
    argumentos = parser.parse_args(argv)

    # Lista de resultados de cada opción.
    resultados = []
    # Recorre la(s) opción(es) a correr.
    for codigo in opciones_a_correr(argumentos.opcion):
        # Crea el juego de esa opción.
        juego = OPCIONES[codigo]()
        # Avisa que empieza el cálculo.
        salida(f"Experimento 1, opción {codigo} ({juego.nombre}): calculando el árbol completo...")
        # Calcula el experimento.
        resultado = experimento1(juego, codigo, argumentos.cache)
        # Metadatos: fecha, versión del código y parámetros.
        meta = metadatos(opcion=codigo, usar_cache=argumentos.cache)
        # Texto Markdown con las tablas.
        texto = markdown(resultado, juego, meta)
        # Guarda exp1_opcionN.json y exp1_opcionN.md.
        guardar({"metadatos": meta, **resultado}, texto, f"exp1_opcion{codigo}", carpeta)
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
