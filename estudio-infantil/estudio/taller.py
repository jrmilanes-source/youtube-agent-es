"""Los proyectos en disco y la cola de trabajo: un solo trabajo pesado a la vez, en procesos aparte."""
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import uuid
from collections import deque

from . import letra, motor, rutas
from .iconos import plana
from .musica import ESTILOS
from .textos import para_youtube

MAX_VERSIONES = 12
# Por segundo de canción en un PC sin tarjeta gráfica; se corrige con lo que tarde de verdad.
RITMO = {"cancion": 3.6, "video": 1.2}
ID = re.compile(r"^[a-z0-9ñ-]{1,60}$")


class Aviso(Exception):
    """Error que se enseña tal cual a quien usa la aplicación."""


class Taller:
    def __init__(self):
        self.cerrojo = threading.RLock()
        self.cola = deque()
        self.actual = None
        self.proceso = None
        self.error_motor = None
        self.despertar = threading.Condition(self.cerrojo)
        rutas.PROYECTOS.mkdir(parents=True, exist_ok=True)
        for p in self.proyectos():  # lo que quedó a medias al cerrar
            cambiado = False
            for x in [*p["versiones"], p["video"]]:
                if x and x["estado"] in ("espera", "haciendo"):
                    x.update(estado="error", error="Se cerró la aplicación antes de terminar.")
                    cambiado = True
            if cambiado:
                self._guardar(p)
        threading.Thread(target=self._trabajar, daemon=True).start()

    # ---------- proyectos ----------
    def carpeta(self, id_):
        if not ID.match(id_) or not (rutas.PROYECTOS / id_ / "proyecto.json").exists():
            raise Aviso("Ese proyecto ya no existe.")
        return rutas.PROYECTOS / id_

    def leer(self, id_):
        with self.cerrojo:
            return json.loads((self.carpeta(id_) / "proyecto.json").read_text("utf-8"))

    def _guardar(self, p):
        destino = rutas.PROYECTOS / p["id"] / "proyecto.json"
        temporal = destino.with_suffix(".tmp")
        temporal.write_text(json.dumps(p, ensure_ascii=False, indent=1), "utf-8")
        for intento in range(5):  # el antivirus de Windows puede retener el fichero un instante
            try:
                os.replace(temporal, destino)
                return
            except PermissionError:
                time.sleep(.1 * (intento + 1))
        os.replace(temporal, destino)

    def proyectos(self):
        salida = []
        for f in rutas.PROYECTOS.glob("*/proyecto.json"):
            try:
                salida.append(json.loads(f.read_text("utf-8")))
            except (OSError, ValueError):
                continue  # un proyecto estropeado no impide abrir los demás
        return sorted(salida, key=lambda p: -p["creado"])

    def crear(self, titulo, texto, estilo, versiones):
        titulo = " ".join(str(titulo).split())[:80]
        if not titulo:
            raise Aviso("Ponle un título a la canción.")
        if estilo not in ESTILOS:
            raise Aviso("Elige un estilo.")
        r = letra.revisar(str(texto), ESTILOS[estilo][1])
        if r["aviso"]:
            raise Aviso(r["aviso"])
        base = "-".join(re.findall(r"[a-z0-9ñ]+", plana(titulo)))[:40].strip("-") or "cancion"
        id_ = f"{base}-{uuid.uuid4().hex[:6]}"
        (rutas.PROYECTOS / id_).mkdir()
        p = {"id": id_, "titulo": titulo, "letra": str(texto), "estilo": estilo, "duracion": r["segundos"],
             "creado": time.time(), "versiones": [], "video": None, "youtube": para_youtube(titulo, str(texto))}
        with self.cerrojo:
            self._guardar(p)
            for _ in range(max(1, min(4, int(versiones)))):
                self.otra_version(id_)
        return self.leer(id_)

    def otra_version(self, id_):
        with self.cerrojo:
            p = self.leer(id_)
            if len(p["versiones"]) >= MAX_VERSIONES:
                raise Aviso(f"Ya hay {MAX_VERSIONES} versiones. Crea otra canción con la misma letra.")
            n = len(p["versiones"]) + 1
            p["versiones"].append({"n": n, "semilla": random.randrange(1, 2**31), "estado": "espera"})
            self._guardar(p)
            self._encolar(("cancion", id_, n))
        return p

    def pedir_video(self, id_, n):
        with self.cerrojo:
            p = self.leer(id_)
            v = next((v for v in p["versiones"] if v["n"] == n), None)
            if not v or v["estado"] != "listo":
                raise Aviso("Esa versión de la canción todavía no está lista.")
            if p["video"] and p["video"]["estado"] in ("espera", "haciendo"):
                raise Aviso("El vídeo ya se está haciendo.")
            p["video"] = {"version": n, "estado": "espera"}
            self._guardar(p)
            self._encolar(("video", id_, n))
        return p

    def cancelar(self, id_):
        with self.cerrojo:
            for tarea in [t for t in self.cola if t[1] == id_]:
                self.cola.remove(tarea)
                self._marcar(tarea, "cancelado")
            if self.actual and self.actual["tarea"][1] == id_:
                self.actual["cancelada"] = True
                if self.proceso:
                    self.proceso.kill()
        return self.leer(id_)

    # ---------- cola ----------
    def _encolar(self, tarea):
        self.error_motor = None
        self.cola.append(tarea)
        self.despertar.notify()

    def _marcar(self, tarea, estado, **mas):
        tipo, id_, n = tarea
        with self.cerrojo:
            p = self.leer(id_)
            x = p["video"] if tipo == "video" else next(v for v in p["versiones"] if v["n"] == n)
            x.pop("error", None)
            x.update(estado=estado, **mas)
            self._guardar(p)

    def estado(self):
        with self.cerrojo:
            a = None
            if self.actual:
                avance = self.actual["avance"]
                if avance is None:  # estimación por tiempo: nunca llega a 100 antes de acabar
                    avance = min(97, 100 * (time.time() - self.actual["inicio"]) / self.actual["previsto"])
                a = {"tipo": self.actual["tarea"][0], "id": self.actual["tarea"][1], "n": self.actual["tarea"][2],
                     "avance": int(avance), "fase": self.actual["fase"],
                     "quedan": max(5, int(self.actual["previsto"] - (time.time() - self.actual["inicio"])))}
            return {"motor": motor.preparado(), "error_motor": self.error_motor, "actual": a, "en_cola": len(self.cola),
                    "descarga": motor.progreso() if a and a["fase"] == "motor" else None}

    def _trabajar(self):
        while True:
            with self.cerrojo:
                while not self.cola:
                    self.despertar.wait()
                tarea = self.cola.popleft()
                duracion = self.leer(tarea[1])["duracion"]
                self.actual = {"tarea": tarea, "inicio": time.time(), "avance": None, "fase": tarea[0],
                               "previsto": 25 + duracion * RITMO[tarea[0]], "cancelada": False}
                self._marcar(tarea, "haciendo")
            try:
                extra = self._cancion(tarea) if tarea[0] == "cancion" else self._video(tarea)
                self._marcar(tarea, "listo", **extra)
            except Exception as e:  # noqa: BLE001 - cualquier fallo se muestra y la cola sigue
                if self.actual["cancelada"]:
                    self._marcar(tarea, "cancelado")
                else:
                    self._marcar(tarea, "error", error=str(e) or type(e).__name__)
            finally:
                with self.cerrojo:
                    self.actual = self.proceso = None

    def _lanzar(self, modulo, *argumentos):
        entorno = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}
        entorno["PYTHONPATH"] = str(rutas.APP.parent)
        with self.cerrojo:
            if self.actual["cancelada"]:
                raise Aviso("Cancelado")
            self.proceso = subprocess.Popen(
                [sys.executable, "-m", f"estudio.{modulo}", *map(str, argumentos)], stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=entorno, cwd=rutas.DATOS,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        cola = deque(maxlen=60)
        for l in self.proceso.stdout:
            if l.startswith("PROGRESO "):
                self.actual["avance"] = int(l.split()[1])
            else:
                cola.append(l)
        codigo = self.proceso.wait()
        if codigo:
            registro = "".join(cola)
            (rutas.DATOS / "ultimo-error.txt").write_text(registro, "utf-8")
            if self.actual["cancelada"]:
                raise Aviso("Cancelado")
            raise Aviso(explicar(modulo, codigo, registro))

    def _cancion(self, tarea):
        _, id_, n = tarea
        p, carpeta = self.leer(id_), self.carpeta(id_)
        if not motor.preparado():
            self.actual["fase"] = "motor"
            try:
                self._lanzar("motor")
            except Aviso as e:
                self.error_motor = None if self.actual["cancelada"] else str(e)
                raise
            self.actual.update(fase="cancion", inicio=time.time())
        inicio = time.time()
        version = next(v for v in p["versiones"] if v["n"] == n)
        peticion = carpeta / f"peticion-{n}.json"
        peticion.write_text(json.dumps({"letra": letra.para_cantar(p["letra"]), "estilo": p["estilo"],
                                        "duracion": p["duracion"], "semilla": version["semilla"]}, ensure_ascii=False), "utf-8")
        self._lanzar("musica", peticion, carpeta / f"cancion-{n}.wav")
        self.actual["fase"] = "escuchar"
        self._lanzar("sincronia", peticion, carpeta / f"cancion-{n}.wav", carpeta / f"sincronia-{n}.json")
        RITMO["cancion"] = max(.2, (time.time() - inicio - 25) / p["duracion"])
        r = json.loads((carpeta / f"sincronia-{n}.json").read_text("utf-8"))
        return {"puntuacion": r["puntuacion"]}

    def _video(self, tarea):
        _, id_, n = tarea
        carpeta = self.carpeta(id_)
        self._lanzar("video", carpeta / "proyecto.json", carpeta / f"cancion-{n}.wav",
                     carpeta / f"sincronia-{n}.json", carpeta)
        return {}


def explicar(modulo, codigo, registro):
    bajo = registro.lower()
    if codigo in (-9, 137, 3221225477) or "memoryerror" in bajo or "not enough memory" in bajo or "paging file" in bajo \
            or "archivo de paginaci" in bajo:
        return "No hay memoria suficiente. Cierra el navegador y otros programas, y vuelve a intentarlo."
    if "no space left" in bajo or "winerror 112" in bajo:
        return "No queda espacio en el disco."
    if modulo == "motor":
        ultima = next((l for l in reversed(registro.strip().split("\n")) if "Hacen falta" in l), None)
        return ultima.split("Error: ")[-1] if ultima else \
            "La descarga se ha cortado. Comprueba la conexión y vuelve a intentarlo: seguirá por donde iba."
    donde = {"musica": "la canción", "sincronia": "la revisión de la letra", "video": "el vídeo"}[modulo]
    return f"Ha fallado {donde}. El detalle está en {rutas.DATOS / 'ultimo-error.txt'}"
