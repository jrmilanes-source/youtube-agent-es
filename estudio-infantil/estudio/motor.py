"""Descarga, una sola vez, la IA musical y el transcriptor. Son gratuitos y no piden cuenta."""
import io
import os
import shutil
import urllib.request
import zipfile

from . import rutas

VERSION = "2e59c9d00d62c86ddb3d3b779203a20663f001f7"  # ACE-Step 1.5 (MIT), la versión probada
CODIGO = f"https://codeload.github.com/ace-step/ACE-Step-1.5/zip/{VERSION}"
MODELOS = [
    ("ACE-Step/Ace-Step1.5", ".", ["acestep-5Hz-lm*"]),  # el modelo de lenguaje no se usa
    ("Systran/faster-whisper-small", "whisper-small", []),
]
TOTAL = 6.85e9
LISTO = "listo.txt"


def preparado():
    return (rutas.MODELOS / LISTO).exists() and (rutas.MOTOR / "acestep").is_dir()


def _ocupado(carpeta):
    total = 0
    for raiz, _, ficheros in os.walk(carpeta):
        for f in ficheros:
            try:
                total += os.path.getsize(os.path.join(raiz, f))
            except OSError:
                pass  # se renombra mientras se descarga
    return total


def progreso():
    return 100 if preparado() else min(99, int(100 * _ocupado(rutas.MODELOS) / TOTAL))


def preparar():
    if preparado():
        return
    rutas.DATOS.mkdir(parents=True, exist_ok=True)
    libre = shutil.disk_usage(rutas.DATOS).free + _ocupado(rutas.MODELOS)
    if libre < TOTAL + 1e9:
        raise RuntimeError(f"Hacen falta 8 GB libres en el disco y solo hay {libre / 1e9:.1f} GB.")
    if not (rutas.MOTOR / "acestep").is_dir():
        with urllib.request.urlopen(CODIGO, timeout=120) as r:
            paquete = zipfile.ZipFile(io.BytesIO(r.read()))
        temporal = rutas.DATOS / "motor.parcial"
        shutil.rmtree(temporal, ignore_errors=True)
        raiz = f"ACE-Step-1.5-{VERSION}/"
        paquete.extractall(temporal, [n for n in paquete.namelist() if n.startswith((raiz + "acestep/", raiz + "LICENSE"))])
        shutil.rmtree(rutas.MOTOR, ignore_errors=True)
        (temporal / raiz).rename(rutas.MOTOR)
        shutil.rmtree(temporal, ignore_errors=True)
    from huggingface_hub import snapshot_download
    for repo, destino, fuera in MODELOS:
        snapshot_download(repo, local_dir=rutas.MODELOS / destino, ignore_patterns=fuera)
    (rutas.MODELOS / LISTO).write_text(VERSION)


if __name__ == "__main__":
    preparar()
