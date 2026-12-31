"""Monta el vídeo: escenas animadas al ritmo de la canción con la letra tipo karaoke.

    python -m estudio.video proyecto.json cancion.wav sincronia.json carpeta_de_salida
"""
import json
import math
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
import skia

from . import dibujo as d
from .iconos import fondo_de, iconos_de
from .letra import partes

FPS = 30
CAMBIO = 0.7  # segundos de la cortinilla entre escenas


# ---------- música ----------
def analizar(ruta, bpm):
    """Volumen de 0 a 1 por fotograma y el pulso real: (volumen, bpm, segundo del primer golpe, duración)."""
    import soundfile as sf
    audio, hz = sf.read(ruta, dtype="float32", always_2d=True)
    mono = audio.mean(1)
    duracion = len(mono) / hz
    salto = hz // 100
    n = len(mono) // salto
    energia = np.sqrt((mono[:n * salto].reshape(n, salto) ** 2).mean(1) + 1e-9)
    ataque = np.maximum(0, np.diff(np.log(energia + 1e-3), prepend=np.log(energia[0] + 1e-3)))
    t = np.arange(n) / 100
    mejor = max(((abs((ataque * np.exp(-2j * np.pi * t * b / 60)).sum()), b)
                 for b in np.arange(bpm * .96, bpm * 1.04, .05)))
    b = mejor[1]
    fase = np.angle((ataque * np.exp(-2j * np.pi * t * b / 60)).sum())
    primero = (-fase / (2 * np.pi) * 60 / b) % (60 / b)
    suave = np.convolve(energia, np.ones(5) / 5, "same")
    suave = np.clip(suave / (np.percentile(suave, 95) + 1e-9), 0, 1)
    fotogramas = int(duracion * FPS)
    return suave[np.minimum(n - 1, (np.arange(fotogramas) * 100 / FPS).astype(int))], b, primero, duracion


# ---------- guion ----------
def escenas(texto, lineas, duracion, titulo):
    """Una escena por parte cantada: [{inicio, fondo, elenco, estribillo}]"""
    ps = partes(texto)
    general = fondo_de(titulo + " " + texto) or "prado"
    variedad = [f for f in ("prado", "playa", "mar", "espacio", "noche", "bano") if f != general]
    if general in ("noche",):
        variedad = ["espacio", "noche"]  # una nana no se va a la playa
    az = random.Random(titulo)
    elenco = list(d.ELENCO)
    az.shuffle(elenco)
    salida, estrofas = [], 0
    for k in sorted({l["parte"] for l in lineas}):
        estribillo = ps[k]["tipo"] == "Chorus"
        if estribillo:
            fondo = general
        else:
            fondo = fondo_de(" ".join(ps[k]["lineas"])) or (general if estrofas == 0 else variedad[(estrofas - 1) % len(variedad)])
            estrofas += 1
        inicio = min(l["inicio"] for l in lineas if l["parte"] == k)
        n = 5 if estribillo else 3
        salida.append({"inicio": max(0, inicio - 1.2) if salida else 0, "fondo": fondo, "estribillo": estribillo,
                       "elenco": [elenco[(k * 2 + i) % len(elenco)] for i in range(n)]})
    return salida or [{"inicio": 0, "fondo": general, "estribillo": True, "elenco": elenco[:5]}]


class Pelicula:
    def __init__(self, titulo, texto, lineas, volumen, bpm, primero, duracion):
        self.titulo, self.lineas, self.volumen = titulo, lineas, volumen
        self.bpm, self.primero, self.duracion = bpm, primero, duracion
        self.escenas = escenas(texto, lineas, duracion, titulo)
        self.fijos = {}
        for l in lineas:
            l["iconos"] = iconos_de(l["texto"])

    def _fijo(self, tipo):
        if tipo not in self.fijos:
            s = skia.Surface(d.W, d.H)
            d.fondo_fijo(s.getCanvas(), tipo)
            self.fijos[tipo] = s.makeImageSnapshot()
        return self.fijos[tipo]

    def linea_en(self, t):
        """Línea que toca mostrar: entra 0,8 s antes de cantarse y sigue hasta la próxima."""
        actual = None
        for k, l in enumerate(self.lineas):
            if t >= l["inicio"] - .8 and (actual is None or t > self.lineas[actual]["fin"] or t >= l["inicio"] - .25):
                actual = k
        if actual is not None and t > self.lineas[actual]["fin"] + 1.5:
            return None
        return actual

    def _escena(self, c, e, t):
        pulso = (t - self.primero) * self.bpm / 60
        vol = float(self.volumen[min(len(self.volumen) - 1, int(t * FPS))])
        k = self.linea_en(t)
        l = self.lineas[k] if k is not None else None
        cantando = l is not None and any(i - .05 <= t <= f + .05 for _, i, f in l["palabras"])
        boca = (0.25 + 0.75 * vol) * (0.55 + 0.45 * abs(math.sin(t * 17))) if cantando else 0
        c.save()
        zoom = 1.02 + .012 * math.sin(t * .5)
        c.translate(d.W / 2, d.H / 2)
        c.scale(zoom, zoom)
        c.translate(-d.W / 2, -d.H / 2)
        c.drawImage(self._fijo(e["fondo"]), 0, 0)
        d.fondo_vivo(c, e["fondo"], t)
        n = len(e["elenco"])
        fin_titulo = self._fin_titulo()  # mientras se ve el título, los personajes esperan más abajo
        baja = 150 * min(1, max(0, (fin_titulo - t) / .5)) if fin_titulo > 1 else 0
        baile = 1.0 if e["estribillo"] else 0.35
        for i, quien in enumerate(e["elenco"]):
            x = d.W / 2 + (i - (n - 1) / 2) * (330 if n > 3 else 460)
            s = (1.0 if n > 3 else 1.2) * (1 if i % 2 == 0 else .93)
            d.personaje(c, quien, x, (815 if n > 3 else 845) + baja - (30 if i % 2 else 0), s, t + i * .37, pulso, boca, baile, i)
        c.restore()
        if e["estribillo"]:
            for j in range(46):
                x = (j * 419) % d.W + 40 * math.sin(t * 1.8 + j)
                y = (t * (110 + j % 5 * 26) + j * 173) % (d.H + 60) - 30
                c.save(); c.translate(x, y); c.rotate(t * 140 + j * 40)
                c.drawRoundRect(skia.Rect.MakeXYWH(-11, -6, 22, 12), 4, 4, d.tinta(d.ROPA[j % 6])); c.restore()
        if l:
            self._iconos(c, l, t, pulso)

    def _iconos(self, c, l, t, pulso):
        n = len(l["iconos"])
        for j, i in enumerate(l["iconos"]):
            edad = t - l["inicio"] + .5 - j * .18
            if edad <= 0:
                continue
            crece = 1 if edad > .45 else 1 + 1.3 * (edad / .45 - 1) ** 3 + .3 * math.sin(edad / .45 * math.pi)
            x = d.W / 2 + (j - (n - 1) / 2) * 420
            y = 175 + 14 * math.sin(t * 2.4 + j)
            tam = max(1, 215 * crece * (1 + .06 * math.cos(2 * math.pi * pulso)))
            d.ovalo(c, x, y, tam * .62, tam * .62, d.tinta("#ffffff", 215))
            d.icono(c, i, x, y, tam * .86, 7 * math.sin(t * 2 + j))

    def _karaoke(self, c, t):
        k = self.linea_en(t)
        if k is None:
            return
        l = self.lineas[k]
        entra = min(1, max(0, (t - l["inicio"] + .8) / .25))
        tam = 92
        filas = d.partir(l["texto"], tam, 1560)
        tam = min(d.ajustar(f, tam, 1660) for f in filas)
        alto = tam * 1.12
        arriba = 1040 - alto * len(filas) - 26
        ancho = max(d.ancho_texto(f, tam) for f in filas) + 110
        c.drawRoundRect(skia.Rect.MakeXYWH(d.W / 2 - ancho / 2, arriba, ancho, 1040 - arriba), 48, 48,
                        d.tinta("#ffffff", 238 * entra))
        ps, f = iter(l["palabras"]), d.fuente(tam)
        espacio = f.measureText(" ")
        for j, fila in enumerate(filas):
            x, y = d.W / 2 - f.measureText(fila) / 2, arriba + 13 + alto * (j + .8)
            usado = ""
            while len(usado) < len(fila):
                p = next(ps, None)
                if p is None:
                    break
                w, i, fin = p
                a = f.measureText(w)
                sube = 14 * math.sin(math.pi * min(1, max(0, (t - i) / .3)))
                c.drawString(w, x, y - sube, f, d.tinta("#4a3a78", 255 * entra))
                hecho = min(1, max(0, (t - i) / max(.05, fin - i)))
                if hecho:
                    c.save()
                    c.clipRect(skia.Rect.MakeXYWH(x - 4, 0, (a + 8) * hecho, d.H))
                    c.drawString(w, x, y - sube, f, d.tinta("#ff3d7f"))
                    c.restore()
                x += a + espacio
                usado = (usado + " " + w).strip()

    def _fin_titulo(self):
        return min(6, (self.lineas[0]["inicio"] if self.lineas else 5) - .9)

    def _titulo(self, c, t):
        fin = self._fin_titulo()
        if t >= fin or fin < 1:
            return
        s = min(1, t / .5)
        s = 1 + 1.7 * (s - 1) ** 3 + .7 * (s - 1) ** 2 if s < 1 else 1
        s *= min(1, (fin - t) / .3)
        c.save()
        c.translate(d.W / 2, 185)
        c.scale(max(.001, s), max(.001, s))
        c.rotate(1.5 * math.sin(t * 3))
        self.rotulo_titulo(c, self.titulo, 0, 0, 145, 1700)
        c.restore()

    @staticmethod
    def rotulo_titulo(c, titulo, x, y, tam, maximo):
        filas = d.partir(titulo, tam, maximo * .8)
        tam = min(d.ajustar(f, tam, maximo) for f in filas)
        for j, f in enumerate(filas):
            d.rotulo(c, f, x, y + (j - (len(filas) - 1) / 2) * tam * 1.05 + tam * .32, tam,
                     ["#ffd43b", "#ffffff"][j % 2])

    def dibujar(self, c, t):
        n = max(k for k, e in enumerate(self.escenas) if e["inicio"] <= t)
        e = self.escenas[n]
        paso = (t - e["inicio"]) / CAMBIO
        if n and paso < 1:
            self._escena(c, self.escenas[n - 1], t)
            c.save()
            p = skia.Path()
            p.addCircle(d.W / 2, d.H / 2, 1120 * paso ** 1.6)
            c.clipPath(p, doAntiAlias=True)
            self._escena(c, e, t)
            c.restore()
            c.drawPath(p, d.tinta("#ffffff", 255, 26))
        else:
            self._escena(c, e, t)
        self._titulo(c, t)
        self._karaoke(c, t)
        ultima = self.lineas[-1]["fin"] + 1.6 if self.lineas else self.duracion
        if t > ultima and self.duracion - ultima > 1.2:
            d.rotulo(c, "¡Hasta pronto!", d.W / 2, 190, int(130 * min(1, .3 + (t - ultima) * 2)), "#ffd43b")
        negro = max(1 - t / .4, 1 - (self.duracion - t) / .6)
        if negro > 0:
            c.drawPaint(d.tinta("#000000", 255 * min(1, negro)))


def miniatura(pelicula, ruta):
    """1280 x 720: dos personajes grandes, dibujos del tema y el título."""
    s = skia.Surface(1280, 720)
    c = s.getCanvas()
    c.scale(1280 / d.W, 720 / d.H)
    e = next((x for x in pelicula.escenas if x["estribillo"]), pelicula.escenas[0])
    c.drawImage(pelicula._fijo(e["fondo"]), 0, 0)
    d.fondo_vivo(c, e["fondo"], 1.0)
    for i, x in enumerate((300, 1620)):
        d.personaje(c, e["elenco"][i], x, 1050, 1.3, 1.0, .4, .9, 1.0, i)
    vistos = list(dict.fromkeys(i for l in pelicula.lineas for i in l["iconos"]))[:3]
    for j, i in enumerate(vistos):
        x = d.W / 2 + (j - (len(vistos) - 1) / 2) * 290
        d.ovalo(c, x, 830, 148, 148, d.tinta("#ffffff", 235))
        d.icono(c, i, x, 830, 215, (j - 1) * 8)
    Pelicula.rotulo_titulo(c, pelicula.titulo, d.W / 2, 255, 225, 1780)
    s.makeImageSnapshot().save(str(ruta), skia.kJPEG)


def miniatura_clips(titulo, archivo, ruta):
    """1280 x 720: un fotograma de los personajes con el título abajo."""
    from .clips import fotograma
    s = skia.Surface(1280, 720)
    c = s.getCanvas()
    datos = fotograma(archivo)  # se guarda en una variable: skia no copia los bytes
    im = skia.Image.MakeFromEncoded(datos)
    c.drawImageRect(im, skia.Rect.MakeWH(1280, 720), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
    c.scale(1280 / d.W, 720 / d.H)
    # Pegado abajo para no tapar las caras: en una línea si cabe grande y, si no, en dos más pequeñas
    filas = [titulo] if d.ajustar(titulo, 235, 1760) >= 165 else d.partir(titulo, 185, 1700)
    tam = min(d.ajustar(f, 235 if len(filas) == 1 else 185, 1760) for f in filas)
    for j, f in enumerate(filas):
        d.rotulo(c, f, d.W / 2, 1000 - (len(filas) - 1 - j) * tam * 1.05, tam, ["#ffd43b", "#ffffff"][j % 2])
    s.makeImageSnapshot().save(str(ruta), skia.kJPEG)


def montar(pelicula, audio, salida, avisar=lambda p: None):
    import imageio_ffmpeg
    total = int(pelicula.duracion * FPS)
    lienzo = np.zeros((d.H, d.W, 4), np.uint8)
    superficie = skia.Surface(lienzo, colorType=skia.kRGBA_8888_ColorType)
    c = superficie.getCanvas()
    parcial = Path(salida).with_suffix(".parcial.mp4")
    registro = open(Path(salida).with_suffix(".log"), "w+", encoding="utf-8", errors="replace")
    ff = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
         "-s", f"{d.W}x{d.H}", "-r", str(FPS), "-i", "-", "-i", str(audio),
         "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "256k",
         "-t", f"{total / FPS:.3f}", "-movflags", "+faststart", str(parcial)],
        stdin=subprocess.PIPE, stderr=registro)
    try:
        for n in range(total):
            pelicula.dibujar(c, n / FPS)
            ff.stdin.write(lienzo.data)
            if n % 60 == 0:
                avisar(100 * n // total)
        ff.stdin.close()
    except (BrokenPipeError, OSError):
        pass
    codigo = ff.wait()
    registro.seek(0)
    error = registro.read()
    registro.close()
    Path(registro.name).unlink(missing_ok=True)
    if codigo:
        parcial.unlink(missing_ok=True)
        raise RuntimeError("No se pudo guardar el vídeo: " + error[-500:])
    parcial.replace(salida)


def crear(proyecto, audio, lineas, carpeta, avisar=lambda p: None):
    """video.mp4 y miniatura.jpg: con los clips de tus personajes si los hay; si no, con los animales dibujados."""
    from . import clips
    from .musica import ESTILOS
    carpeta = Path(carpeta)
    volumen, bpm, primero, duracion = analizar(audio, ESTILOS[proyecto["estilo"]][1])
    if b := clips.biblioteca():
        elegidos = clips.montar(proyecto, audio, lineas, bpm, primero, duracion, carpeta, avisar)
        usados = [n for n, _ in elegidos]
        miniatura_clips(proyecto["titulo"], clips.portada(proyecto, lineas, b["clips"], usados), carpeta / "miniatura.jpg")
        return
    p = Pelicula(proyecto["titulo"], proyecto["letra"], lineas, volumen, bpm, primero, duracion)
    miniatura(p, carpeta / "miniatura.jpg")
    montar(p, audio, carpeta / "video.mp4", avisar)


if __name__ == "__main__":
    proyecto, sincronia = (json.loads(Path(p).read_text("utf-8")) for p in (sys.argv[1], sys.argv[3]))
    crear(proyecto, sys.argv[2], sincronia["lineas"], sys.argv[4], lambda x: print(f"PROGRESO {x}", flush=True))
