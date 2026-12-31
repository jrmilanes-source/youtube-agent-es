"""La letra: plantillas, estrofas y cuánto dura cantarla."""
import re

MAXIMO = 210  # 3:30, el tope de cualquier canción o vídeo
MINIMO = 30
ENTRADA, SALIDA, PAUSA = 9, 5, 3  # segundos de música sin voz: al empezar, al acabar y entre partes

NOMBRES = {"estrofa": "Verse", "estribillo": "Chorus", "puente": "Bridge",
           "verse": "Verse", "chorus": "Chorus", "bridge": "Bridge"}
ESPANOL = {"Verse": "Estrofa", "Chorus": "Estribillo", "Bridge": "Puente"}
ETIQUETA = re.compile(r"^\s*\[\s*([^\W\d_]+)[^\]]*\]\s*$")


def partes(texto):
    """[{tipo, lineas}]. Acepta [Estrofa]/[Estribillo]/[Puente] o estrofas separadas por líneas vacías."""
    resultado, actual, tipo = [], [], None

    def cerrar():
        nonlocal actual
        if actual:
            resultado.append({"tipo": tipo, "lineas": actual})
        actual = []

    for linea in texto.replace("\r", "").split("\n"):
        m = ETIQUETA.match(linea)
        linea = re.sub(r"[\[\]<>]", "", linea).strip()
        if m:
            cerrar()
            tipo = NOMBRES.get(m.group(1).lower(), "Verse")
        elif not linea:
            cerrar()
        elif re.search(r"\w", linea):
            actual.append(linea)
    cerrar()
    vistas = [tuple(l.lower() for l in p["lineas"]) for p in resultado]
    for p, v in zip(resultado, vistas):
        if p["tipo"] is None:  # sin etiqueta: lo que se repite es el estribillo
            p["tipo"] = "Chorus" if vistas.count(v) > 1 else "Verse"
    return resultado


def para_cantar(texto):
    return "\n\n".join("\n".join([f"[{p['tipo']}]", *p["lineas"]]) for p in partes(texto))


def silabas(linea):
    return len(re.findall(r"[aeiouáéíóúü]+", linea.lower())) or 1


def duracion_estimada(texto, bpm):
    ps = partes(texto)
    if not ps:
        return 0
    compas = 240 / max(bpm, 90)  # en las nanas se canta a un compás por media línea
    cantado = sum(max(1, silabas(l) / 6) * compas for p in ps for l in p["lineas"])
    return round(ENTRADA + cantado + PAUSA * (len(ps) - 1) + SALIDA)


def revisar(texto, bpm):
    """Qué se cantará, cuánto dura y si se puede generar."""
    ps = partes(texto)
    segundos = duracion_estimada(texto, bpm)
    aviso = None
    if not ps:
        aviso = "Escribe una letra o elige una plantilla."
    elif segundos > MAXIMO:
        aviso = (f"La letra dura unos {reloj(segundos)} y el máximo es {reloj(MAXIMO)}. "
                 "Quita alguna estrofa.")
    return {"partes": [{"tipo": ESPANOL[p["tipo"]], "lineas": p["lineas"]} for p in ps],
            "segundos": max(MINIMO, segundos) if ps else 0, "aviso": aviso}


def reloj(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}"


PLANTILLAS = {
    "dientes": ("A cepillarse los dientes", """[Estrofa]
Arriba y abajo, cepillo sin parar,
mis dientes brillantes van a brillar.
Un poco de espuma, un poco de agua,
y una sonrisa que nunca se acaba.

[Estribillo]
¡Chiqui, chiqui, cha, cepíllate ya!
¡Chiqui, chiqui, cha, qué limpios están!
Por la mañana y antes de dormir,
con dientes limpios me gusta reír.

[Estrofa]
Primero los de alante, después los de atrás,
las muelas del fondo también lavarás.
Dos minutos juntos, vamos a contar,
y luego la boca vas a enjuagar.

[Estribillo]
¡Chiqui, chiqui, cha, cepíllate ya!
¡Chiqui, chiqui, cha, qué limpios están!
Por la mañana y antes de dormir,
con dientes limpios me gusta reír."""),
    "colores": ("El arcoíris de colores", """[Estrofa]
Roja es la manzana que voy a comer,
naranja es el sol al atardecer.
Amarillo el pollito que dice pío, pío,
y verde la rana que salta en el río.

[Estribillo]
Colores, colores, vamos a cantar,
rojo, verde, azul, como el ancho mar.
Colores, colores, míralos brillar,
en el arcoíris vamos a jugar.

[Estrofa]
Azul es el cielo donde vuela el avión,
morada la uva, rosa el corazón.
Blanca es la nube que pasa al volar,
y con mis colores voy a dibujar.

[Estribillo]
Colores, colores, vamos a cantar,
rojo, verde, azul, como el ancho mar.
Colores, colores, míralos brillar,
en el arcoíris vamos a jugar."""),
    "numeros": ("Cuenta conmigo hasta diez", """[Estrofa]
Uno es el sol que me viene a buscar,
dos son mis manos para saludar.
Tres son los globos que suben y van,
cuatro las patas del perro guardián.

[Estribillo]
Uno, dos y tres, cuenta otra vez,
cuatro, cinco y seis, muy bien lo hacéis.
Siete, ocho y nueve, todo se mueve,
y al llegar a diez, ¡salta con los pies!

[Estrofa]
Cinco son los dedos que puedo mover,
seis las estrellas al anochecer.
Siete los días para disfrutar,
ocho las patas del pulpo en el mar.

[Estribillo]
Uno, dos y tres, cuenta otra vez,
cuatro, cinco y seis, muy bien lo hacéis.
Siete, ocho y nueve, todo se mueve,
y al llegar a diez, ¡salta con los pies!"""),
    "animales": ("Los animales de la granja", """[Estrofa]
La vaca en el prado hace muu, muu, muu,
y yo le pregunto: ¿cómo estás tú?
El perro en la puerta hace guau, guau, guau,
y el gato en la silla contesta miau.

[Estribillo]
Todos los amigos vienen a cantar,
mueven las orejas, saltan sin parar.
Todos los amigos vienen a bailar,
¡qué bonita fiesta vamos a montar!

[Estrofa]
El pollo pequeño hace pío, pío, pío,
y el pato contento se baña en el río.
La oveja en el monte hace bee, bee, bee,
y el cerdo en el barro se moja los pies.

[Estribillo]
Todos los amigos vienen a cantar,
mueven las orejas, saltan sin parar.
Todos los amigos vienen a bailar,
¡qué bonita fiesta vamos a montar!"""),
    "dormir": ("Buenas noches, luna", """[Estrofa]
La luna en el cielo se pone a brillar,
las estrellas bailan sin despertar.
Mi osito de trapo me quiere abrazar,
cierro los ojitos, voy a descansar.

[Estribillo]
Duerme, duerme, corazón,
que la noche canta tu canción.
Sueña, sueña sin temor,
que te cuida todo mi amor."""),
    "manos": ("Lávate las manos", """[Estrofa]
Abro el grifo y sale el agua,
pongo jabón en cada palma.
Froto, froto, sin parar,
las burbujas van a volar.

[Estribillo]
Lava, lava, lávate,
manos limpias otra vez.
Lava, lava, lávate,
¡adiós, bichitos, hasta después!

[Estrofa]
Entre los dedos, por detrás,
las uñitas también verás.
Aclaro el agua y a secar,
manos limpias para jugar.

[Estribillo]
Lava, lava, lávate,
manos limpias otra vez.
Lava, lava, lávate,
¡adiós, bichitos, hasta después!"""),
}
