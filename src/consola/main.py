"""Interfaz de consola: una persona juega contra el PNJ, que decide con Expectiminimax.

Uso:
    python -m src.consola.main [--opcion 1|3] [--semilla N] [--cache]
"""

from __future__ import annotations

import argparse
import json
from dataclasses import fields, is_dataclass
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Hashable

from ..ia.agentes import AgenteMinimax
from ..juego.contrato import PNJ, Juego
from ..juego.dados import Dado
from ..juego.opciones import OPCIONES

CARPETA_REGISTROS = Path(__file__).resolve().parents[2] / "resultados" / "partidas"


class Salir(Exception):
    """El usuario cerró la entrada o eligió salir."""


def formatear_valor(valor: Fraction) -> str:
    texto = f"+{valor}" if valor > 0 else str(valor)
    return f"{texto} ({float(valor):+.4f})"


def a_json(valor: Any) -> Any:
    if is_dataclass(valor) and not isinstance(valor, type):
        return {campo.name: a_json(getattr(valor, campo.name)) for campo in fields(valor)}
    if isinstance(valor, (set, frozenset)):
        return sorted(a_json(v) for v in valor)
    if isinstance(valor, (list, tuple)):
        return [a_json(v) for v in valor]
    if isinstance(valor, dict):
        return {str(k): a_json(v) for k, v in valor.items()}
    if isinstance(valor, Fraction):
        return str(valor)
    return valor


class Consola:
    def __init__(
        self,
        entrada: Callable[[str], str] = input,
        salida: Callable[[str], None] = print,
        carpeta_registros: Path = CARPETA_REGISTROS,
        usar_cache: bool = False,
    ) -> None:
        self.entrada = entrada
        self.salida = salida
        self.carpeta_registros = Path(carpeta_registros)
        self.usar_cache = usar_cache

    def pedir(self, mensaje: str) -> str:
        try:
            return self.entrada(mensaje).strip()
        except EOFError:
            raise Salir from None

    def ejecutar(self, opcion: str | None = None, semilla: int | None = None) -> None:
        try:
            while True:
                codigo = opcion or self.elegir_opcion()
                juego = OPCIONES[codigo]()
                self.jugar(juego, codigo, semilla if semilla is not None else self.pedir_semilla())
                opcion, semilla = None, None
                if self.pedir("\n¿Jugar otra partida? (s/n): ").lower() not in ("s", "si", "sí"):
                    break
        except Salir:
            pass
        self.salida("Hasta luego.")

    def elegir_opcion(self) -> str:
        self.salida("\n=== Juego de rol con minimax con decisiones aleatorias ===")
        for codigo, clase in OPCIONES.items():
            self.salida(f"  {codigo}. {clase.nombre}")
        self.salida("  0. Salir")
        while True:
            respuesta = self.pedir("Escoge una opción: ")
            if respuesta == "0":
                raise Salir
            if respuesta in OPCIONES:
                return respuesta
            self.salida(f"Opción no válida. Escribe {', '.join(OPCIONES)} o 0.")

    def pedir_semilla(self) -> int | None:
        while True:
            respuesta = self.pedir("Semilla para los dados (Enter para una al azar): ")
            if not respuesta:
                return None
            try:
                return int(respuesta)
            except ValueError:
                self.salida("La semilla debe ser un número entero.")

    def jugar(self, juego: Juego, codigo: str, semilla: int | None) -> dict:
        dado = Dado(semilla)
        agente = AgenteMinimax(usar_cache=self.usar_cache)
        self.salida(f"\n=== Opción {codigo}: {juego.nombre} ===")
        self.salida(f"Tú juegas con {juego.nombre_persona}; el PNJ es {juego.nombre_pnj}.")
        self.salida(f"Semilla de los dados: {dado.semilla} (para repetir: --semilla {dado.semilla})")

        estado = juego.estado_inicial()
        turnos = []
        numero = 0
        while not juego.es_terminal(estado):
            numero += 1
            jugador = juego.jugador_actual(estado)
            quien = juego.nombre_de(jugador)
            self.salida(f"\n--- Turno {numero} · {quien} {'(PNJ)' if jugador == PNJ else '(tú)'} ---")
            self.salida(juego.describir(estado))

            registro_turno: dict[str, Any] = {"turno": numero, "jugador": quien,
                                              "estado": a_json(estado)}
            if jugador == PNJ:
                accion = self.turno_pnj(juego, estado, agente, registro_turno)
            else:
                accion = self.turno_persona(juego, estado)

            resultado = juego.aplicar(estado, accion, dado)
            self.salida(f"-> {quien} usa {juego.describir_accion(accion)}. "
                        f"Resultado del dado: {resultado.tirada}.")
            registro_turno.update(accion=juego.describir_accion(accion), tirada=resultado.tirada)
            turnos.append(registro_turno)
            estado = resultado.estado

        final = juego.describir_final(estado)
        self.salida("\n=== Fin de la partida ===")
        self.salida(juego.describir(estado))
        self.salida(final)

        registro = {
            "opcion": codigo,
            "juego": juego.nombre,
            "semilla": dado.semilla,
            "usar_cache": self.usar_cache,
            "turnos": turnos,
            "estado_final": a_json(estado),
            "utilidad": juego.utilidad(estado),
            "resultado": final,
        }
        ruta = self.guardar(registro)
        self.salida(f"Registro de la partida guardado en {ruta}")
        return registro

    def turno_persona(self, juego: Juego, estado: Hashable) -> Hashable:
        acciones = juego.acciones_legales(estado)
        self.salida("Acciones legales:")
        for numero, accion in enumerate(acciones, start=1):
            self.salida(f"  {numero}. {juego.describir_accion(accion)}")
        while True:
            respuesta = self.pedir(f"Elige una acción [1-{len(acciones)}]: ")
            if respuesta.isdigit() and 1 <= int(respuesta) <= len(acciones):
                return acciones[int(respuesta) - 1]
            self.salida(f"Entrada no válida: escribe un número entre 1 y {len(acciones)}.")

    def turno_pnj(self, juego: Juego, estado: Hashable, agente: AgenteMinimax,
                  registro_turno: dict[str, Any]) -> Hashable:
        self.salida(f"{juego.nombre_pnj} está pensando...")
        accion = agente.elegir_accion(juego, estado)
        decision = agente.ultima_decision

        nombres = [juego.describir_accion(a) for a, _ in decision.valores]
        ancho = max(len(n) for n in nombres)
        self.salida("Valor de cada acción (+1 gana el PNJ, -1 gana la persona, 0 empate):")
        for nombre, (a, valor) in zip(nombres, decision.valores):
            marca = "  <- elegida" if a == decision.accion else ""
            self.salida(f"  {nombre:<{ancho}}  {formatear_valor(valor)}{marca}")
        if decision.hubo_empate:
            self.salida("  Hay empate en el mejor valor: se escoge la primera según el orden de la tabla.")

        nodos = decision.nodos
        nota_cache = " con caché" if self.usar_cache else ""
        self.salida(f"Nodos recorridos{nota_cache}: {nodos.total} (MAX {nodos.max}, MIN {nodos.min}, "
                    f"AZAR {nodos.azar}, terminales {nodos.terminal})")
        self.salida(f"Tiempo: {decision.segundos:.3f} s")

        registro_turno.update(
            valores={juego.describir_accion(a): str(v) for a, v in decision.valores},
            valor=str(decision.valor),
            hubo_empate=decision.hubo_empate,
            nodos={"total": nodos.total, "max": nodos.max, "min": nodos.min,
                   "azar": nodos.azar, "terminal": nodos.terminal},
            segundos=decision.segundos,
        )
        return accion

    def guardar(self, registro: dict) -> Path:
        self.carpeta_registros.mkdir(parents=True, exist_ok=True)
        marca = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        ruta = self.carpeta_registros / (
            f"partida_opcion{registro['opcion']}_semilla{registro['semilla']}_{marca}.json")
        ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
        return ruta


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Juego de rol contra un PNJ que decide con minimax con decisiones aleatorias.")
    parser.add_argument("--opcion", choices=list(OPCIONES), help="Opción del juego.")
    parser.add_argument("--semilla", type=int, help="Semilla de los dados para repetir una partida.")
    parser.add_argument("--cache", action="store_true",
                        help="Usa caché de estados: más rápido, pero cuenta menos nodos.")
    argumentos = parser.parse_args(argv)
    Consola(usar_cache=argumentos.cache).ejecutar(argumentos.opcion, argumentos.semilla)


if __name__ == "__main__":
    main()
