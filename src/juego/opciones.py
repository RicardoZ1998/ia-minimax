"""Opciones del enunciado implementadas por el equipo, por número de opción."""

# LIB __future__.annotations: permite escribir tipos como "dict[str, type[Juego]]" y "int | None" sin errores
# en versiones antiguas de Python; solo afecta a las anotaciones, no cambia cómo se ejecuta el programa.
from __future__ import annotations

# Importa la clase base "Juego" (el contrato) solo para poder anotar el tipo del diccionario de abajo.
from .contrato import Juego
# Importa la clase de la Opción 1 (La cripta del nigromante).
from .opcion1_cripta import Cripta
# Importa la clase de la Opción 3 (La guarida del dragón).
from .opcion3_guarida import Guarida

# Diccionario que relaciona el número de opción (texto) con la clase del juego.
# Consola, GUI y experimentos lo usan para saber qué opciones existen y crear el juego elegido.
# [C1] MODIFICABLE: si se requiere agregar/quitar una opción (por ejemplo la 2, el puente), se agrega
#      o se quita aquí una línea "clave": Clase (y se importa la clase arriba).
OPCIONES: dict[str, type[Juego]] = {
    # Opción "1" -> clase Cripta.
    "1": Cripta,
    # Opción "3" -> clase Guarida.
    "3": Guarida,
}
