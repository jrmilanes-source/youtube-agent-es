"""Fondos, personajes y letras. Todo se dibuja en un lienzo de 1920 x 1080."""
import math
import random
from functools import lru_cache

import skia

from . import rutas

W, H = 1920, 1080
SUELO = 790


def color(h, a=255):
    h = h.lstrip("#")
    return skia.Color(int(h[:2], 16), int(h[2:4], 16), int(h[4:], 16), int(a))


def tinta(c, a=255, trazo=0):
    p = skia.Paint(AntiAlias=True, Color=color(c, a))
    if trazo:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(trazo)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def ovalo(c, x, y, rx, ry, p):
    c.drawOval(skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry), p)


@lru_cache(None)
def fuente(tam):
    return skia.Font(_tipo(), tam)


@lru_cache(None)
def _tipo():
    return skia.Typeface.MakeFromFile(str(rutas.FUENTE))


@lru_cache(None)
def _icono(nombre):
    return skia.Image.open(str(rutas.APP / "recursos" / "iconos" / f"{nombre}.png"))


def icono(c, nombre, x, y, tam, giro=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(giro)
    r = skia.Rect.MakeLTRB(-tam / 2, -tam / 2, tam / 2, tam / 2)
    c.drawImageRect(_icono(nombre), r, skia.SamplingOptions(skia.CubicResampler.Mitchell()))
    c.restore()


# ---------- fondos ----------
FONDOS = {
    "prado": ("#5cc8f5", "#d8f5ff"), "playa": ("#3db8f0", "#fff0c2"), "noche": ("#1b1f5e", "#6a4fb0"),
    "espacio": ("#120c3a", "#4b2a86"), "mar": ("#1c9ad6", "#0b4f94"), "bano": ("#a8e6e0", "#e4fbf7"),
}


def _cielo(c, arriba, abajo):
    sombra = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, SUELO + 60)], [color(arriba), color(abajo)])
    c.drawPaint(skia.Paint(Shader=sombra))


def _colina(c, base, alto, largo, fase, tono):
    p = skia.Path()
    p.moveTo(-20, H + 20)
    for x in range(-20, W + 41, 20):
        p.lineTo(x, base - alto * math.sin(x / largo + fase))
    p.lineTo(W + 20, H + 20)
    c.drawPath(p, tinta(tono))


def _arbol(c, x, y, s, tono):
    c.drawRoundRect(skia.Rect.MakeXYWH(x - 16 * s, y - 120 * s, 32 * s, 130 * s), 12 * s, 12 * s, tinta("#9a6237"))
    for dx, dy, r in ((-55, -150, 62), (55, -150, 62), (0, -205, 78), (0, -140, 66)):
        ovalo(c, x + dx * s, y + dy * s, r * s, r * s, tinta(tono))
    for dx, dy in ((-35, -190), (28, -225), (45, -150), (-60, -140)):
        ovalo(c, x + dx * s, y + dy * s, 11 * s, 11 * s, tinta("#ffffff", 60))


def _nube(c, x, y, s, a=235):
    p = tinta("#ffffff", a)
    camino = skia.Path()
    for dx, dy, r in ((-80, 12, 48), (-25, -18, 66), (45, -8, 56), (95, 18, 40)):
        camino.addCircle(x + dx * s, y + dy * s, r * s)
    camino.addRoundRect(skia.Rect.MakeLTRB(x - 128 * s, y + 8 * s, x + 135 * s, y + 60 * s), 26 * s, 26 * s)
    camino.setFillType(skia.PathFillType.kWinding)
    c.drawPath(camino, p)


def fondo_fijo(c, tipo):
    """Lo que no se mueve; se dibuja una vez por escena."""
    az = random.Random(tipo)
    _cielo(c, *FONDOS[tipo])
    if tipo == "prado":
        _colina(c, 640, 70, 330, .6, "#a6e07a")
        for x, s in ((180, .8), (420, .55), (1540, .6), (1780, .9)):
            _arbol(c, x, 690, s, "#4fb35a")
        _colina(c, 735, 40, 420, 2.4, "#7fd05f")
        _colina(c, SUELO + 20, 16, 260, 0, "#62bf4d")
        for _ in range(46):
            x, y = az.randrange(W), az.randrange(SUELO + 40, H)
            t = az.choice(["#ffffff", "#ffd84d", "#ff8fb8"])
            for k in range(5):
                ovalo(c, x + 9 * math.cos(k * 1.257), y + 9 * math.sin(k * 1.257), 6, 6, tinta(t))
            ovalo(c, x, y, 5, 5, tinta("#ffb02e"))
    elif tipo == "playa":
        c.drawRect(skia.Rect.MakeLTRB(0, 560, W, H), tinta("#23a6d5"))
        for k in range(5):
            _colina(c, 590 + k * 34, 7, 60, k * 2, ["#35b4de", "#4cc1e4", "#66cfe9", "#86dcef", "#c9f3f7"][k])
        _colina(c, SUELO - 20, 14, 330, 1, "#ffe19a")
        for _ in range(90):
            ovalo(c, az.randrange(W), az.randrange(SUELO + 20, H), 4, 3, tinta("#e8bf6a"))
    elif tipo in ("noche", "espacio"):
        for _ in range(130):
            r = az.choice([2, 2, 3, 4])
            ovalo(c, az.randrange(W), az.randrange(620), r, r, tinta("#ffffff", az.randrange(90, 230)))
        if tipo == "noche":
            ovalo(c, 1580, 210, 150, 150, tinta("#fff6cf", 40))
            ovalo(c, 1580, 210, 110, 110, tinta("#fff3c4"))
            for dx, dy, r in ((-35, -30, 20), (30, 25, 28), (35, -45, 12)):
                ovalo(c, 1580 + dx, 210 + dy, r, r, tinta("#f3dd98"))
            _colina(c, 660, 70, 330, .6, "#3c4a9a")
            for x, s in ((200, .9), (470, .6), (1760, .8)):
                _arbol(c, x, 700, s, "#2f5f86")
            _colina(c, SUELO, 24, 420, 2.4, "#4a5fb0")
        else:
            for x, y, r, t, o in ((300, 230, 95, "#ff9f6b", "#f07f48"), (1600, 300, 130, "#63d3c6", "#3fb3a8")):
                ovalo(c, x, y, r, r, tinta(t))
                ovalo(c, x - r * .3, y + r * .2, r * .22, r * .18, tinta(o))
                ovalo(c, x + r * .35, y - r * .3, r * .15, r * .12, tinta(o))
                c.save()
                c.translate(x, y)
                c.rotate(-18)
                c.drawArc(skia.Rect.MakeLTRB(-r * 1.6, -r * .35, r * 1.6, r * .35), -20, 220, False, tinta("#ffe08a", 230, 14))
                c.restore()
            _colina(c, SUELO, 22, 300, 1, "#b9a7e8")
            for _ in range(14):
                x, y = az.randrange(W), az.randrange(SUELO + 50, H)
                ovalo(c, x, y, 50, 16, tinta("#9d88d6"))
    elif tipo == "mar":
        for k in range(5):
            p = skia.Path()
            x = 150 + k * 400
            p.moveTo(x, -10); p.lineTo(x + 130, -10); p.lineTo(x - 120, H); p.lineTo(x - 420, H); p.close()
            c.drawPath(p, tinta("#ffffff", 22))
        _colina(c, SUELO, 22, 260, 1, "#f3d48f")
        for x, t in ((120, "#ff7d8f"), (330, "#ffa94d"), (1620, "#c77dff"), (1810, "#ff7d8f")):
            for g in (-32, -12, 10, 30):
                c.save(); c.translate(x, SUELO + 40); c.rotate(g)
                c.drawLine(0, 0, 0, -170 + abs(g) * 2, tinta(t, 255, 34)); c.restore()
    else:  # bano
        for y in range(0, SUELO, 120):
            for x in range(-60 * (y // 120 % 2), W, 120):
                c.drawRoundRect(skia.Rect.MakeXYWH(x + 4, y + 4, 112, 112), 14, 14, tinta("#ffffff", 85))
        ovalo(c, 960, 330, 290, 235, tinta("#ffffff"))
        ovalo(c, 960, 330, 260, 205, tinta("#bfeaf5"))
        c.drawLine(840, 390, 960, 230, tinta("#ffffff", 150, 26))
        c.drawLine(920, 420, 1020, 290, tinta("#ffffff", 150, 14))
        c.drawRect(skia.Rect.MakeLTRB(0, SUELO - 40, W, H), tinta("#ffd9a8"))
        c.drawRect(skia.Rect.MakeLTRB(0, SUELO - 40, W, SUELO - 14), tinta("#f5b878"))


def fondo_vivo(c, tipo, t):
    """Lo que se mueve detrás de los personajes."""
    if tipo in ("prado", "playa"):
        c.save()
        c.translate(1640, 190)
        c.rotate(t * 8)
        for k in range(12):
            c.rotate(30)
            c.drawLine(0, 125, 0, 160 + 10 * math.sin(t * 3), tinta("#ffd43b", 255, 18))
        c.restore()
        ovalo(c, 1640, 190, 100, 100, tinta("#ffd43b"))
        for k, (y, s) in enumerate(((150, 1.0), (260, .7), (110, .8))):
            _nube(c, (k * 760 + t * (14 + 5 * k)) % (W + 400) - 200, y, s)
    elif tipo in ("noche", "espacio"):
        for k in range(16):
            a = 0.5 + 0.5 * math.sin(t * 2 + k * 1.7)
            icono(c, "2b50", (k * 397 + 90) % W, 60 + (k * 173) % 430, 26 + 22 * a, 12 * math.sin(t + k))
        if tipo == "espacio":
            x = (t * 150) % (W + 500) - 250
            icono(c, "1f680", x, 420 - x * .12, 170, 38)
    else:
        n = 26 if tipo == "mar" else 18
        for k in range(n):
            r = 10 + (k * 37) % 26
            y = SUELO - ((t * (45 + k % 5 * 14) + k * 211) % (SUELO + 80))
            x = (k * 283) % W + 26 * math.sin(t * 1.4 + k)
            ovalo(c, x, y, r, r, tinta("#ffffff", 70))
            ovalo(c, x, y, r, r, tinta("#ffffff", 190, 3))
            ovalo(c, x - r * .35, y - r * .35, r * .22, r * .22, tinta("#ffffff", 230))
        if tipo == "mar":
            for k, i in enumerate(("1f41f", "1f41f", "1f422")):
                x = W + 150 - (t * (70 + 25 * k) + k * 700) % (W + 300)
                icono(c, i, x, 170 + 130 * k + 18 * math.sin(t * 2 + k), 120)


# ---------- personajes ----------
ELENCO = {  # cuerpo, barriga, oscuro
    "oso": ("#c98550", "#f3d3ac", "#9c5f33"), "gato": ("#ffab4a", "#ffe6c2", "#e0832a"),
    "conejo": ("#f4f0fa", "#ffffff", "#d3c8e6"), "rana": ("#74cf5c", "#dcf7c6", "#4ea63a"),
    "pollito": ("#ffdc4a", "#fff3b5", "#f0b429"), "cerdito": ("#ffa9c0", "#ffd3de", "#ee7f9d"),
}
ROPA = ["#ff6b8b", "#4dabf7", "#9775fa", "#ff922b", "#20c997", "#f783ac"]


def personaje(c, quien, x, y, s, t, pulso, boca, baile, n=0):
    """pulso: tiempo musical en negras; boca: 0-1; baile: 0-1 (cuánto mueve los brazos)."""
    piel, claro, oscuro = ELENCO[quien]
    salto = abs(math.sin(math.pi * pulso)) * (16 + 34 * baile)
    aplaste = 1 - 0.06 * math.cos(2 * math.pi * pulso)
    vaiven = math.sin(math.pi * pulso + n) * (3 + 4 * baile)
    ovalo(c, x, y + 6 * s, (120 - salto * .5) * s, 20 * s, tinta("#000000", 45))
    c.save()
    c.translate(x, y - salto * s)
    c.scale(s * (2 - aplaste), s * aplaste)
    c.rotate(vaiven)
    # piernas
    for d in (-1, 1):
        c.drawLine(d * 42, -60, d * 46, -16, tinta(oscuro, 255, 44))
        ovalo(c, d * 54, -10, 36, 20, tinta("#ffb02e" if quien == "pollito" else oscuro))
    # brazos
    for d in (-1, 1):
        sube = 20 + 120 * baile * (0.5 + 0.5 * math.sin(math.pi * pulso + (d > 0) * math.pi * .5))
        a = math.radians(70 - sube)
        bx, by = d * (78 + 92 * math.cos(a)), -165 + 92 * math.sin(a)
        c.drawLine(d * 72, -165, bx, by, tinta(oscuro, 255, 38))
        ovalo(c, bx, by, 24, 24, tinta(piel))
    # cuerpo con camiseta
    cuerpo = skia.Rect.MakeLTRB(-95, -225, 95, -40)
    c.drawRoundRect(cuerpo, 88, 88, tinta(piel))
    c.save()
    recorte = skia.Path()
    recorte.addRoundRect(cuerpo, 88, 88)
    c.clipPath(recorte, doAntiAlias=True)
    c.drawRect(skia.Rect.MakeLTRB(-100, -230, 100, -95), tinta(ROPA[n % len(ROPA)]))
    for k in (0, 1):
        c.drawRect(skia.Rect.MakeLTRB(-100, -160 + k * 36, 100, -146 + k * 36), tinta("#ffffff", 150))
    c.restore()
    _cabeza(c, quien, piel, claro, oscuro, t, boca, n)
    c.restore()


def _cabeza(c, quien, piel, claro, oscuro, t, boca, n):
    c.save()
    c.translate(0, -315)
    c.rotate(4 * math.sin(t * 2.1 + n))
    if quien == "oso":
        for d in (-1, 1):
            ovalo(c, d * 92, -88, 42, 42, tinta(oscuro)); ovalo(c, d * 92, -86, 23, 23, tinta(claro))
    elif quien == "gato":
        for d in (-1, 1):
            for k, tono in ((1, piel), (.55, "#ff9db0")):
                p = skia.Path(); p.moveTo(d * (78 - 48 * k), -72 - 24 * k); p.lineTo(d * 98, -100 - 68 * k); p.lineTo(d * (78 + 48 * k), -60 + 18 * (1 - k)); p.close()
                c.drawPath(p, tinta(tono)); c.drawPath(p, tinta(tono, 255, 14))
    elif quien == "conejo":
        for d in (-1, 1):
            c.save(); c.translate(d * 48, -95); c.rotate(d * (9 + 6 * math.sin(t * 3 + n)))
            ovalo(c, 0, -78, 33, 100, tinta(oscuro)); ovalo(c, 0, -78, 29, 96, tinta(piel)); ovalo(c, 0, -72, 15, 72, tinta("#ffb3c7"))
            c.restore()
    elif quien == "cerdito":
        for x in (-1, 1):
            p = skia.Path(); p.moveTo(x * 40, -100); p.lineTo(x * 122, -140); p.lineTo(x * 112, -52); p.close()
            c.drawPath(p, tinta(oscuro)); c.drawPath(p, tinta(oscuro, 255, 18))
    elif quien == "pollito":
        for g in (-24, 0, 24):
            c.save(); c.rotate(g); c.drawLine(0, -105, 0, -150, tinta(oscuro, 255, 16)); c.restore()
    ancho = 134
    ovalo(c, 0, 0, ancho, 122, tinta(piel))
    ojo_y = -18
    if quien == "rana":
        ojo_y = -88
        for d in (-1, 1):
            ovalo(c, d * 62, ojo_y, 47, 47, tinta(piel))
    if quien in ("oso", "gato", "conejo"):
        ovalo(c, 0, 44, 66, 50, tinta(claro))
    for d in (-1, 1):
        ovalo(c, d * 90, 34, 25, 18, tinta("#ff7f9d", 130))
    # ojos: parpadean cada pocos segundos
    abierto = 0 if (t + n * .9) % 3.7 < .13 else 1
    for d in (-1, 1):
        ex = d * (62 if quien == "rana" else 52)
        if abierto < 1:
            c.drawArc(skia.Rect.MakeLTRB(ex - 24, ojo_y - 14, ex + 24, ojo_y + 14), 0, 180, False, tinta("#2b2140", 255, 8))
            continue
        ovalo(c, ex, ojo_y, 33, 38, tinta("#ffffff"))
        ovalo(c, ex + 4 * math.sin(t * .9), ojo_y + 3, 22, 27, tinta("#2b2140"))
        ovalo(c, ex - 7, ojo_y - 9, 9, 10, tinta("#ffffff"))
        ovalo(c, ex + 9, ojo_y + 11, 4, 4, tinta("#ffffff"))
    by = 58 if quien != "rana" else 30
    if quien == "pollito":
        ab = 6 + 22 * boca
        p = skia.Path(); p.moveTo(-34, 32); p.quadTo(0, 8, 34, 32); p.quadTo(0, 40, -34, 32)
        q = skia.Path(); q.moveTo(-28, 34); q.quadTo(0, 40 + ab * 1.7, 28, 34); q.close()
        c.drawPath(q, tinta("#e8590c")); c.drawPath(p, tinta("#ff922b"))
    else:
        if quien == "cerdito":
            by = 76
        if boca > .08:
            ry = 7 + 27 * boca
            caja = skia.Path(); caja.addOval(skia.Rect.MakeLTRB(-30, by - 8, 30, by - 8 + ry * 1.7))
            c.drawPath(caja, tinta("#7d1f35"))
            c.save(); c.clipPath(caja, doAntiAlias=True)
            ovalo(c, 0, by - 8 + ry * 1.7, 22, ry * .75, tinta("#ff7f8f")); c.restore()
        else:
            p = skia.Path(); p.moveTo(-28, by - 4); p.quadTo(0, by + 24, 28, by - 4)
            c.drawPath(p, tinta("#5a2a3a", 255, 7))
        if quien in ("oso", "gato", "conejo"):
            ovalo(c, 0, 22, 18 if quien == "oso" else 13, 12, tinta("#4a2c2a" if quien == "oso" else "#ff7d9c"))
        if quien == "cerdito":
            ovalo(c, 0, 30, 44, 31, tinta(oscuro)); ovalo(c, 0, 28, 40, 28, tinta("#ffc4d3"))
            for x in (-1, 1):
                ovalo(c, x * 14, 28, 7, 11, tinta("#d9587c"))
    c.restore()


# ---------- letras ----------
def ancho_texto(texto, tam):
    return fuente(tam).measureText(texto)


def ajustar(texto, tam, maximo):
    a = ancho_texto(texto, tam)
    return tam if a <= maximo else max(20, int(tam * maximo / a))


def rotulo(c, texto, x, y, tam, relleno="#ffffff", borde="#3b1f6b", grosor=0.2, a=255):
    """Texto centrado en x con contorno grueso; y es la línea base."""
    f = fuente(tam)
    x -= f.measureText(texto) / 2
    if grosor:
        c.drawString(texto, x, y + tam * .05, f, tinta(borde, a, tam * grosor))
        c.drawString(texto, x, y, f, tinta(borde, a, tam * grosor))
    c.drawString(texto, x, y, f, tinta(relleno, a))


def partir(texto, tam, maximo):
    """Reparte el texto en dos líneas equilibradas si no cabe en una."""
    ps = texto.split()
    if ancho_texto(texto, tam) <= maximo or len(ps) < 2:
        return [texto]
    corte = min(range(1, len(ps)), key=lambda k: max(ancho_texto(" ".join(ps[:k]), tam), ancho_texto(" ".join(ps[k:]), tam)))
    return [" ".join(ps[:corte]), " ".join(ps[corte:])]
