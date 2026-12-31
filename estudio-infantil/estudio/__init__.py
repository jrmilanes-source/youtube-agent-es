"""Estudio Infantil: de una letra a un vídeo de canción infantil."""
import os
import sys

if sys.platform == "win32":
    # Las bibliotecas de Visual C++ que instala msvc-runtime: sin ellas, un Windows recién instalado no carga la IA
    os.add_dll_directory(sys.prefix)
