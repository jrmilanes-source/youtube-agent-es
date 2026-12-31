"""Vídeo hecho con los clips de tus personajes, cortados al compás y con la letra de karaoke.

Se usa cuando hay `clips/clips.json` junto a la aplicación o en su carpeta de datos:
    {"nombre": "Nombre del canal", "clips": [{"archivo": "bano/pompas.mp4", "temas": "burbuj espuma", "comodin": false}]}
`temas` son comienzos de palabra de la letra que piden ese clip; un `comodin` sirve para cualquier canción; con `solo`,
el clip se usa únicamente si la canción habla de eso (la nieve no sale en una canción de verano).
"""
import json
import math
import subprocess
from pathlib import Path

from . import rutas
from .iconos import _coincide, palabras

FPS = 24
CARPETA = next((c for c in (rutas.DATOS / "clips", rutas.APP.parent / "clips") if (c / "clips.json").is_file()),
               rutas.DATOS / "clips")
# Encuadres para que un clip repetido no parezca el mismo: escala y esquina del recorte de 1920 x 1080
ENCUADRES = {"": None, "cerca": (2240, 1260, 160, 40), "izquierda": (2400, 1350, 0, 130), "derecha": (2400, 1350, 480, 130)}


def biblioteca():
    try:
        datos = json.loads((CARPETA / "clips.json").read_text("utf-8"))
        clips = [c for c in datos["clips"] if (CARPETA / c["archivo"]).is_file()]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if sum(bool(c.get("comodin")) and not c.get("solo") for c in clips) < 3:
        return None  # con menos no se puede ilustrar una canción cualquiera
    return {"nombre": datos.get("nombre", ""), "clips": clips}


def _duracion(ruta):
    import imageio_ffmpeg
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-i", str(ruta)], capture_output=True)
    for l in r.stderr.decode("utf-8", "replace").split("\n"):
        if "Duration:" in l:
            h, m, s = l.split("Duration:")[1].split(",")[0].split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"El clip {ruta.name} está dañado.")


def cortes(duracion, bpm, primero, maximo):
    """Segundos en los que cambia la imagen: siempre en un golpe fuerte y sin pasar de lo que dura un clip."""
    pulso = 60 / bpm
    golpes = max(1, int(maximo / pulso + 1e-6))
    golpes = golpes // 4 * 4 or golpes  # compases enteros si caben
    paso, t = golpes * pulso, primero % pulso
    while t < .8:
        t += paso if t + paso <= maximo else pulso
    salida = [0.0]
    while t < duracion - 1:
        salida.append(t)
        t += paso
    if duracion - salida[-1] > maximo:
        salida.append(t - paso + max(1, golpes - math.ceil(1 / pulso)) * pulso)
    return salida


def permitidos(titulo, lineas, clips):
    toda = set(palabras(titulo)).union(*(palabras(l["texto"]) for l in lineas))
    return [c for c in clips if not c.get("solo") or any(_coincide(p, k) for p in toda for k in c["solo"].split())]


def elegir(titulo, lineas, tiempos, duracion, clips):
    """Un clip por corte: el que pida la letra de ese momento, sin repetir los últimos."""
    clips = permitidos(titulo, lineas, clips)

    def puntos(c, ps):
        claves = c.get("temas", "").split()
        return sum(any(_coincide(p, k) for k in claves) for p in set(ps))

    toda = palabras(titulo) + [p for l in lineas for p in palabras(l["texto"])]
    general = {c["archivo"]: puntos(c, toda) for c in clips}
    salida, usos, ultimo = [], {}, {}
    for k, a in enumerate(tiempos):
        b = tiempos[k + 1] if k + 1 < len(tiempos) else duracion
        ahora = [p for l in lineas if l["inicio"] < b - .4 and l["fin"] > a + .4 for w, i, f in l["palabras"]
                 if i < b - .2 and f > a - .2 for p in palabras(w)]

        def nota(c):
            n = c["archivo"]
            hace = k - ultimo[n] if n in ultimo else 99
            directo = puntos(c, ahora)
            return (3 * min(2, directo) + min(2, general[n]) + (.5 if c.get("comodin") else 0)
                    - (9 if hace == 1 else 3 if hace == 2 else 1.5 if hace < 5 else 0) - .6 * usos.get(n, 0))

        aptos = [c for c in clips if c.get("comodin") or puntos(c, ahora) or general[c["archivo"]] >= 2]
        c = max(aptos, key=nota)
        n = c["archivo"]
        usos[n], ultimo[n] = usos.get(n, 0) + 1, k
        salida.append((n, list(ENCUADRES)[(usos[n] - 1) % len(ENCUADRES)]))
    return salida


def portada(proyecto, lineas, clips, usados):
    """El clip de la miniatura: el que mejor va con toda la canción."""
    toda = palabras(proyecto["titulo"]) * 3 + [p for l in lineas for p in palabras(l["texto"])]

    def nota(c):
        claves = c.get("temas", "").split()
        return (sum(any(_coincide(p, k) for k in claves) for p in toda), bool(c.get("portada")), c["archivo"] in usados)
    return max(permitidos(proyecto["titulo"], lineas, clips), key=nota)["archivo"]


# ---------- letra ----------
CABECERA = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Letra,Baloo 2,104,&H003BD4FF,&H00FFFFFF,&H006B1F3B,&H806B1F3B,0,0,0,0,100,100,0,0,1,8,3,2,130,130,34,1
Style: Titulo,Baloo 2,190,&H003BD4FF,&H00FFFFFF,&H006B1F3B,&H806B1F3B,0,0,0,0,100,100,0,0,1,14,6,2,80,80,120,1
Style: Nombre,Baloo 2,92,&H00FFFFFF,&H00FFFFFF,&H006B1F3B,&H806B1F3B,0,0,0,0,100,100,0,0,1,8,3,2,80,80,44,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _hora(t):
    cs = round(max(0, t) * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _limpio(t):
    return " ".join(t.replace("\\", "").replace("{", "(").replace("}", ")").split())


def subtitulos(titulo, nombre, lineas, duracion):
    salida = [CABECERA]

    def pon(a, b, estilo, texto):
        if b > a:
            salida.append(f"Dialogue: 0,{_hora(a)},{_hora(b)},{estilo},,0,0,0,,{texto}\n")

    entrada = r"{\fscx30\fscy30\t(0,260,\fscx108\fscy108)\t(260,420,\fscx100\fscy100)\fad(80,200)}"
    fin = min(6.5, (lineas[0]["inicio"] if lineas else 6) - .7)
    if fin > 1.5:
        pon(.5, fin, "Titulo", entrada + _limpio(titulo))
        if nombre:
            pon(.9, fin, "Nombre", r"{\fad(300,200)}" + _limpio(nombre))
    b = 0
    for k, l in enumerate(lineas):
        a = max(b, l["inicio"] - .45)  # nunca dos líneas a la vez: la pantalla daría un salto
        b = l["fin"] + .9
        if k + 1 < len(lineas):
            b = min(b, max(l["fin"], lineas[k + 1]["inicio"] - .45))
        texto, t = r"{\fad(120,100)}", a
        for w, i, f in l["palabras"]:
            if i > t + .005:
                texto += r"{\k%d}" % round((i - t) * 100)
                t = i
            dura = max(5, round((min(f, i + 1.2) - t) * 100))
            texto += r"{\kf%d}%s " % (dura, _limpio(w))
            t += dura / 100
        pon(a, b, "Letra", texto.strip())
    ultima = lineas[-1]["fin"] if lineas else duracion
    if duracion - ultima > 3.2:
        pon(max(ultima + 1.1, duracion - 6.5), duracion - .3, "Titulo", entrada + r"{\fs150}¡Hasta pronto!")
    return "".join(salida)


# ---------- montaje ----------
def _ejecutar(orden, carpeta, avisar=None, total=1):
    ultimas = []
    with subprocess.Popen(orden, cwd=carpeta, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                          encoding="utf-8", errors="replace") as p:
        for l in p.stdout:
            if l.startswith("out_time_us="):
                valor = l.split("=")[1].strip()
                if avisar and valor.isdigit():
                    avisar(min(99, int(int(valor) / 1e4 / total)))
            elif "=" not in l:
                ultimas = (ultimas + [l])[-12:]
    if p.returncode:
        raise RuntimeError("No se pudo guardar el vídeo: " + "".join(ultimas)[-500:])


def montar(proyecto, audio, lineas, bpm, primero, duracion, carpeta, avisar=lambda p: None):
    import shutil

    import imageio_ffmpeg
    b = biblioteca()
    carpeta, ff = Path(carpeta), imageio_ffmpeg.get_ffmpeg_exe()
    largos = {c["archivo"]: _duracion(CARPETA / c["archivo"]) for c in b["clips"]}
    clips = [c for c in b["clips"] if largos[c["archivo"]] >= 2.5]
    maximo = min(largos[c["archivo"]] for c in clips) - .08
    tiempos = cortes(duracion, bpm, primero, maximo)
    elegidos = elegir(proyecto["titulo"], lineas, tiempos, duracion, clips)
    marcas = [round(t * FPS) for t in tiempos] + [round(duracion * FPS)]
    entradas, filtros = [], []
    for k, (n, encuadre) in enumerate(elegidos):
        cuadros = marcas[k + 1] - marcas[k]
        sobra = max(0, largos[n] - .06 - cuadros / FPS)
        entradas += ["-ss", f"{sobra * (0 if not encuadre else 1):.3f}", "-t", f"{cuadros / FPS + .5:.3f}", "-i", str(CARPETA / n)]
        e = ENCUADRES[encuadre]
        escala = f"scale={e[0]}:{e[1]}:flags=bicubic,crop=1920:1080:{e[2]}:{e[3]}" if e else "scale=1920:1080:flags=bicubic"
        filtros.append(f"[{k}:v]{escala},setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=1,"
                       f"trim=end_frame={cuadros},setpts=PTS-STARTPTS,format=yuv420p[v{k}]")
    # Rutas relativas a la carpeta: en Windows, ffmpeg no admite C:\ dentro de los filtros
    (carpeta / "letra.ass").write_text(subtitulos(proyecto["titulo"], b["nombre"], lineas, duracion), "utf-8")
    (carpeta / "fuente").mkdir(exist_ok=True)
    shutil.copy(rutas.FUENTE, carpeta / "fuente" / "Baloo2.ttf")
    n = len(elegidos)
    filtros.append("".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0,ass=letra.ass:fontsdir=fuente,"
                   f"fade=t=in:d=0.4,fade=t=out:st={duracion - .6:.2f}:d=0.6[v]")
    filtros.append(f"[{n}:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")
    (carpeta / "montaje.txt").write_text(";\n".join(filtros), "utf-8")
    _ejecutar([ff, "-y", "-hide_banner", "-loglevel", "error", "-nostdin", "-progress", "pipe:1", *entradas,
               "-i", str(Path(audio).resolve()), "-/filter_complex", "montaje.txt", "-map", "[v]", "-map", "[a]",
               "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-maxrate", "11M", "-bufsize", "22M",
               "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-c:a", "aac", "-b:a", "256k", "-t", f"{duracion:.3f}", "-movflags", "+faststart", "video.parcial.mp4"],
              carpeta, avisar, duracion)
    (carpeta / "video.parcial.mp4").replace(carpeta / "video.mp4")
    shutil.rmtree(carpeta / "fuente", ignore_errors=True)
    for f in ("letra.ass", "montaje.txt"):
        (carpeta / f).unlink(missing_ok=True)
    return elegidos


def fotograma(archivo, segundo=1.0):
    """PNG de un clip, para la miniatura."""
    import imageio_ffmpeg
    return subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-ss", str(segundo), "-i",
                           str(CARPETA / archivo), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"],
                          capture_output=True, check=True).stdout
