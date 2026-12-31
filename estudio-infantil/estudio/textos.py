"""Título, descripción y etiquetas para YouTube."""
import re

from .iconos import iconos_de
from .letra import ESPANOL, partes

VACIAS = set("a al ante con de del el en es la las lo los mi mis para por que se su sus tu tus un una y yo".split())


def _recortar(texto, maximo):
    return texto if len(texto) <= maximo else texto[:maximo - 1].rsplit(" ", 1)[0] + "…"


def para_youtube(titulo, letra):
    ps = partes(letra)
    # YouTube rechaza los signos < y > en título y descripción
    limpio = " ".join(titulo.replace("<", "").replace(">", "").split())
    largo = f"{limpio} | Canción infantil con letra"
    completo = "\n\n".join(f"{ESPANOL[p['tipo']]}:\n" + "\n".join(p["lineas"]) for p in ps)
    descripcion = (
        f"¡Canta y baila con «{limpio}»! Una canción infantil en español, con la letra en pantalla "
        "para cantarla en casa o en clase.\n\n"
        f"🎵 LETRA\n\n{completo}\n\n"
        "Música y voces creadas con inteligencia artificial.\n\n"
        "#cancionesinfantiles #musicainfantil #niños")
    # Con sus acentos: «día», no «dia»
    sueltas = re.findall(r"\w+", limpio.lower())
    claves = [p for p in dict.fromkeys(sueltas) if p not in VACIAS and len(p) > 2 and iconos_de(p)]
    etiquetas = ["canciones infantiles", "canción infantil", "música para niños", "canciones con letra",
                 "karaoke infantil", "canciones para niños en español", " ".join(sueltas),
                 *[f"canción infantil {c}" for c in claves]]
    while len(",".join(etiquetas)) > 480:
        etiquetas.pop()
    return {"titulo": largo if len(largo) <= 100 else _recortar(limpio, 100),
            "descripcion": descripcion if len(descripcion) <= 5000 else _recortar(descripcion, 5000),
            "etiquetas": ", ".join(etiquetas)}
