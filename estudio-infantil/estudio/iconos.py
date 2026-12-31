"""Qué dibujo acompaña a cada palabra de la letra."""
import re
import unicodedata

# icono (código Noto Emoji): comienzos de palabra que lo hacen aparecer, sin acentos
ICONOS = {
    "1f9b7": "diente muela boca", "1faa5": "cepill", "1fae7": "burbuj espuma", "1f9fc": "jabon lava limpi",
    "1f4a7": "agua grifo gota aclar", "1f604": "sonrisa reir risa feliz content", "1f590": "mano dedo palma uña saludar",
    "2600": "sol mañana dia", "1f319": "luna noche dormir duerm", "2b50": "estrella brill", "1f308": "arcoiris color",
    "1f34e": "manzana roj", "1f34a": "naranja", "1f347": "uva morad", "1f34c": "platano banana", "1f353": "fresa",
    "1f955": "zanahoria", "1f370": "tarta pastel cumple", "1f36a": "galleta", "1f95b": "leche",
    "1f424": "pollo pollit pio", "1f438": "rana", "1f42e": "vaca muu", "1f436": "perr guau", "1f431": "gat miau",
    "1f986": "pato", "1f411": "oveja bee", "1f437": "cerd", "1f434": "caballo", "1f414": "gallina", "1f430": "conej",
    "1f43b": "oso osit", "1f981": "leon", "1f418": "elefante", "1f435": "mono", "1f992": "jirafa", "1f98b": "maripos",
    "1f41d": "abeja", "1f41e": "bichit mariquit", "1f422": "tortuga", "1f41f": "pez peces", "1f419": "pulpo",
    "1f433": "ballena mar oceano", "1f995": "dinosaur", "1f426": "pajar pajarit", "1f33a": "flor", "1f333": "arbol bosque monte",
    "2601": "nube cielo", "2744": "nieve frio invierno", "1f388": "globo fiesta", "1f389": "cumpleaños",
    "2764": "corazon amor quier abraz", "1f697": "coche", "1f68c": "autobus bus", "1f682": "tren", "2708": "avion",
    "1f680": "cohete espacio", "1f6b2": "bici", "26bd": "pelota balon jug", "1f3b5": "cant cancion musica",
    "1f941": "tambor", "1f483": "bail danza", "1f3e0": "casa hogar", "1f392": "escuela cole", "1f4da": "libro cuento leer",
    "1f58d": "dibuj pint", "1f451": "rey reina princes", "1f45f": "zapat pies pie", "1f440": "ojo ojit mir",
    "1f442": "orej", "1f468-200d-1f469-200d-1f467": "familia papa mama", "31-20e3": "uno", "32-20e3": "dos",
    "33-20e3": "tres", "34-20e3": "cuatro", "35-20e3": "cinco", "36-20e3": "seis", "37-20e3": "siete",
    "38-20e3": "ocho", "39-20e3": "nueve", "1f51f": "diez",
}
FONDOS = {
    "bano": "diente cepill muela jabon espuma grifo lava burbuj",
    "noche": "dorm duerm noche luna sueñ estrella",
    "mar": "pez peces pulpo ballena oceano submarin tiburon",
    "playa": "playa arena verano ola",
    "espacio": "cohete espacio planeta astronaut marcian",
    "prado": "vaca oveja granja perro flor arbol monte rana pollit",
}
EXACTAS = {"uno", "una", "dos", "tres", "seis", "dia", "sol", "mar", "pez", "rey", "ola", "pie", "pies", "bus",
           "gota", "mono", "pato", "ojo", "mama", "papa", "casa", "pio", "uva", "cole", "reir", "tren"}


def plana(palabra):
    p = palabra.lower().replace("ñ", "\0")
    p = "".join(c for c in unicodedata.normalize("NFD", p) if unicodedata.category(c) != "Mn")
    return p.replace("\0", "ñ")


def palabras(texto):
    return re.findall(r"[^\W_]+", plana(texto))


def _coincide(palabra, clave):
    if clave in EXACTAS:
        return palabra in (clave, clave + "s", clave + "es")
    return palabra.startswith(clave)


def iconos_de(linea, maximo=3):
    salida = []
    for p in palabras(linea):
        for icono, claves in ICONOS.items():
            if icono not in salida and any(_coincide(p, c) for c in claves.split()):
                salida.append(icono)
                break
    return salida[:maximo]


def fondo_de(texto):
    ps = palabras(texto)
    puntos = {f: sum(any(_coincide(p, c) for c in claves.split()) for p in ps) for f, claves in FONDOS.items()}
    mejor = max(puntos, key=puntos.get)
    return mejor if puntos[mejor] >= 3 else None
