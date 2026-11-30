"""Opciones del enunciado implementadas por el equipo, por número de opción."""

from __future__ import annotations

from .contrato import Juego
from .opcion1_cripta import Cripta
from .opcion3_guarida import Guarida

OPCIONES: dict[str, type[Juego]] = {
    "1": Cripta,
    "3": Guarida,
}
