"""Dónde vive cada cosa. ESTUDIO_DATOS permite mover modelos y proyectos a otro disco."""
import os
from pathlib import Path

APP = Path(__file__).resolve().parent
DATOS = Path(os.environ.get("ESTUDIO_DATOS") or APP.parent / "datos").resolve()
MOTOR = DATOS / "motor"
MODELOS = DATOS / "modelos"
PROYECTOS = DATOS / "proyectos"
FUENTE = APP / "recursos" / "Baloo2.ttf"
