"""Interfaz de consola: una persona juega contra el PNJ, que decide con Expectiminimax.

Uso:
    python -m src.consola.main [--opcion 1|3] [--semilla N] [--cache]
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB argparse: lee los parámetros de la línea de comandos (--opcion, --semilla, --cache).
import argparse
# LIB json: convierte diccionarios a texto JSON para guardar el registro de la partida.
import json
# LIB dataclasses.fields / is_dataclass: recorren los campos de una dataclass (para convertir el estado a JSON).
from dataclasses import fields, is_dataclass
# LIB datetime.datetime: fecha y hora actuales (para el nombre único del archivo de la partida).
from datetime import datetime
# LIB fractions.Fraction: valores exactos; aquí se detecta para convertirlos a texto.
from fractions import Fraction
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path
# LIB typing (Any, Callable, Hashable): solo anotaciones de tipos, no cambian la ejecución.
from typing import Any, Callable, Hashable

# Agente que decide con Expectiminimax (el PNJ).
from ..ia.agentes import AgenteMinimax
# Del contrato: el nombre PNJ y la clase base Juego.
from ..juego.contrato import PNJ, Juego
# Generador de dados con semilla para la partida real.
from ..juego.dados import Dado
# Diccionario de opciones disponibles (1 y 3).
from ..juego.opciones import OPCIONES

# Carpeta donde se guardan los registros JSON de las partidas: <raíz del proyecto>/resultados/partidas.
# LIB pathlib.Path(__file__).resolve().parents[2]: sube dos carpetas desde este archivo hasta la raíz del proyecto.
# [C1] MODIFICABLE: si se requiere guardar las partidas en otra carpeta, se cambia "resultados" / "partidas".
CARPETA_REGISTROS = Path(__file__).resolve().parents[2] / "resultados" / "partidas"


# Excepción propia para salir del programa de forma ordenada.
class Salir(Exception):
    """El usuario cerró la entrada o eligió salir."""


# Convierte un valor Fraction en texto: "+1/2 (+0.5000)".
def formatear_valor(valor: Fraction) -> str:
    # Si es positivo antepone "+"; si no, usa el texto normal (el "-" ya viene incluido).
    texto = f"+{valor}" if valor > 0 else str(valor)
    # Devuelve la fracción exacta y su decimal con 4 cifras y signo.
    # [C2] MODIFICABLE: si se requieren más o menos decimales, se cambia el ".4f".
    return f"{texto} ({float(valor):+.4f})"


# Convierte cualquier valor (estado, lista, Fraction...) en algo que json pueda guardar.
def a_json(valor: Any) -> Any:
    # LIB dataclasses.is_dataclass: si es una dataclass (como los estados)...
    if is_dataclass(valor) and not isinstance(valor, type):
        # ...la convierte en diccionario {nombre_campo: valor_convertido}.
        return {campo.name: a_json(getattr(valor, campo.name)) for campo in fields(valor)}
    # Si es un conjunto, lo convierte en lista ordenada (los conjuntos no existen en JSON).
    if isinstance(valor, (set, frozenset)):
        # Lista ordenada con cada elemento convertido.
        return sorted(a_json(v) for v in valor)
    # Si es lista o tupla, convierte cada elemento.
    if isinstance(valor, (list, tuple)):
        # Lista con cada elemento convertido.
        return [a_json(v) for v in valor]
    # Si es diccionario, convierte las claves a texto y los valores a JSON.
    if isinstance(valor, dict):
        # Diccionario convertido.
        return {str(k): a_json(v) for k, v in valor.items()}
    # Si es Fraction, la guarda como texto exacto ("1/2") para no perder precisión.
    if isinstance(valor, Fraction):
        # Texto de la fracción.
        return str(valor)
    # Cualquier otro valor (número, texto, bool) se deja igual.
    return valor


# Clase que maneja toda la partida por consola.
class Consola:
    # Constructor: permite cambiar la entrada y la salida (útil para pruebas automáticas).
    def __init__(
        self,
        # Función que lee texto del usuario (por defecto input).
        entrada: Callable[[str], str] = input,
        # Función que muestra texto (por defecto print).
        salida: Callable[[str], None] = print,
        # Carpeta donde se guardan las partidas.
        carpeta_registros: Path = CARPETA_REGISTROS,
        # Si el PNJ usa caché (por defecto NO, para mostrar todos los nodos).
        # [C3] MODIFICABLE: cambiar False por True hace que el PNJ use caché siempre (más rápido, menos nodos).
        usar_cache: bool = False,
    ) -> None:
        # Guarda la función de entrada.
        self.entrada = entrada
        # Guarda la función de salida.
        self.salida = salida
        # Guarda la carpeta como Path.
        self.carpeta_registros = Path(carpeta_registros)
        # Guarda si usa caché.
        self.usar_cache = usar_cache

    # Pide un texto al usuario y le quita espacios de los extremos.
    def pedir(self, mensaje: str) -> str:
        # Intenta leer.
        try:
            # Lee con la función de entrada y recorta espacios.
            return self.entrada(mensaje).strip()
        # Si se cierra la entrada (Ctrl+D / fin de archivo)...
        except EOFError:
            # ...sale del programa de forma ordenada.
            raise Salir from None

    # Bucle principal: elegir opción, jugar y preguntar si repetir.
    def ejecutar(self, opcion: str | None = None, semilla: int | None = None) -> None:
        # Intenta correr el ciclo de partidas.
        try:
            # Repite hasta que el usuario no quiera más partidas.
            while True:
                # Usa la opción dada por parámetro o pregunta cuál jugar.
                codigo = opcion or self.elegir_opcion()
                # Crea el juego de esa opción (instancia de Cripta o Guarida).
                juego = OPCIONES[codigo]()
                # Juega la partida con la semilla dada o pide una.
                self.jugar(juego, codigo, semilla if semilla is not None else self.pedir_semilla())
                # Después de la primera partida, vuelve a preguntar opción y semilla.
                opcion, semilla = None, None
                # Pregunta si se juega otra; si la respuesta no es s/si/sí, termina.
                if self.pedir("\n¿Jugar otra partida? (s/n): ").lower() not in ("s", "si", "sí"):
                    # Sale del bucle.
                    break
        # Si el usuario eligió salir...
        except Salir:
            # ...no hace nada especial.
            pass
        # Mensaje de despedida.
        self.salida("Hasta luego.")

    # Muestra el menú y devuelve el código de la opción elegida.
    def elegir_opcion(self) -> str:
        # Título del menú.
        self.salida("\n=== Juego de rol con minimax con decisiones aleatorias ===")
        # Lista las opciones disponibles.
        for codigo, clase in OPCIONES.items():
            # Muestra "1. La cripta del nigromante", etc.
            self.salida(f"  {codigo}. {clase.nombre}")
        # Opción para salir.
        self.salida("  0. Salir")
        # Repite hasta recibir una respuesta válida.
        while True:
            # Pide la opción.
            respuesta = self.pedir("Escoge una opción: ")
            # Si escribe 0...
            if respuesta == "0":
                # ...sale del programa.
                raise Salir
            # Si es una opción válida...
            if respuesta in OPCIONES:
                # ...la devuelve.
                return respuesta
            # Si no es válida, avisa y vuelve a preguntar.
            self.salida(f"Opción no válida. Escribe {', '.join(OPCIONES)} o 0.")

    # Pide la semilla de los dados (Enter = al azar).
    def pedir_semilla(self) -> int | None:
        # Repite hasta recibir una respuesta válida.
        while True:
            # Pide la semilla.
            respuesta = self.pedir("Semilla para los dados (Enter para una al azar): ")
            # Si no escribe nada...
            if not respuesta:
                # ...None significa "inventar una semilla".
                return None
            # Intenta convertir el texto a entero.
            try:
                # Devuelve la semilla como entero.
                return int(respuesta)
            # Si no es un número...
            except ValueError:
                # ...avisa y vuelve a preguntar.
                self.salida("La semilla debe ser un número entero.")

    # Juega una partida completa y devuelve su registro.
    def jugar(self, juego: Juego, codigo: str, semilla: int | None) -> dict:
        # Crea el dado con la semilla (o una inventada si es None).
        dado = Dado(semilla)
        # Crea el agente PNJ con Expectiminimax, con o sin caché.
        agente = AgenteMinimax(usar_cache=self.usar_cache)
        # Encabezado de la partida.
        self.salida(f"\n=== Opción {codigo}: {juego.nombre} ===")
        # Dice quién es quién.
        self.salida(f"Tú juegas con {juego.nombre_persona}; el PNJ es {juego.nombre_pnj}.")
        # Muestra la semilla para poder repetir la partida.
        self.salida(f"Semilla de los dados: {dado.semilla} (para repetir: --semilla {dado.semilla})")

        # Estado inicial de la partida.
        estado = juego.estado_inicial()
        # Lista donde se guarda el registro de cada turno.
        turnos = []
        # Contador de turnos jugados.
        numero = 0
        # Mientras la partida no termine...
        while not juego.es_terminal(estado):
            # Avanza el contador de turnos.
            numero += 1
            # Quién juega (PERSONA o PNJ).
            jugador = juego.jugador_actual(estado)
            # Nombre del personaje que juega.
            quien = juego.nombre_de(jugador)
            # Encabezado del turno.
            self.salida(f"\n--- Turno {numero} · {quien} {'(PNJ)' if jugador == PNJ else '(tú)'} ---")
            # Muestra el estado actual.
            self.salida(juego.describir(estado))

            # Registro de este turno (se irá completando).
            registro_turno: dict[str, Any] = {"turno": numero, "jugador": quien,
                                              "estado": a_json(estado)}
            # Si juega el PNJ...
            if jugador == PNJ:
                # ...decide con Expectiminimax y muestra sus valores.
                accion = self.turno_pnj(juego, estado, agente, registro_turno)
            # Si juega la persona...
            else:
                # ...el usuario elige una acción.
                accion = self.turno_persona(juego, estado)

            # Aplica la acción tirando el dado una vez.
            resultado = juego.aplicar(estado, accion, dado)
            # Muestra la acción y lo que salió en el dado.
            self.salida(f"-> {quien} usa {juego.describir_accion(accion)}. "
                        f"Resultado del dado: {resultado.tirada}.")
            # Agrega acción y tirada al registro del turno.
            registro_turno.update(accion=juego.describir_accion(accion), tirada=resultado.tirada)
            # Guarda el turno en la lista.
            turnos.append(registro_turno)
            # El nuevo estado es el que resultó del dado.
            estado = resultado.estado

        # Mensaje final de quién ganó.
        final = juego.describir_final(estado)
        # Encabezado de fin.
        self.salida("\n=== Fin de la partida ===")
        # Estado final.
        self.salida(juego.describir(estado))
        # Quién ganó y por qué.
        self.salida(final)

        # Diccionario con todo lo que se guarda de la partida.
        registro = {
            # Número de opción.
            "opcion": codigo,
            # Nombre del juego.
            "juego": juego.nombre,
            # Semilla de los dados.
            "semilla": dado.semilla,
            # Si se usó caché.
            "usar_cache": self.usar_cache,
            # Registro de todos los turnos.
            "turnos": turnos,
            # Estado final convertido a JSON.
            "estado_final": a_json(estado),
            # Utilidad final (+1, 0, -1).
            "utilidad": juego.utilidad(estado),
            # Mensaje de resultado.
            "resultado": final,
        }
        # Guarda el registro en un archivo JSON.
        ruta = self.guardar(registro)
        # Informa dónde quedó guardado.
        self.salida(f"Registro de la partida guardado en {ruta}")
        # Devuelve el registro.
        return registro

    # Turno de la persona: muestra las acciones y pide elegir una.
    def turno_persona(self, juego: Juego, estado: Hashable) -> Hashable:
        # Acciones legales en este estado.
        acciones = juego.acciones_legales(estado)
        # Título de la lista.
        self.salida("Acciones legales:")
        # Numera las acciones desde 1.
        for numero, accion in enumerate(acciones, start=1):
            # Muestra "1. Espada", etc.
            self.salida(f"  {numero}. {juego.describir_accion(accion)}")
        # Repite hasta recibir una elección válida.
        while True:
            # Pide el número de la acción.
            respuesta = self.pedir(f"Elige una acción [1-{len(acciones)}]: ")
            # Si es un número dentro del rango...
            if respuesta.isdigit() and 1 <= int(respuesta) <= len(acciones):
                # ...devuelve esa acción (la lista empieza en 0, por eso el -1).
                return acciones[int(respuesta) - 1]
            # Si no es válido, avisa y vuelve a preguntar.
            self.salida(f"Entrada no válida: escribe un número entre 1 y {len(acciones)}.")

    # Turno del PNJ: decide con Expectiminimax y muestra valores, nodos y tiempo.
    def turno_pnj(self, juego: Juego, estado: Hashable, agente: AgenteMinimax,
                  registro_turno: dict[str, Any]) -> Hashable:
        # Aviso de que el PNJ está calculando.
        self.salida(f"{juego.nombre_pnj} está pensando...")
        # El agente decide (esto recorre el árbol completo).
        accion = agente.elegir_accion(juego, estado)
        # Decisión completa: valores, nodos, tiempo.
        decision = agente.ultima_decision

        # Nombres legibles de cada acción.
        nombres = [juego.describir_accion(a) for a, _ in decision.valores]
        # Ancho para alinear las columnas.
        ancho = max(len(n) for n in nombres)
        # Título de la tabla de valores.
        self.salida("Valor de cada acción (+1 gana el PNJ, -1 gana la persona, 0 empate):")
        # Recorre cada acción con su valor.
        for nombre, (a, valor) in zip(nombres, decision.valores):
            # Marca la acción elegida.
            marca = "  <- elegida" if a == decision.accion else ""
            # Muestra nombre alineado, valor exacto y marca.
            self.salida(f"  {nombre:<{ancho}}  {formatear_valor(valor)}{marca}")
        # Si hubo empate en el mejor valor...
        if decision.hubo_empate:
            # ...lo avisa.
            self.salida("  Hay empate en el mejor valor: se escoge la primera según el orden de la tabla.")

        # Contador de nodos de esta decisión.
        nodos = decision.nodos
        # Nota que indica si se usó caché.
        nota_cache = " con caché" if self.usar_cache else ""
        # Muestra los nodos recorridos por tipo.
        self.salida(f"Nodos recorridos{nota_cache}: {nodos.total} (MAX {nodos.max}, MIN {nodos.min}, "
                    f"AZAR {nodos.azar}, terminales {nodos.terminal})")
        # Muestra el tiempo con 3 decimales.
        self.salida(f"Tiempo: {decision.segundos:.3f} s")

        # Completa el registro del turno con los datos de la decisión.
        registro_turno.update(
            # Valor de cada acción como texto exacto.
            valores={juego.describir_accion(a): str(v) for a, v in decision.valores},
            # Valor de la acción elegida.
            valor=str(decision.valor),
            # Si hubo empate.
            hubo_empate=decision.hubo_empate,
            # Nodos por tipo.
            nodos={"total": nodos.total, "max": nodos.max, "min": nodos.min,
                   "azar": nodos.azar, "terminal": nodos.terminal},
            # Tiempo en segundos.
            segundos=decision.segundos,
        )
        # Devuelve la acción elegida.
        return accion

    # Guarda el registro de la partida en un archivo JSON y devuelve su ruta.
    def guardar(self, registro: dict) -> Path:
        # LIB pathlib.Path.mkdir: crea la carpeta si no existe (sin error si ya existe).
        self.carpeta_registros.mkdir(parents=True, exist_ok=True)
        # LIB datetime.now().strftime: fecha y hora con microsegundos, para que cada archivo tenga nombre único.
        marca = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        # Ruta del archivo: partida_opcion<N>_semilla<S>_<fecha>.json
        ruta = self.carpeta_registros / (
            f"partida_opcion{registro['opcion']}_semilla{registro['semilla']}_{marca}.json")
        # LIB json.dumps: convierte el registro a texto JSON (acentos legibles, sangría de 2 espacios) y lo escribe.
        ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
        # Devuelve la ruta del archivo.
        return ruta


# Función principal: lee los argumentos y arranca la consola.
def main(argv: list[str] | None = None) -> None:
    # LIB argparse.ArgumentParser: define los parámetros que acepta el programa.
    parser = argparse.ArgumentParser(
        description="Juego de rol contra un PNJ que decide con minimax con decisiones aleatorias.")
    # --opcion: solo acepta las opciones que existen en OPCIONES (1 o 3).
    parser.add_argument("--opcion", choices=list(OPCIONES), help="Opción del juego.")
    # --semilla: número entero para repetir una partida.
    parser.add_argument("--semilla", type=int, help="Semilla de los dados para repetir una partida.")
    # --cache: bandera sin valor; si se escribe, activa la caché del PNJ.
    parser.add_argument("--cache", action="store_true",
                        help="Usa caché de estados: más rápido, pero cuenta menos nodos.")
    # LIB argparse.parse_args: lee los argumentos reales (o los de "argv" si vienen de pruebas).
    argumentos = parser.parse_args(argv)
    # Crea la consola y arranca el bucle de partidas.
    Consola(usar_cache=argumentos.cache).ejecutar(argumentos.opcion, argumentos.semilla)


# Solo se ejecuta si el archivo se corre directamente (python -m src.consola.main), no si se importa.
if __name__ == "__main__":
    # Arranca el programa.
    main()
