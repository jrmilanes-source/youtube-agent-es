"""Escucha la canción, comprueba cuánta letra se entiende y a qué hora se canta cada palabra."""
from difflib import SequenceMatcher

from . import letra as letras
from .iconos import palabras, plana

PARECIDO = 0.6
MINIMO_LINEA = 0.8  # segundos: si queda menos hueco, esa línea no se ha cantado


def transcribir(ruta):
    """[(palabra, inicio, fin)]"""
    import numpy as np
    import soundfile as sf
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly

    from . import rutas
    audio, hz = sf.read(ruta, dtype="float32", always_2d=True)
    mono = resample_poly(audio.mean(1), 16000, hz).astype(np.float32)
    modelo = WhisperModel(str(rutas.MODELOS / "whisper-small"), device="cpu", compute_type="int8")
    trozos, _ = modelo.transcribe(mono, language="es", word_timestamps=True, condition_on_previous_text=False)
    return [(w.word.strip(), w.start, w.end) for s in trozos for w in s.words]


def _emparejar(a, b):
    """Alineamiento global: índice en b de cada elemento de a (o None) y su parecido."""
    n, m = len(a), len(b)
    memo = {}

    def sim(x, y):
        if (x, y) not in memo:
            memo[x, y] = 1.0 if x == y else SequenceMatcher(None, x, y).ratio()
        return memo[x, y]

    mejor = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = sim(a[i - 1], b[j - 1])
            mejor[i][j] = max(mejor[i - 1][j], mejor[i][j - 1],
                              mejor[i - 1][j - 1] + s if s >= PARECIDO else 0)
    pares, i, j = [(None, 0.0)] * n, n, m
    while i and j:
        s = sim(a[i - 1], b[j - 1])
        if s >= PARECIDO and mejor[i][j] == mejor[i - 1][j - 1] + s:
            pares[i - 1] = (j - 1, s)
            i, j = i - 1, j - 1
        elif mejor[i][j] == mejor[i - 1][j]:
            i -= 1
        else:
            j -= 1
    return pares


def texto_visible(fichas):
    return " ".join(f[0] for f in fichas)


def sincronizar(texto, oidas, duracion):
    """{puntuacion 0-100, lineas: [{texto, parte, inicio, fin, palabras: [[texto, inicio, fin]]}]}

    Las palabras que el transcriptor no reconoce se reparten entre sus vecinas.
    """
    lineas, fichas = [], []  # ficha: palabra visible y su línea
    for np_, p in enumerate(letras.partes(texto)):
        for l in p["lineas"]:
            for visible in l.split():
                if palabras(visible):
                    fichas.append([visible, len(lineas)])
                elif fichas and fichas[-1][1] == len(lineas):
                    fichas[-1][0] += " " + visible
            lineas.append({"texto": l, "parte": np_})
    oidas = [(plana(w).strip(".,;:!¡?¿\"'… "), i, f) for w, i, f in oidas]
    oidas = [o for o in oidas if o[0]]
    pares = _emparejar(["".join(palabras(f[0])) for f in fichas], [o[0] for o in oidas])
    # Por letras además de por palabras: "chiqui chiqui cha" se oye a menudo como una sola palabra.
    pedida, oida = "".join(palabras(texto_visible(fichas))), "".join(o[0] for o in oidas)
    iguales = sum(b.size for b in SequenceMatcher(None, pedida, oida, False).get_matching_blocks() if b.size > 2)
    puntuacion = round(100 * max(sum(s for _, s in pares) / max(1, len(pares)), iguales / max(1, len(pedida))))

    tiempos = [None if k is None else [oidas[k][1], max(oidas[k][2], oidas[k][1] + 0.08)] for k, _ in pares]
    conocidos = [i for i, x in enumerate(tiempos) if x]
    if not conocidos:  # no se entiende nada: reparto uniforme
        a, b = min(letras.ENTRADA, duracion * .15), duracion - 2
        paso = (b - a) / max(1, len(fichas))
        tiempos = [[a + k * paso, a + (k + 1) * paso] for k in range(len(fichas))]
    else:
        ritmo = 0.45
        i = 0
        while i < len(tiempos):
            if tiempos[i]:
                i += 1
                continue
            j = i
            while j < len(tiempos) and not tiempos[j]:
                j += 1
            n = j - i
            a = tiempos[i - 1][1] if i else max(0, tiempos[j][0] - n * ritmo)
            b = tiempos[j][0] if j < len(tiempos) else min(duracion, a + n * ritmo)
            b = max(a, b)
            for k in range(n):
                tiempos[i + k] = [a + (b - a) * k / n, a + (b - a) * (k + 1) / n]
            i = j
    salida = []
    for n, l in enumerate(lineas):
        ks = [k for k, f in enumerate(fichas) if f[1] == n]
        if not ks:
            continue
        ini, fin = tiempos[ks[0]][0], tiempos[ks[-1]][1]
        if fin - ini < MINIMO_LINEA and not any(pares[k][0] is not None for k in ks):
            continue
        salida.append({**l, "inicio": round(ini, 2), "fin": round(fin, 2),
                       "palabras": [[fichas[k][0], round(tiempos[k][0], 2), round(tiempos[k][1], 2)] for k in ks]})
    return {"puntuacion": puntuacion, "lineas": salida}


if __name__ == "__main__":  # python -m estudio.sincronia peticion.json cancion.wav salida.json
    import json
    import sys

    import soundfile as sf
    with open(sys.argv[1], encoding="utf-8") as f:
        texto = json.load(f)["letra"]
    r = sincronizar(texto, transcribir(sys.argv[2]), sf.info(sys.argv[2]).duration)
    with open(sys.argv[3], "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
