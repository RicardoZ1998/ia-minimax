"""Interfaz gráfica (Tkinter) para jugar contra el PNJ con Expectiminimax.

Uso:
    python -m src.gui.main
"""

# LIB __future__.annotations: permite usar tipos modernos en las anotaciones; no cambia la ejecución.
from __future__ import annotations

# LIB json: convierte diccionarios a texto JSON para guardar el registro de la partida.
import json
# LIB threading: aquí se usa threading.Thread para que el PNJ piense en segundo plano y la ventana no se congele.
import threading
# LIB tkinter (alias tk): biblioteca estándar de Python para dibujar ventanas de escritorio.
import tkinter as tk
# LIB datetime.datetime: fecha y hora actuales (para el nombre único del archivo de la partida).
from datetime import datetime
# LIB fractions.Fraction: valores exactos (aquí solo se importa; los valores vienen del motor).
from fractions import Fraction
# LIB pathlib.Path: manejo de rutas de archivos y carpetas de forma portable.
from pathlib import Path
# LIB tkinter.messagebox: ventanas emergentes de aviso/error.
# LIB tkinter.scrolledtext: cuadro de texto con barra de desplazamiento.
# LIB tkinter.ttk: widgets con apariencia moderna (botones, etiquetas, combos, barras de progreso).
from tkinter import messagebox, scrolledtext, ttk
# LIB typing (Any, Hashable): solo anotaciones de tipos, no cambian la ejecución.
from typing import Any, Hashable

# Reutiliza de la consola: carpeta de registros, conversión a JSON y formato de valores.
from ..consola.main import CARPETA_REGISTROS, a_json, formatear_valor
# Agente que decide con Expectiminimax (el PNJ).
from ..ia.agentes import AgenteMinimax
# Del contrato: el nombre PNJ y la clase base Juego.
from ..juego.contrato import PNJ, Juego
# Generador de dados con semilla.
from ..juego.dados import Dado
# Constantes de la cripta para dibujar las barras de vida.
from ..juego.opcion1_cripta import PV_NIGROMANTE, PV_PALADIN
# Constantes de la guarida para dibujar el mapa.
from ..juego.opcion3_guarida import MAPA, RUIDO_DRAGON, TESORO_PARA_GANAR, TESOROS
# Diccionario de opciones disponibles (1 y 3).
from ..juego.opciones import OPCIONES


# Texto de ayuda que se muestra en la ventana "Cómo jugar".
# [C1] MODIFICABLE: al cambiar reglas (vidas, daños, mapa), se debe actualizar este texto de ayuda.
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


# Clase que construye y controla toda la ventana.
class AplicacionGUI:
    # Constructor: recibe la ventana raíz de Tkinter.
    def __init__(self, root: tk.Tk) -> None:
        # Guarda la ventana raíz.
        self.root = root
        # Título de la ventana.
        self.root.title("Juego de Rol · Expectiminimax (Grupo 51)")
        # Tamaño inicial de la ventana (ancho x alto).
        # [C2] MODIFICABLE: si se requiere otro tamaño de ventana, se cambia "1040x700".
        self.root.geometry("1040x700")
        # Tamaño mínimo permitido al redimensionar.
        self.root.minsize(920, 620)

        # Juego actual (Cripta o Guarida); None hasta empezar.
        self.juego: Juego | None = None
        # Código de la opción actual.
        self.codigo_opcion: str = "1"
        # Dado de la partida actual.
        self.dado: Dado | None = None
        # Agente PNJ de la partida actual.
        self.agente: AgenteMinimax | None = None
        # Estado actual de la partida.
        self.estado: Hashable = None
        # Registro de los turnos jugados.
        self.turnos: list[dict[str, Any]] = []
        # Contador de turnos jugados.
        self.numero_turno: int = 0
        # True mientras el PNJ calcula (bloquea botones).
        self.pensando_pnj: bool = False

        # Construye todos los widgets de la ventana.
        self._construir_ui()
        # Arranca la primera partida.
        self.nueva_partida()

    # Construye la interfaz: barra superior, tablero, acciones y paneles de la derecha.
    def _construir_ui(self) -> None:
        # Barra superior de configuración
        # LIB ttk.Frame: contenedor para agrupar widgets; padding = margen interior.
        barra = ttk.Frame(self.root, padding=10)
        # LIB pack: coloca el widget; fill=X lo estira a lo ancho.
        barra.pack(fill=tk.X)

        # Etiqueta "Escenario:" a la izquierda.
        ttk.Label(barra, text="Escenario:").pack(side=tk.LEFT, padx=(0, 5))
        # LIB tk.StringVar: variable de texto ligada a un widget.
        self.var_opcion = tk.StringVar(value="1")
        # Lista de textos "1. La cripta del nigromante", "3. La guarida del dragón".
        nombres_opciones = [f"{k}. {v.nombre}" for k, v in OPCIONES.items()]
        # LIB ttk.Combobox: lista desplegable; state="readonly" impide escribir a mano.
        self.combo_opcion = ttk.Combobox(
            # Contenedor.
            barra,
            # Valores que se pueden elegir.
            values=nombres_opciones,
            # Solo lectura.
            state="readonly",
            # Ancho en caracteres.
            width=30,
        )
        # Selecciona la primera opción por defecto.
        self.combo_opcion.current(0)
        # LIB bind: al cambiar de opción en el combo, empieza una partida nueva.
        self.combo_opcion.bind("<<ComboboxSelected>>", lambda _e: self.nueva_partida())
        # Coloca el combo en la barra.
        self.combo_opcion.pack(side=tk.LEFT, padx=(0, 15))

        # Etiqueta "Semilla (opcional):".
        ttk.Label(barra, text="Semilla (opcional):").pack(side=tk.LEFT, padx=(0, 5))
        # Variable de texto para la semilla.
        self.var_semilla = tk.StringVar()
        # Campo de texto de la semilla.
        ttk.Entry(barra, textvariable=self.var_semilla, width=12).pack(side=tk.LEFT, padx=(0, 15))

        # LIB tk.BooleanVar: variable verdadero/falso ligada a la casilla de caché.
        # [C3] MODIFICABLE: value=False hace que la casilla de caché empiece desmarcada; True la deja marcada.
        self.var_cache = tk.BooleanVar(value=False)
        # Casilla "Usar caché (PNJ)".
        ttk.Checkbutton(barra, text="Usar caché (PNJ)", variable=self.var_cache).pack(
            side=tk.LEFT, padx=(0, 15)
        )

        # Botón "Nueva Partida".
        self.btn_nueva = ttk.Button(barra, text="Nueva Partida", command=self.nueva_partida)
        # Coloca el botón.
        self.btn_nueva.pack(side=tk.LEFT, padx=5)
        # Botón "Cómo jugar" a la derecha.
        ttk.Button(barra, text="Cómo jugar", command=self.mostrar_ayuda).pack(side=tk.RIGHT, padx=5)

        # Línea separadora horizontal.
        ttk.Separator(self.root, orient=tk.HORIZONTAL).pack(fill=tk.X)

        # Contenedor principal (izquierda: tablero + acciones, derecha: IA + log)
        # LIB ttk.PanedWindow: divide la ventana en dos paneles redimensionables.
        principal = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        # Lo estira en ambas direcciones.
        principal.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Panel izquierdo.
        izq = ttk.Frame(principal, padding=(0, 0, 8, 0))
        # Panel derecho.
        der = ttk.Frame(principal, padding=(8, 0, 0, 0))
        # Agrega el izquierdo con más peso (3).
        principal.add(izq, weight=3)
        # Agrega el derecho con menos peso (2).
        principal.add(der, weight=2)

        # --- Izquierda: Estado visual ---
        # Etiqueta del turno actual (texto grande y en negrita).
        self.lbl_turno = ttk.Label(izq, text="", font=("Segoe UI", 13, "bold"))
        # Coloca la etiqueta a la izquierda.
        self.lbl_turno.pack(anchor=tk.W, pady=(0, 4))

        # Etiqueta con la semilla y el estado de la caché.
        self.lbl_info_semilla = ttk.Label(izq, text="", foreground="#555555")
        # Coloca la etiqueta.
        self.lbl_info_semilla.pack(anchor=tk.W, pady=(0, 4))

        # Etiqueta del último evento (azul y negrita).
        self.lbl_ultimo_evento = ttk.Label(
            # Contenedor.
            izq,
            # Texto inicial.
            text="Inicia la partida eligiendo una acción abajo.",
            # Color azul.
            foreground="#0d47a1",
            # Tipo de letra.
            font=("Segoe UI", 9, "bold"),
        )
        # Coloca la etiqueta.
        self.lbl_ultimo_evento.pack(anchor=tk.W, pady=(0, 8))

        # LIB ttk.LabelFrame: cuadro con título; aquí se dibuja el tablero.
        self.frame_tablero = ttk.LabelFrame(izq, text="Estado del Juego", padding=10)
        # Lo estira para ocupar el espacio libre.
        self.frame_tablero.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # --- Izquierda: Acciones ---
        # Cuadro donde aparecen los botones de acciones.
        self.frame_acciones = ttk.LabelFrame(izq, text="Tus Acciones", padding=10)
        # Lo estira a lo ancho.
        self.frame_acciones.pack(fill=tk.X)

        # --- Derecha: Decisión Expectiminimax ---
        # Cuadro del panel de IA.
        frame_ia = ttk.LabelFrame(der, text="Decisión del PNJ (Expectiminimax)", padding=8)
        # Lo estira a lo ancho.
        frame_ia.pack(fill=tk.X, pady=(0, 10))

        # LIB scrolledtext.ScrolledText: cuadro de texto con barra; state=DISABLED = solo lectura.
        self.txt_ia = scrolledtext.ScrolledText(
            # Contenedor, alto en líneas, tipo de letra, solo lectura y ajuste de línea por palabras.
            frame_ia, height=11, font=("Consolas", 9), state=tk.DISABLED, wrap=tk.WORD
        )
        # Lo estira.
        self.txt_ia.pack(fill=tk.BOTH, expand=True)

        # --- Derecha: Historial ---
        # Cuadro del historial de turnos.
        frame_log = ttk.LabelFrame(der, text="Historial de Turnos", padding=8)
        # Lo estira en ambas direcciones.
        frame_log.pack(fill=tk.BOTH, expand=True)

        # Cuadro de texto del historial (solo lectura).
        self.txt_log = scrolledtext.ScrolledText(
            # Contenedor, tipo de letra, solo lectura y ajuste por palabras.
            frame_log, font=("Consolas", 9), state=tk.DISABLED, wrap=tk.WORD
        )
        # Lo estira.
        self.txt_log.pack(fill=tk.BOTH, expand=True)

    # Abre la ventana "Cómo jugar".
    def mostrar_ayuda(self) -> None:
        # LIB tk.Toplevel: ventana secundaria encima de la principal.
        ventana = tk.Toplevel(self.root)
        # Título de la ventana de ayuda.
        ventana.title("Cómo jugar")
        # Tamaño de la ventana de ayuda.
        ventana.geometry("620x520")
        # Cuadro de texto con barra de desplazamiento.
        txt = scrolledtext.ScrolledText(ventana, font=("Consolas", 10), wrap=tk.WORD, padx=10, pady=10)
        # Lo estira.
        txt.pack(fill=tk.BOTH, expand=True)
        # Inserta el texto de reglas desde la línea 1, columna 0.
        txt.insert("1.0", REGLAS_TEXTO)
        # Lo deja en solo lectura.
        txt.config(state=tk.DISABLED)

    # Empieza una partida nueva con la configuración de la barra superior.
    def nueva_partida(self) -> None:
        # Si el PNJ está calculando, ignora el clic.
        if self.pensando_pnj:
            # Sale sin hacer nada.
            return

        # Texto elegido en el combo, ej.: "1. La cripta del nigromante".
        seleccion = self.combo_opcion.get()
        # Toma lo que está antes del punto: "1".
        codigo = seleccion.split(".")[0].strip()
        # Si el código no es una opción válida...
        if codigo not in OPCIONES:
            # ...usa "1" por defecto.
            codigo = "1"
        # Guarda el código de la opción.
        self.codigo_opcion = codigo

        # Texto escrito en el campo de semilla.
        texto_semilla = self.var_semilla.get().strip()
        # Semilla numérica (None = inventar una).
        semilla: int | None = None
        # Si escribió algo...
        if texto_semilla:
            # Intenta convertirlo a entero.
            try:
                # Semilla como entero.
                semilla = int(texto_semilla)
            # Si no es un número...
            except ValueError:
                # LIB messagebox.showerror: ventana emergente de error.
                messagebox.showerror("Semilla inválida", "La semilla debe ser un número entero.")
                # Cancela la nueva partida.
                return

        # Crea el juego de la opción elegida.
        self.juego = OPCIONES[codigo]()
        # Crea el dado con la semilla.
        self.dado = Dado(semilla)
        # Crea el agente PNJ con o sin caché según la casilla.
        self.agente = AgenteMinimax(usar_cache=self.var_cache.get())
        # Estado inicial del juego.
        self.estado = self.juego.estado_inicial()
        # Vacía el registro de turnos.
        self.turnos = []
        # Reinicia el contador de turnos.
        self.numero_turno = 0

        # Borra el panel de IA.
        self._limpiar_texto(self.txt_ia)
        # Borra el historial.
        self._limpiar_texto(self.txt_log)
        # Escribe el encabezado de la partida en el historial.
        self._agregar_log(
            # Opción y nombre del juego.
            f"=== Opción {codigo}: {self.juego.nombre} ===\n"
            # Quién es quién.
            f"Tú: {self.juego.nombre_persona} | PNJ: {self.juego.nombre_pnj}\n"
            # Semilla usada.
            f"Semilla: {self.dado.semilla}\n\n"
        )
        # Actualiza la etiqueta de semilla y caché.
        self.lbl_info_semilla.config(
            text=f"Semilla actual: {self.dado.semilla}  |  Caché: {'Sí' if self.var_cache.get() else 'No'}"
        )
        # Mensaje inicial del último evento.
        self.lbl_ultimo_evento.config(text="Tu turno: elige una acción abajo para comenzar.")
        # Dibuja el tablero y las acciones.
        self._actualizar_vista()

    # Redibuja todo según el estado actual y decide quién juega.
    def _actualizar_vista(self) -> None:
        # Comprueba que haya un juego (ayuda al verificador de tipos).
        assert self.juego is not None
        # Dibuja el tablero.
        self._dibujar_tablero()

        # Si la partida terminó...
        if self.juego.es_terminal(self.estado):
            # Mensaje final de quién ganó.
            final = self.juego.describir_final(self.estado)
            # Lo muestra en la etiqueta del turno.
            self.lbl_turno.config(text=f"Fin de la partida · {final}")
            # Borra los botones de acciones.
            self._limpiar_acciones()
            # Muestra el mensaje final en el cuadro de acciones.
            ttk.Label(
                # Contenedor.
                self.frame_acciones,
                # Texto.
                text=final,
                # Tipo de letra.
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor=tk.W)
            # Guarda la partida en un archivo JSON.
            ruta = self._guardar_partida(final)
            # Anota el final en el historial.
            self._agregar_log(f"\n=== FIN DE LA PARTIDA ===\n{final}\nGuardado en: {ruta.name}\n")
            # Termina aquí.
            return

        # Quién juega ahora.
        jugador = self.juego.jugador_actual(self.estado)
        # Nombre del personaje.
        quien = self.juego.nombre_de(jugador)
        # Número del turno que se va a jugar.
        turno_actual = self.numero_turno + 1

        # Si juega el PNJ...
        if jugador == PNJ:
            # Muestra que está pensando.
            self.lbl_turno.config(text=f"Turno {turno_actual} / 6 · {quien} (PNJ está pensando...)")
            # Borra los botones.
            self._limpiar_acciones()
            # Muestra un mensaje de espera.
            ttk.Label(self.frame_acciones, text="Esperando decisión de Expectiminimax...").pack(anchor=tk.W)
            # Lanza el cálculo del PNJ en un hilo aparte.
            self._ejecutar_turno_pnj()
        # Si juega la persona...
        else:
            # Muestra de quién es el turno.
            self.lbl_turno.config(text=f"Turno {turno_actual} / 6 · Tu turno ({quien})")
            # Muestra los botones de acciones.
            self._mostrar_acciones_persona()

    # Borra el tablero y lo dibuja según la opción.
    def _dibujar_tablero(self) -> None:
        # Destruye todo lo que había dentro del tablero.
        for widget in self.frame_tablero.winfo_children():
            # Elimina el widget.
            widget.destroy()

        # Si es la opción 1...
        if self.codigo_opcion == "1":
            # ...dibuja la cripta.
            self._dibujar_cripta()
        # Si no...
        else:
            # ...dibuja la guarida.
            self._dibujar_guarida()

    # Dibuja las dos tarjetas de la cripta (paladín y nigromante).
    def _dibujar_cripta(self) -> None:
        # Atajo para el estado.
        e = self.estado
        # Contenedor de las dos tarjetas.
        contenedor = ttk.Frame(self.frame_tablero)
        # Lo estira.
        contenedor.pack(fill=tk.BOTH, expand=True, pady=10)

        # Tarjeta Paladín
        card_p = ttk.LabelFrame(contenedor, text="Paladín (Tú)", padding=15)
        # La coloca a la izquierda.
        card_p.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        # Etiqueta de PV del paladín en grande.
        ttk.Label(card_p, text=f"PV: {e.pv_paladin} / {PV_PALADIN}", font=("Segoe UI", 14, "bold")).pack(
            anchor=tk.W
        )
        # LIB ttk.Progressbar: barra de vida; maximum = PV máximos, value = PV actuales (nunca negativo).
        pb_p = ttk.Progressbar(card_p, maximum=PV_PALADIN, value=max(0, e.pv_paladin))
        # La coloca.
        pb_p.pack(fill=tk.X, pady=(6, 12))

        # Texto del escudo del paladín.
        escudo_p = "Activo (-3 al próximo daño)" if e.escudo_paladin else "Inactivo"
        # Texto de la poción.
        pocion_p = "Ya usada" if e.pocion_usada else "Disponible"
        # Muestra el escudo.
        ttk.Label(card_p, text=f"Escudo: {escudo_p}").pack(anchor=tk.W, pady=2)
        # Muestra la poción.
        ttk.Label(card_p, text=f"Poción: {pocion_p}").pack(anchor=tk.W, pady=2)

        # Tarjeta Nigromante
        card_n = ttk.LabelFrame(contenedor, text="Nigromante (PNJ)", padding=15)
        # La coloca a la derecha de la anterior.
        card_n.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0))

        # Etiqueta de PV del nigromante en grande.
        ttk.Label(
            card_n, text=f"PV: {e.pv_nigromante} / {PV_NIGROMANTE}", font=("Segoe UI", 14, "bold")
        ).pack(anchor=tk.W)
        # Barra de vida del nigromante.
        pb_n = ttk.Progressbar(card_n, maximum=PV_NIGROMANTE, value=max(0, e.pv_nigromante))
        # La coloca.
        pb_n.pack(fill=tk.X, pady=(6, 12))

        # Texto del escudo del nigromante.
        escudo_n = "Activo (-3 al próximo daño)" if e.escudo_nigromante else "Inactivo"
        # Texto de Drenar vida.
        drenar_n = "Ya usada" if e.drenar_usado else "Disponible"
        # Muestra el escudo.
        ttk.Label(card_n, text=f"Escudo: {escudo_n}").pack(anchor=tk.W, pady=2)
        # Muestra Drenar vida.
        ttk.Label(card_n, text=f"Drenar vida: {drenar_n}").pack(anchor=tk.W, pady=2)

    # Dibuja el mapa de la guarida con círculos y líneas.
    def _dibujar_guarida(self) -> None:
        # Atajo para el estado.
        e = self.estado
        # Puntos de tesoro recogidos hasta ahora.
        tesoro_total = sum(TESOROS[s] for s in e.tesoros_recogidos)

        # Franja superior con tesoro y ruido.
        resumen = ttk.Frame(self.frame_tablero)
        # La coloca.
        resumen.pack(fill=tk.X, pady=(0, 8))

        # Etiqueta del tesoro.
        ttk.Label(
            # Contenedor.
            resumen,
            # Texto "Tesoro: X / 3 necesarios".
            text=f"Tesoro: {tesoro_total} / {TESORO_PARA_GANAR} necesarios",
            # Tipo de letra.
            font=("Segoe UI", 11, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 20))
        # Etiqueta del ruido.
        ttk.Label(
            # Contenedor.
            resumen,
            # Texto "Ruido: X / 3".
            text=f"Ruido: {e.ruido} / {RUIDO_DRAGON} (dragón despierta en {RUIDO_DRAGON})",
            # Tipo de letra.
            font=("Segoe UI", 11, "bold"),
            # Rojo si el ruido es 2 o más (peligro); gris oscuro si no.
            # [C4] MODIFICABLE: el 2 indica desde qué ruido se pone en rojo; ajustarlo si cambia RUIDO_DRAGON.
            foreground="#b00020" if e.ruido >= 2 else "#222222",
        ).pack(side=tk.LEFT)

        # Texto "ESCONDIDO" o "Visible" (getattr evita error si el atributo no existiera).
        estado_picaro = "ESCONDIDO" if getattr(e, "escondido", False) else "Visible"
        # Etiqueta con la sala del pícaro y del guardián.
        ttk.Label(
            # Contenedor.
            self.frame_tablero,
            # Texto con ambas posiciones.
            text=f"Pícaro: Sala {e.sala_picaro} ({estado_picaro})   |   Guardián: Sala {e.sala_guardian}",
        ).pack(anchor=tk.W, pady=(0, 6))

        # LIB tk.Canvas: lienzo donde se dibujan figuras (círculos, líneas, textos).
        canvas = tk.Canvas(self.frame_tablero, bg="#fafafa", height=250, highlightthickness=1, highlightbackground="#cccccc")
        # Lo estira.
        canvas.pack(fill=tk.BOTH, expand=True)

        # Posición (x, y) en el lienzo de cada sala.
        # [C5] MODIFICABLE: al cambiar el mapa, hay que ajustar estas coordenadas para dibujar las salas.
        posiciones = {
            # Sala 1.
            1: (80, 125),
            # Sala 2.
            2: (210, 55),
            # Sala 3.
            3: (210, 195),
            # Sala 4.
            4: (350, 125),
            # Sala 5.
            5: (480, 125),
        }

        # Aristas
        # Conjunto de líneas ya dibujadas (para no dibujar cada conexión dos veces).
        dibujadas = set()
        # Recorre cada sala con sus vecinas.
        for origen, vecinas in MAPA.items():
            # Recorre cada vecina.
            for destino in vecinas:
                # Par ordenado (menor, mayor) que identifica la conexión.
                par = tuple(sorted((origen, destino)))
                # Si ya se dibujó...
                if par in dibujadas:
                    # ...la salta.
                    continue
                # La marca como dibujada.
                dibujadas.add(par)
                # Coordenadas de la sala de origen.
                x1, y1 = posiciones[origen]
                # Coordenadas de la sala de destino.
                x2, y2 = posiciones[destino]
                # LIB canvas.create_line: dibuja la línea entre las dos salas.
                canvas.create_line(x1, y1, x2, y2, width=2, fill="#888888")

        # Nodos (Salas)
        # Radio de cada círculo.
        r = 36
        # Recorre cada sala con su posición.
        for sala, (x, y) in posiciones.items():
            # Tesoro de la sala.
            tesoro_sala = TESOROS[sala]
            # ¿Ya se recogió el tesoro de esta sala?
            recogido = sala in e.tesoros_recogidos
            # Color de fondo: verde claro para la sala 1 (entrada), amarillo claro para las demás.
            color_fondo = "#e8f5e9" if sala == 1 else "#fff8e1"
            # Si el tesoro ya fue recogido...
            if recogido and tesoro_sala > 0:
                # ...la sala se pinta gris.
                color_fondo = "#eeeeee"

            # Color del borde por defecto.
            borde = "#444444"
            # Grosor del borde por defecto.
            grosor = 2
            # Si pícaro y guardián están juntos...
            if e.sala_picaro == sala and e.sala_guardian == sala:
                # ...borde morado.
                borde = "#6a1b9a"
                # Borde grueso.
                grosor = 3
            # Si solo está el pícaro...
            elif e.sala_picaro == sala:
                # ...borde azul.
                borde = "#1565c0"
                # Borde grueso.
                grosor = 3
            # Si solo está el guardián...
            elif e.sala_guardian == sala:
                # ...borde rojo.
                borde = "#c62828"
                # Borde grueso.
                grosor = 3

            # LIB canvas.create_oval: dibuja el círculo de la sala.
            canvas.create_oval(x - r, y - r, x + r, y + r, fill=color_fondo, outline=borde, width=grosor)
            # LIB canvas.create_text: escribe "Sala N" en la parte alta del círculo.
            canvas.create_text(x, y - 14, text=f"Sala {sala}", font=("Segoe UI", 9, "bold"))

            # Si la sala tiene tesoro...
            if tesoro_sala > 0:
                # Texto: "Vacía" si ya se recogió; si no, "Tesoro: N".
                txt_t = "Vacía" if recogido else f"Tesoro: {tesoro_sala}"
                # Escribe el texto en el centro.
                canvas.create_text(x, y, text=txt_t, font=("Segoe UI", 8), fill="#555555")
            # Si no tiene tesoro (la sala 1)...
            else:
                # ...escribe "Entrada".
                canvas.create_text(x, y, text="Entrada", font=("Segoe UI", 8), fill="#555555")

            # Si pícaro y guardián están en esta sala...
            if e.sala_picaro == sala and e.sala_guardian == sala:
                # "Pícaro*" si está escondido; "Pícaro" si no.
                txt_p = "Pícaro*" if getattr(e, "escondido", False) else "Pícaro"
                # Escribe ambos nombres en morado.
                canvas.create_text(x, y + 16, text=f"{txt_p} | Guardián", font=("Segoe UI", 7, "bold"), fill="#6a1b9a")
            # Si solo está el pícaro...
            elif e.sala_picaro == sala:
                # "Pícaro*" si está escondido; "Pícaro" si no.
                txt_p = "Pícaro*" if getattr(e, "escondido", False) else "Pícaro"
                # Escribe el nombre en azul.
                canvas.create_text(x, y + 16, text=txt_p, font=("Segoe UI", 8, "bold"), fill="#1565c0")
            # Si solo está el guardián...
            elif e.sala_guardian == sala:
                # Escribe "Guardián" en rojo.
                canvas.create_text(x, y + 16, text="Guardián", font=("Segoe UI", 8, "bold"), fill="#c62828")

        # Escribe la leyenda de colores en la parte baja del lienzo.
        canvas.create_text(
            # Posición x.
            10,
            # Posición y.
            236,
            # Alinea el texto a la izquierda.
            anchor=tk.W,
            # Texto de la leyenda.
            text="Leyenda: Azul = Pícaro (Tú)   |   Rojo = Guardián (PNJ)   |   * = Escondido",
            # Tipo de letra.
            font=("Segoe UI", 8),
            # Color.
            fill="#555555",
        )

    # Borra todos los botones del cuadro de acciones.
    def _limpiar_acciones(self) -> None:
        # Recorre los widgets hijos.
        for widget in self.frame_acciones.winfo_children():
            # Elimina cada uno.
            widget.destroy()

    # Devuelve el texto del botón: nombre de la acción + una pista corta.
    def _etiqueta_accion(self, accion: Hashable) -> str:
        # Comprueba que haya un juego.
        assert self.juego is not None
        # Texto base de la acción.
        desc = self.juego.describir_accion(accion)
        # Diccionario de pistas por acción.
        # [C6] MODIFICABLE: al cambiar daños o reglas, hay que actualizar estas pistas.
        pistas = {
            # Pista de la Espada.
            "Espada": "d4 daño (siempre acierta)",
            # Pista del Golpe sagrado.
            "Golpe sagrado": "d6: 4+ hace 6 daño",
            # Pista del Escudo.
            "Escudo": "-3 al próximo daño",
            # Pista de la Poción.
            "Poción": "recupera d4+2 PV (1 uso)",
            # Pista de Esconderse.
            "Esconderse": "dificulta captura",
        }
        # Si la acción tiene pista...
        if desc in pistas:
            # ...devuelve nombre + pista en dos líneas.
            return f"{desc}\n({pistas[desc]})"
        # Si es Caminar...
        if desc.startswith("Caminar"):
            # ...agrega su pista.
            return f"{desc}\n(d6: 1-2 sube ruido)"
        # Si es Correr...
        if desc.startswith("Correr"):
            # ...agrega su pista.
            return f"{desc}\n(+1 ruido)"
        # Cualquier otra acción: solo el texto.
        return desc

    # Crea un botón por cada acción legal de la persona.
    def _mostrar_acciones_persona(self) -> None:
        # Comprueba que haya un juego.
        assert self.juego is not None
        # Borra los botones anteriores.
        self._limpiar_acciones()
        # Acciones legales en el estado actual.
        acciones = self.juego.acciones_legales(self.estado)
        # Recorre cada acción con su posición.
        for idx, accion in enumerate(acciones):
            # Crea el botón de la acción.
            btn = ttk.Button(
                # Contenedor.
                self.frame_acciones,
                # Texto con pista.
                text=self._etiqueta_accion(accion),
                # Al hacer clic juega esa acción (a=accion fija la acción de este botón).
                command=lambda a=accion: self._jugar_accion_persona(a),
            )
            # LIB grid: acomoda los botones en 2 columnas.
            btn.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=4, pady=4)
        # Las dos columnas se reparten el ancho por igual.
        self.frame_acciones.columnconfigure(0, weight=1)
        # Segunda columna.
        self.frame_acciones.columnconfigure(1, weight=1)

    # Juega la acción que la persona eligió con un botón.
    def _jugar_accion_persona(self, accion: Hashable) -> None:
        # Comprueba que haya juego y dado.
        assert self.juego is not None and self.dado is not None
        # Cuenta el turno.
        self.numero_turno += 1
        # Nombre del personaje de la persona.
        quien = self.juego.nombre_persona
        # Aplica la acción tirando el dado una vez.
        resultado = self.juego.aplicar(self.estado, accion, self.dado)
        # Texto de la acción.
        desc = self.juego.describir_accion(accion)

        # Agrega el turno al registro.
        self.turnos.append(
            {
                # Número de turno.
                "turno": self.numero_turno,
                # Quién jugó.
                "jugador": quien,
                # Estado antes de jugar.
                "estado": a_json(self.estado),
                # Acción jugada.
                "accion": desc,
                # Lo que salió en el dado.
                "tirada": resultado.tirada,
            }
        )
        # Anota el turno en el historial.
        self._agregar_log(f"Turno {self.numero_turno} ({quien}): {desc} | Dado: {resultado.tirada}\n")
        # Actualiza la etiqueta del último evento.
        self.lbl_ultimo_evento.config(
            text=f"Último turno: {quien} usó {desc} (Dado: {resultado.tirada})"
        )
        # El nuevo estado es el que resultó del dado.
        self.estado = resultado.estado
        # Redibuja todo (y pasa el turno al PNJ si corresponde).
        self._actualizar_vista()

    # Lanza el cálculo del PNJ en un hilo para no congelar la ventana.
    def _ejecutar_turno_pnj(self) -> None:
        # Comprueba que haya juego y agente.
        assert self.juego is not None and self.agente is not None
        # Marca que el PNJ está pensando.
        self.pensando_pnj = True
        # Desactiva el botón de nueva partida mientras piensa.
        self.btn_nueva.config(state=tk.DISABLED)
        # Desactiva el combo mientras piensa.
        self.combo_opcion.config(state=tk.DISABLED)
        # Copia local del juego (el hilo no debe depender de self.* que puede cambiar).
        juego = self.juego
        # Copia local del estado.
        estado = self.estado
        # Copia local del agente.
        agente = self.agente

        # Función que se ejecutará en el hilo.
        def tarea() -> None:
            # Calcula la acción del PNJ (recorre el árbol completo).
            accion = agente.elegir_accion(juego, estado)
            # Guarda la decisión con valores, nodos y tiempo.
            decision = agente.ultima_decision
            # LIB root.after(0, ...): pide al hilo principal de Tkinter ejecutar la función (Tkinter no es seguro entre hilos).
            self.root.after(0, lambda: self._completar_turno_pnj(accion, decision))

        # LIB threading.Thread: crea el hilo (daemon=True: se cierra con el programa) y lo arranca.
        threading.Thread(target=tarea, daemon=True).start()

    # Se ejecuta cuando el PNJ terminó de pensar: aplica su acción y muestra su decisión.
    def _completar_turno_pnj(self, accion: Hashable, decision: Any) -> None:
        # Ya no está pensando.
        self.pensando_pnj = False
        # Reactiva el botón de nueva partida.
        self.btn_nueva.config(state=tk.NORMAL)
        # Reactiva el combo (en solo lectura).
        self.combo_opcion.config(state="readonly")
        # Comprueba que haya juego y dado.
        assert self.juego is not None and self.dado is not None
        # Cuenta el turno.
        self.numero_turno += 1
        # Nombre del personaje del PNJ.
        quien = self.juego.nombre_pnj
        # Aplica la acción tirando el dado una vez.
        resultado = self.juego.aplicar(self.estado, accion, self.dado)
        # Texto de la acción.
        desc = self.juego.describir_accion(accion)

        # Actualizar panel de IA
        # Borra el panel de IA.
        self._limpiar_texto(self.txt_ia)
        # Primera línea del panel: turno y acción elegida.
        lineas = [f"Turno {self.numero_turno} · {quien} eligió: {desc}", ""]
        # Encabezado de la lista de valores.
        lineas.append("Valores (+1 PNJ, -1 Tú, 0 Empate):")
        # Recorre el valor de cada acción.
        for a, val in decision.valores:
            # Marca la acción elegida.
            marca = "  <-- ELEGIDA" if a == decision.accion else ""
            # Agrega la línea con nombre alineado, valor exacto y marca.
            lineas.append(f"  {self.juego.describir_accion(a):<22} {formatear_valor(val)}{marca}")
        # Si hubo empate...
        if decision.hubo_empate:
            # ...lo avisa.
            lineas.append("\n(Empate en mejor valor: se escoge la primera)")
        # Contador de nodos de la decisión.
        n = decision.nodos
        # Agrega los nodos recorridos por tipo.
        lineas.append(
            f"\nNodos: {n.total} (MAX {n.max}, MIN {n.min}, AZAR {n.azar}, Term {n.terminal})"
        )
        # Agrega el tiempo de cálculo.
        lineas.append(f"Tiempo: {decision.segundos:.3f} s")
        # Habilita temporalmente el cuadro para poder escribir.
        self.txt_ia.config(state=tk.NORMAL)
        # Inserta todas las líneas desde el inicio.
        self.txt_ia.insert("1.0", "\n".join(lineas))
        # Lo vuelve a dejar en solo lectura.
        self.txt_ia.config(state=tk.DISABLED)

        # Agrega el turno del PNJ al registro.
        self.turnos.append(
            {
                # Número de turno.
                "turno": self.numero_turno,
                # Quién jugó.
                "jugador": quien,
                # Estado antes de jugar.
                "estado": a_json(self.estado),
                # Valor exacto de cada acción.
                "valores": {self.juego.describir_accion(a): str(v) for a, v in decision.valores},
                # Valor de la acción elegida.
                "valor": str(decision.valor),
                # Si hubo empate.
                "hubo_empate": decision.hubo_empate,
                # Nodos por tipo.
                "nodos": {
                    "total": n.total,
                    "max": n.max,
                    "min": n.min,
                    "azar": n.azar,
                    "terminal": n.terminal,
                },
                # Tiempo de cálculo.
                "segundos": decision.segundos,
                # Acción jugada.
                "accion": desc,
                # Lo que salió en el dado.
                "tirada": resultado.tirada,
            }
        )
        # Anota el turno en el historial.
        self._agregar_log(f"Turno {self.numero_turno} ({quien}): {desc} | Dado: {resultado.tirada}\n")
        # Actualiza la etiqueta del último evento.
        self.lbl_ultimo_evento.config(
            text=f"Último turno: {quien} usó {desc} (Dado: {resultado.tirada})"
        )
        # El nuevo estado es el que resultó del dado.
        self.estado = resultado.estado
        # Redibuja todo (y pasa el turno a la persona o termina la partida).
        self._actualizar_vista()

    # Guarda la partida terminada en un JSON y devuelve su ruta.
    def _guardar_partida(self, final: str) -> Path:
        # Comprueba que haya juego y dado.
        assert self.juego is not None and self.dado is not None
        # LIB Path.mkdir: crea la carpeta de partidas si no existe.
        CARPETA_REGISTROS.mkdir(parents=True, exist_ok=True)
        # LIB datetime.now().strftime: fecha y hora con microsegundos para un nombre único.
        marca = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        # Ruta del archivo: partida_opcion<N>_semilla<S>_<fecha>.json
        ruta = CARPETA_REGISTROS / f"partida_opcion{self.codigo_opcion}_semilla{self.dado.semilla}_{marca}.json"
        # Diccionario con todo lo que se guarda.
        registro = {
            # Número de opción.
            "opcion": self.codigo_opcion,
            # Nombre del juego.
            "juego": self.juego.nombre,
            # Semilla de los dados.
            "semilla": self.dado.semilla,
            # Si se usó caché.
            "usar_cache": self.var_cache.get(),
            # Registro de todos los turnos.
            "turnos": self.turnos,
            # Estado final convertido a JSON.
            "estado_final": a_json(self.estado),
            # Utilidad final (+1, 0, -1).
            "utilidad": self.juego.utilidad(self.estado),
            # Mensaje de resultado.
            "resultado": final,
        }
        # LIB json.dumps: convierte el registro a texto JSON (acentos legibles, sangría de 2 espacios) y lo escribe.
        ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
        # Devuelve la ruta del archivo.
        return ruta

    # Método estático: no usa "self"; borra el contenido de un cuadro de texto.
    @staticmethod
    def _limpiar_texto(widget: scrolledtext.ScrolledText) -> None:
        # Habilita el cuadro para poder borrar.
        widget.config(state=tk.NORMAL)
        # Borra desde la línea 1 hasta el final.
        widget.delete("1.0", tk.END)
        # Lo vuelve a dejar en solo lectura.
        widget.config(state=tk.DISABLED)

    # Agrega una línea al historial de turnos.
    def _agregar_log(self, texto: str) -> None:
        # Habilita el cuadro para poder escribir.
        self.txt_log.config(state=tk.NORMAL)
        # Inserta el texto al final.
        self.txt_log.insert(tk.END, texto)
        # Desplaza la vista hasta el final.
        self.txt_log.see(tk.END)
        # Lo vuelve a dejar en solo lectura.
        self.txt_log.config(state=tk.DISABLED)


# Función principal: crea la ventana y arranca la aplicación.
def main() -> None:
    # LIB tk.Tk: crea la ventana raíz.
    root = tk.Tk()
    # Crea la aplicación dentro de la ventana.
    AplicacionGUI(root)
    # LIB root.mainloop: mantiene la ventana abierta y atiende clics y eventos hasta que se cierre.
    root.mainloop()


# Solo se ejecuta si el archivo se corre directamente (python -m src.gui.main), no si se importa.
if __name__ == "__main__":
    # Arranca la aplicación.
    main()
