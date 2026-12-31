"""Prueba real con la aplicación abierta: crea una canción corta y su vídeo, y comprueba el resultado.

    python tests/prueba_completa.py [carpeta donde guardar el vídeo]
"""
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8765"
LETRA = "El sol sale ya para jugar,\ntodos los niños van a cantar.\n\nLa la la, canta conmigo,\nla la la, baila conmigo."


def pide(ruta, datos=None):
    r = urllib.request.Request(BASE + ruta, None if datos is None else json.dumps(datos).encode(),
                               {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as x:
        return x.read()


def espera(id_, leer, minutos):
    limite, visto = time.time() + 60 * minutos, None
    while time.time() < limite:
        x = leer(json.loads(pide(f"/api/proyectos/{id_}")))
        if x["estado"] not in ("espera", "haciendo"):
            return x
        e = json.loads(pide("/api/estado"))
        a = e["actual"] or {}
        ahora = (a.get("fase"), (e["descarga"] if a.get("fase") == "motor" else a.get("avance") or 0) // 20)
        if ahora != visto:
            visto = ahora
            print(time.strftime("%H:%M:%S"), a.get("fase"), "descarga", e["descarga"], "avance", a.get("avance"), flush=True)
        time.sleep(2)
    raise SystemExit("Tarda demasiado")


def main():
    inicio = time.time()
    id_ = json.loads(pide("/api/proyectos", {"titulo": "Prueba", "letra": LETRA, "estilo": "alegre", "versiones": 1}))["id"]
    v = espera(id_, lambda p: p["versiones"][0], 60)
    print("canción:", v, f"{time.time() - inicio:.0f} s", flush=True)
    assert v["estado"] == "listo", v
    inicio = time.time()
    pide(f"/api/proyectos/{id_}/video", {"n": 1})
    v = espera(id_, lambda p: p["video"], 30)
    print("vídeo:", v, f"{time.time() - inicio:.0f} s", flush=True)
    assert v["estado"] == "listo", v
    salida = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    salida.mkdir(parents=True, exist_ok=True)
    for f in ("video.mp4", "miniatura.jpg", "cancion-1.wav"):
        (salida / f).write_bytes(pide(f"/archivos/{id_}/{f}"))
    import imageio_ffmpeg
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-i", str(salida / "video.mp4"), "-af", "volumedetect",
                        "-vf", "blackdetect=d=1", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    print("\n".join(l for l in r.split("\n") if re.search("Duration|Stream|mean_volume|black_start", l)))
    volumen = float(re.search(r"mean_volume: (-?[\d.]+)", r)[1])
    assert "1920x1080" in r and "Audio: aac" in r and -30 < volumen < -8 and "black_start" not in r


if __name__ == "__main__":
    main()
