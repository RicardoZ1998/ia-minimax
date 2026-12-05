"""Interfaz gráfica (Tkinter) para jugar contra el PNJ con Expectiminimax.

Uso:
    python -m src.gui.main
"""

from __future__ import annotations

import json
import threading
import tkinter as tk
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk
from typing import Any, Hashable

from ..consola.main import CARPETA_REGISTROS, a_json, formatear_valor
from ..ia.agentes import AgenteMinimax
from ..juego.contrato import PNJ, Juego
from ..juego.dados import Dado
from ..juego.opcion1_cripta import PV_NIGROMANTE, PV_PALADIN
from ..juego.opcion3_guarida import MAPA, RUIDO_DRAGON, TESORO_PARA_GANAR, TESOROS
from ..juego.opciones import OPCIONES


REGLAS_TEXTO = """CÓMO JUGAR

Cada partida dura máximo 6 turnos (3 tuyos y 3 del PNJ, alternados).
Tú siempre empiezas. El PNJ decide usando Expectiminimax hasta el final
de la partida, calculando probabilidades exactas.

------------------------------------------------------------
OPCIÓN 1: LA CRIPTA DEL NIGROMANTE
------------------------------------------------------------
Tú: Paladín (12 PV)  |  PNJ: Nigromante (11 PV)
Objetivo: Terminar con más PV que el rival (o dejarlo en 0 PV).

Acciones del Paladín:
• Espada: d4 de daño. Siempre acierta.
• Golpe sagrado: d6 (4 o más) -> 6 de daño. Si falla, no pasa nada.
• Escudo: Reduce el siguiente daño recibido en 3 (mínimo 0) y se gasta.
  No se puede usar si ya tienes un escudo activo.
• Poción (1 vez por partida): Recuperas d4 + 2 PV (máximo 12 PV).

------------------------------------------------------------
OPCIÓN 3: LA GUARIDA DEL DRAGÓN
------------------------------------------------------------
Tú: Pícaro (empieza en Sala 1)  |  PNJ: Guardián (empieza en Sala 3)
Objetivo: Conseguir 3 o más puntos de tesoro al final de los 6 turnos
sin ser capturado ni despertar al dragón (Ruido = 3).

Acciones del Pícaro:
• Caminar: Vas a una sala vecina. Con 1 o 2 en d6, el ruido sube 1.
• Correr: Vas a una sala a 2 pasos. El ruido sube 1. Solo recoges
  el tesoro de la sala a la que llegas.
• Esconderse: No te mueves y quedas escondido hasta volver a moverte
  (dificulta que el Guardián te atrape o lance red).

------------------------------------------------------------
PANEL DE IA (EXPECTIMINIMAX)
------------------------------------------------------------
En cada turno del PNJ verás:
• Valor de cada acción: +1 (gana PNJ), -1 (ganas tú), 0 (empate).
• Nodos recorridos: cuántos estados MAX, MIN, AZAR y terminales evaluó.
• Tiempo de cálculo en segundos.
"""


class AplicacionGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Juego de Rol · Expectiminimax (Grupo 51)")
        self.root.geometry("1040x700")
        self.root.minsize(920, 620)

        self.juego: Juego | None = None
        self.codigo_opcion: str = "1"
        self.dado: Dado | None = None
        self.agente: AgenteMinimax | None = None
        self.estado: Hashable = None
        self.turnos: list[dict[str, Any]] = []
        self.numero_turno: int = 0
        self.pensando_pnj: bool = False

        self._construir_ui()
        self.nueva_partida()

    def _construir_ui(self) -> None:
        # Barra superior de configuración
        barra = ttk.Frame(self.root, padding=10)
        barra.pack(fill=tk.X)

        ttk.Label(barra, text="Escenario:").pack(side=tk.LEFT, padx=(0, 5))
        self.var_opcion = tk.StringVar(value="1")
        nombres_opciones = [f"{k}. {v.nombre}" for k, v in OPCIONES.items()]
        self.combo_opcion = ttk.Combobox(
            barra,
            values=nombres_opciones,
            state="readonly",
            width=30,
        )
        self.combo_opcion.current(0)
        self.combo_opcion.bind("<<ComboboxSelected>>", lambda _e: self.nueva_partida())
        self.combo_opcion.pack(side=tk.LEFT, padx=(0, 15))

        ttk.Label(barra, text="Semilla (opcional):").pack(side=tk.LEFT, padx=(0, 5))
        self.var_semilla = tk.StringVar()
        ttk.Entry(barra, textvariable=self.var_semilla, width=12).pack(side=tk.LEFT, padx=(0, 15))

        self.var_cache = tk.BooleanVar(value=False)
        ttk.Checkbutton(barra, text="Usar caché (PNJ)", variable=self.var_cache).pack(
            side=tk.LEFT, padx=(0, 15)
        )

        self.btn_nueva = ttk.Button(barra, text="Nueva Partida", command=self.nueva_partida)
        self.btn_nueva.pack(side=tk.LEFT, padx=5)
        ttk.Button(barra, text="Cómo jugar", command=self.mostrar_ayuda).pack(side=tk.RIGHT, padx=5)

        ttk.Separator(self.root, orient=tk.HORIZONTAL).pack(fill=tk.X)

        # Contenedor principal (izquierda: tablero + acciones, derecha: IA + log)
        principal = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        principal.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        izq = ttk.Frame(principal, padding=(0, 0, 8, 0))
        der = ttk.Frame(principal, padding=(8, 0, 0, 0))
        principal.add(izq, weight=3)
        principal.add(der, weight=2)

        # --- Izquierda: Estado visual ---
        self.lbl_turno = ttk.Label(izq, text="", font=("Segoe UI", 13, "bold"))
        self.lbl_turno.pack(anchor=tk.W, pady=(0, 4))

        self.lbl_info_semilla = ttk.Label(izq, text="", foreground="#555555")
        self.lbl_info_semilla.pack(anchor=tk.W, pady=(0, 4))

        self.lbl_ultimo_evento = ttk.Label(
            izq,
            text="Inicia la partida eligiendo una acción abajo.",
            foreground="#0d47a1",
            font=("Segoe UI", 9, "bold"),
        )
        self.lbl_ultimo_evento.pack(anchor=tk.W, pady=(0, 8))

        self.frame_tablero = ttk.LabelFrame(izq, text="Estado del Juego", padding=10)
        self.frame_tablero.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # --- Izquierda: Acciones ---
        self.frame_acciones = ttk.LabelFrame(izq, text="Tus Acciones", padding=10)
        self.frame_acciones.pack(fill=tk.X)

        # --- Derecha: Decisión Expectiminimax ---
        frame_ia = ttk.LabelFrame(der, text="Decisión del PNJ (Expectiminimax)", padding=8)
        frame_ia.pack(fill=tk.X, pady=(0, 10))

        self.txt_ia = scrolledtext.ScrolledText(
            frame_ia, height=11, font=("Consolas", 9), state=tk.DISABLED, wrap=tk.WORD
        )
        self.txt_ia.pack(fill=tk.BOTH, expand=True)

        # --- Derecha: Historial ---
        frame_log = ttk.LabelFrame(der, text="Historial de Turnos", padding=8)
        frame_log.pack(fill=tk.BOTH, expand=True)

        self.txt_log = scrolledtext.ScrolledText(
            frame_log, font=("Consolas", 9), state=tk.DISABLED, wrap=tk.WORD
        )
        self.txt_log.pack(fill=tk.BOTH, expand=True)

    def mostrar_ayuda(self) -> None:
        ventana = tk.Toplevel(self.root)
        ventana.title("Cómo jugar")
        ventana.geometry("620x520")
        txt = scrolledtext.ScrolledText(ventana, font=("Consolas", 10), wrap=tk.WORD, padx=10, pady=10)
        txt.pack(fill=tk.BOTH, expand=True)
        txt.insert("1.0", REGLAS_TEXTO)
        txt.config(state=tk.DISABLED)

    def nueva_partida(self) -> None:
        if self.pensando_pnj:
            return

        seleccion = self.combo_opcion.get()
        codigo = seleccion.split(".")[0].strip()
        if codigo not in OPCIONES:
            codigo = "1"
        self.codigo_opcion = codigo

        texto_semilla = self.var_semilla.get().strip()
        semilla: int | None = None
        if texto_semilla:
            try:
                semilla = int(texto_semilla)
            except ValueError:
                messagebox.showerror("Semilla inválida", "La semilla debe ser un número entero.")
                return

        self.juego = OPCIONES[codigo]()
        self.dado = Dado(semilla)
        self.agente = AgenteMinimax(usar_cache=self.var_cache.get())
        self.estado = self.juego.estado_inicial()
        self.turnos = []
        self.numero_turno = 0

        self._limpiar_texto(self.txt_ia)
        self._limpiar_texto(self.txt_log)
        self._agregar_log(
            f"=== Opción {codigo}: {self.juego.nombre} ===\n"
            f"Tú: {self.juego.nombre_persona} | PNJ: {self.juego.nombre_pnj}\n"
            f"Semilla: {self.dado.semilla}\n\n"
        )
        self.lbl_info_semilla.config(
            text=f"Semilla actual: {self.dado.semilla}  |  Caché: {'Sí' if self.var_cache.get() else 'No'}"
        )
        self.lbl_ultimo_evento.config(text="Tu turno: elige una acción abajo para comenzar.")
        self._actualizar_vista()

    def _actualizar_vista(self) -> None:
        assert self.juego is not None
        self._dibujar_tablero()

        if self.juego.es_terminal(self.estado):
            final = self.juego.describir_final(self.estado)
            self.lbl_turno.config(text=f"Fin de la partida · {final}")
            self._limpiar_acciones()
            ttk.Label(
                self.frame_acciones,
                text=final,
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor=tk.W)
            ruta = self._guardar_partida(final)
            self._agregar_log(f"\n=== FIN DE LA PARTIDA ===\n{final}\nGuardado en: {ruta.name}\n")
            return

        jugador = self.juego.jugador_actual(self.estado)
        quien = self.juego.nombre_de(jugador)
        turno_actual = self.numero_turno + 1

        if jugador == PNJ:
            self.lbl_turno.config(text=f"Turno {turno_actual} / 6 · {quien} (PNJ está pensando...)")
            self._limpiar_acciones()
            ttk.Label(self.frame_acciones, text="Esperando decisión de Expectiminimax...").pack(anchor=tk.W)
            self._ejecutar_turno_pnj()
        else:
            self.lbl_turno.config(text=f"Turno {turno_actual} / 6 · Tu turno ({quien})")
            self._mostrar_acciones_persona()

    def _dibujar_tablero(self) -> None:
        for widget in self.frame_tablero.winfo_children():
            widget.destroy()

        if self.codigo_opcion == "1":
            self._dibujar_cripta()
        else:
            self._dibujar_guarida()

    def _dibujar_cripta(self) -> None:
        e = self.estado
        contenedor = ttk.Frame(self.frame_tablero)
        contenedor.pack(fill=tk.BOTH, expand=True, pady=10)

        # Tarjeta Paladín
        card_p = ttk.LabelFrame(contenedor, text="Paladín (Tú)", padding=15)
        card_p.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        ttk.Label(card_p, text=f"PV: {e.pv_paladin} / {PV_PALADIN}", font=("Segoe UI", 14, "bold")).pack(
            anchor=tk.W
        )
        pb_p = ttk.Progressbar(card_p, maximum=PV_PALADIN, value=max(0, e.pv_paladin))
        pb_p.pack(fill=tk.X, pady=(6, 12))

        escudo_p = "Activo (-3 al próximo daño)" if e.escudo_paladin else "Inactivo"
        pocion_p = "Ya usada" if e.pocion_usada else "Disponible"
        ttk.Label(card_p, text=f"Escudo: {escudo_p}").pack(anchor=tk.W, pady=2)
        ttk.Label(card_p, text=f"Poción: {pocion_p}").pack(anchor=tk.W, pady=2)

        # Tarjeta Nigromante
        card_n = ttk.LabelFrame(contenedor, text="Nigromante (PNJ)", padding=15)
        card_n.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0))

        ttk.Label(
            card_n, text=f"PV: {e.pv_nigromante} / {PV_NIGROMANTE}", font=("Segoe UI", 14, "bold")
        ).pack(anchor=tk.W)
        pb_n = ttk.Progressbar(card_n, maximum=PV_NIGROMANTE, value=max(0, e.pv_nigromante))
        pb_n.pack(fill=tk.X, pady=(6, 12))

        escudo_n = "Activo (-3 al próximo daño)" if e.escudo_nigromante else "Inactivo"
        drenar_n = "Ya usada" if e.drenar_usado else "Disponible"
        ttk.Label(card_n, text=f"Escudo: {escudo_n}").pack(anchor=tk.W, pady=2)
        ttk.Label(card_n, text=f"Drenar vida: {drenar_n}").pack(anchor=tk.W, pady=2)

    def _dibujar_guarida(self) -> None:
        e = self.estado
        tesoro_total = sum(TESOROS[s] for s in e.tesoros_recogidos)

        resumen = ttk.Frame(self.frame_tablero)
        resumen.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(
            resumen,
            text=f"Tesoro: {tesoro_total} / {TESORO_PARA_GANAR} necesarios",
            font=("Segoe UI", 11, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 20))
        ttk.Label(
            resumen,
            text=f"Ruido: {e.ruido} / {RUIDO_DRAGON} (dragón despierta en {RUIDO_DRAGON})",
            font=("Segoe UI", 11, "bold"),
            foreground="#b00020" if e.ruido >= 2 else "#222222",
        ).pack(side=tk.LEFT)

        estado_picaro = "ESCONDIDO" if getattr(e, "escondido", False) else "Visible"
        ttk.Label(
            self.frame_tablero,
            text=f"Pícaro: Sala {e.sala_picaro} ({estado_picaro})   |   Guardián: Sala {e.sala_guardian}",
        ).pack(anchor=tk.W, pady=(0, 6))

        canvas = tk.Canvas(self.frame_tablero, bg="#fafafa", height=250, highlightthickness=1, highlightbackground="#cccccc")
        canvas.pack(fill=tk.BOTH, expand=True)

        posiciones = {
            1: (80, 125),
            2: (210, 55),
            3: (210, 195),
            4: (350, 125),
            5: (480, 125),
        }

        # Aristas
        dibujadas = set()
        for origen, vecinas in MAPA.items():
            for destino in vecinas:
                par = tuple(sorted((origen, destino)))
                if par in dibujadas:
                    continue
                dibujadas.add(par)
                x1, y1 = posiciones[origen]
                x2, y2 = posiciones[destino]
                canvas.create_line(x1, y1, x2, y2, width=2, fill="#888888")

        # Nodos (Salas)
        r = 36
        for sala, (x, y) in posiciones.items():
            tesoro_sala = TESOROS[sala]
            recogido = sala in e.tesoros_recogidos
            color_fondo = "#e8f5e9" if sala == 1 else "#fff8e1"
            if recogido and tesoro_sala > 0:
                color_fondo = "#eeeeee"

            borde = "#444444"
            grosor = 2
            if e.sala_picaro == sala and e.sala_guardian == sala:
                borde = "#6a1b9a"
                grosor = 3
            elif e.sala_picaro == sala:
                borde = "#1565c0"
                grosor = 3
            elif e.sala_guardian == sala:
                borde = "#c62828"
                grosor = 3

            canvas.create_oval(x - r, y - r, x + r, y + r, fill=color_fondo, outline=borde, width=grosor)
            canvas.create_text(x, y - 14, text=f"Sala {sala}", font=("Segoe UI", 9, "bold"))

            if tesoro_sala > 0:
                txt_t = "Vacía" if recogido else f"Tesoro: {tesoro_sala}"
                canvas.create_text(x, y, text=txt_t, font=("Segoe UI", 8), fill="#555555")
            else:
                canvas.create_text(x, y, text="Entrada", font=("Segoe UI", 8), fill="#555555")

            if e.sala_picaro == sala and e.sala_guardian == sala:
                txt_p = "Pícaro*" if getattr(e, "escondido", False) else "Pícaro"
                canvas.create_text(x, y + 16, text=f"{txt_p} | Guardián", font=("Segoe UI", 7, "bold"), fill="#6a1b9a")
            elif e.sala_picaro == sala:
                txt_p = "Pícaro*" if getattr(e, "escondido", False) else "Pícaro"
                canvas.create_text(x, y + 16, text=txt_p, font=("Segoe UI", 8, "bold"), fill="#1565c0")
            elif e.sala_guardian == sala:
                canvas.create_text(x, y + 16, text="Guardián", font=("Segoe UI", 8, "bold"), fill="#c62828")

        canvas.create_text(
            10,
            236,
            anchor=tk.W,
            text="Leyenda: Azul = Pícaro (Tú)   |   Rojo = Guardián (PNJ)   |   * = Escondido",
            font=("Segoe UI", 8),
            fill="#555555",
        )

    def _limpiar_acciones(self) -> None:
        for widget in self.frame_acciones.winfo_children():
            widget.destroy()

    def _etiqueta_accion(self, accion: Hashable) -> str:
        assert self.juego is not None
        desc = self.juego.describir_accion(accion)
        pistas = {
            "Espada": "d4 daño (siempre acierta)",
            "Golpe sagrado": "d6: 4+ hace 6 daño",
            "Escudo": "-3 al próximo daño",
            "Poción": "recupera d4+2 PV (1 uso)",
            "Esconderse": "dificulta captura",
        }
        if desc in pistas:
            return f"{desc}\n({pistas[desc]})"
        if desc.startswith("Caminar"):
            return f"{desc}\n(d6: 1-2 sube ruido)"
        if desc.startswith("Correr"):
            return f"{desc}\n(+1 ruido)"
        return desc

    def _mostrar_acciones_persona(self) -> None:
        assert self.juego is not None
        self._limpiar_acciones()
        acciones = self.juego.acciones_legales(self.estado)
        for idx, accion in enumerate(acciones):
            btn = ttk.Button(
                self.frame_acciones,
                text=self._etiqueta_accion(accion),
                command=lambda a=accion: self._jugar_accion_persona(a),
            )
            btn.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=4, pady=4)
        self.frame_acciones.columnconfigure(0, weight=1)
        self.frame_acciones.columnconfigure(1, weight=1)

    def _jugar_accion_persona(self, accion: Hashable) -> None:
        assert self.juego is not None and self.dado is not None
        self.numero_turno += 1
        quien = self.juego.nombre_persona
        resultado = self.juego.aplicar(self.estado, accion, self.dado)
        desc = self.juego.describir_accion(accion)

        self.turnos.append(
            {
                "turno": self.numero_turno,
                "jugador": quien,
                "estado": a_json(self.estado),
                "accion": desc,
                "tirada": resultado.tirada,
            }
        )
        self._agregar_log(f"Turno {self.numero_turno} ({quien}): {desc} | Dado: {resultado.tirada}\n")
        self.lbl_ultimo_evento.config(
            text=f"Último turno: {quien} usó {desc} (Dado: {resultado.tirada})"
        )
        self.estado = resultado.estado
        self._actualizar_vista()

    def _ejecutar_turno_pnj(self) -> None:
        assert self.juego is not None and self.agente is not None
        self.pensando_pnj = True
        self.btn_nueva.config(state=tk.DISABLED)
        self.combo_opcion.config(state=tk.DISABLED)
        juego = self.juego
        estado = self.estado
        agente = self.agente

        def tarea() -> None:
            accion = agente.elegir_accion(juego, estado)
            decision = agente.ultima_decision
            self.root.after(0, lambda: self._completar_turno_pnj(accion, decision))

        threading.Thread(target=tarea, daemon=True).start()

    def _completar_turno_pnj(self, accion: Hashable, decision: Any) -> None:
        self.pensando_pnj = False
        self.btn_nueva.config(state=tk.NORMAL)
        self.combo_opcion.config(state="readonly")
        assert self.juego is not None and self.dado is not None
        self.numero_turno += 1
        quien = self.juego.nombre_pnj
        resultado = self.juego.aplicar(self.estado, accion, self.dado)
        desc = self.juego.describir_accion(accion)

        # Actualizar panel de IA
        self._limpiar_texto(self.txt_ia)
        lineas = [f"Turno {self.numero_turno} · {quien} eligió: {desc}", ""]
        lineas.append("Valores (+1 PNJ, -1 Tú, 0 Empate):")
        for a, val in decision.valores:
            marca = "  <-- ELEGIDA" if a == decision.accion else ""
            lineas.append(f"  {self.juego.describir_accion(a):<22} {formatear_valor(val)}{marca}")
        if decision.hubo_empate:
            lineas.append("\n(Empate en mejor valor: se escoge la primera)")
        n = decision.nodos
        lineas.append(
            f"\nNodos: {n.total} (MAX {n.max}, MIN {n.min}, AZAR {n.azar}, Term {n.terminal})"
        )
        lineas.append(f"Tiempo: {decision.segundos:.3f} s")
        self.txt_ia.config(state=tk.NORMAL)
        self.txt_ia.insert("1.0", "\n".join(lineas))
        self.txt_ia.config(state=tk.DISABLED)

        self.turnos.append(
            {
                "turno": self.numero_turno,
                "jugador": quien,
                "estado": a_json(self.estado),
                "valores": {self.juego.describir_accion(a): str(v) for a, v in decision.valores},
                "valor": str(decision.valor),
                "hubo_empate": decision.hubo_empate,
                "nodos": {
                    "total": n.total,
                    "max": n.max,
                    "min": n.min,
                    "azar": n.azar,
                    "terminal": n.terminal,
                },
                "segundos": decision.segundos,
                "accion": desc,
                "tirada": resultado.tirada,
            }
        )
        self._agregar_log(f"Turno {self.numero_turno} ({quien}): {desc} | Dado: {resultado.tirada}\n")
        self.lbl_ultimo_evento.config(
            text=f"Último turno: {quien} usó {desc} (Dado: {resultado.tirada})"
        )
        self.estado = resultado.estado
        self._actualizar_vista()

    def _guardar_partida(self, final: str) -> Path:
        assert self.juego is not None and self.dado is not None
        CARPETA_REGISTROS.mkdir(parents=True, exist_ok=True)
        marca = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        ruta = CARPETA_REGISTROS / f"partida_opcion{self.codigo_opcion}_semilla{self.dado.semilla}_{marca}.json"
        registro = {
            "opcion": self.codigo_opcion,
            "juego": self.juego.nombre,
            "semilla": self.dado.semilla,
            "usar_cache": self.var_cache.get(),
            "turnos": self.turnos,
            "estado_final": a_json(self.estado),
            "utilidad": self.juego.utilidad(self.estado),
            "resultado": final,
        }
        ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
        return ruta

    @staticmethod
    def _limpiar_texto(widget: scrolledtext.ScrolledText) -> None:
        widget.config(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.config(state=tk.DISABLED)

    def _agregar_log(self, texto: str) -> None:
        self.txt_log.config(state=tk.NORMAL)
        self.txt_log.insert(tk.END, texto)
        self.txt_log.see(tk.END)
        self.txt_log.config(state=tk.DISABLED)


def main() -> None:
    root = tk.Tk()
    AplicacionGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
