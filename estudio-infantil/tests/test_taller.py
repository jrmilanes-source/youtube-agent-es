import http.client
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import quote

from estudio import __main__ as servidor
from estudio import motor, rutas
from estudio.taller import Aviso, Taller

LETRA = "El sol sale ya\npara jugar\n\nLa la la\ncanta sin parar"


class Falso(Taller):
    """El taller de verdad, pero sin lanzar la IA ni el montaje."""
    falla, frena = None, None

    def _lanzar(self, modulo, *argumentos):
        if self.frena:
            self.frena.wait(5)
        if self.actual["cancelada"]:
            raise Aviso("Cancelado")
        if modulo == self.falla:
            raise Aviso("No hay memoria suficiente.")
        if modulo == "musica":
            Path(argumentos[1]).write_bytes(b"RIFF" + bytes(1000))
        if modulo == "sincronia":
            Path(argumentos[2]).write_text('{"puntuacion": 90, "lineas": []}')
        if modulo == "video":
            (Path(argumentos[3]) / "video.mp4").write_bytes(b"mp4")


def espera(condicion):
    limite = time.time() + 5
    while not condicion():
        if time.time() > limite:
            raise AssertionError("tiempo agotado")
        time.sleep(.01)


class Base(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        for x in (mock.patch.object(rutas, "PROYECTOS", Path(carpeta.name) / "p"), mock.patch.object(rutas, "DATOS", Path(carpeta.name)),
                  mock.patch.object(motor, "preparado", lambda: True)):
            x.start()
            self.addCleanup(x.stop)
        self.t = Falso()

    def quieto(self):
        def libre():
            with self.t.cerrojo:
                return not self.t.cola and self.t.actual is None
        espera(libre)


class Cola(Base):
    def test_de_la_letra_al_video(self):
        p = self.t.crear("El sol", LETRA, "alegre", 2)
        self.quieto()
        p = self.t.leer(p["id"])
        self.assertEqual([(v["estado"], v["puntuacion"]) for v in p["versiones"]], [("listo", 90)] * 2)
        self.assertNotEqual(p["versiones"][0]["semilla"], p["versiones"][1]["semilla"])
        self.t.pedir_video(p["id"], 2)
        self.quieto()
        self.assertEqual(self.t.leer(p["id"])["video"], {"version": 2, "estado": "listo"})

    def test_un_fallo_no_para_la_cola(self):
        self.t.falla = "musica"
        a = self.t.crear("Uno", LETRA, "alegre", 1)["id"]
        self.quieto()
        self.assertEqual(self.t.leer(a)["versiones"][0], {**self.t.leer(a)["versiones"][0], "estado": "error", "error": "No hay memoria suficiente."})
        self.t.falla = None
        b = self.t.crear("Dos", LETRA, "alegre", 1)["id"]
        self.quieto()
        self.assertEqual(self.t.leer(b)["versiones"][0]["estado"], "listo")

    def test_cancelar_lo_que_se_hace_y_lo_que_espera(self):
        self.t.frena = threading.Event()
        id_ = self.t.crear("Uno", LETRA, "alegre", 3)["id"]
        espera(lambda: self.t.actual)
        self.t.cancelar(id_)
        self.t.frena.set()
        self.quieto()
        self.assertEqual({v["estado"] for v in self.t.leer(id_)["versiones"]}, {"cancelado"})

    def test_lo_que_no_vale_se_explica(self):
        for datos in (("", LETRA, "alegre"), ("a", "", "alegre"), ("a", LETRA, "rock"), ("a", (LETRA + "\n\n") * 40, "alegre")):
            with self.assertRaises(Aviso):
                self.t.crear(*datos, 1)
        with self.assertRaises(Aviso):
            self.t.leer("../../etc")
        id_ = self.t.crear("¿?¡!", LETRA, "alegre", 1)["id"]
        self.assertTrue(id_.startswith("cancion-"))
        with self.assertRaises(Aviso):
            self.t.pedir_video(id_, 7)
        self.quieto()

    def test_al_reabrir_lo_que_quedo_a_medias_no_se_queda_colgado(self):
        id_ = self.t.crear("Uno", LETRA, "alegre", 1)["id"]
        self.quieto()
        f = rutas.PROYECTOS / id_ / "proyecto.json"
        p = json.loads(f.read_text("utf-8"))
        p["versiones"][0]["estado"] = "haciendo"
        f.write_text(json.dumps(p), "utf-8")
        (rutas.PROYECTOS / "roto").mkdir()
        (rutas.PROYECTOS / "roto" / "proyecto.json").write_text("{")
        otro = Falso()
        self.assertEqual(otro.leer(id_)["versiones"][0]["estado"], "error")
        self.assertEqual(len(otro.proyectos()), 1)


class Servidor(Base):
    def setUp(self):
        super().setUp()
        servidor.Peticion.taller = self.t
        self.s = servidor.Servidor(("127.0.0.1", 0), servidor.Peticion)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)

    def pide(self, metodo, ruta, datos=None, **cabeceras):
        c = http.client.HTTPConnection("127.0.0.1", self.s.server_port, timeout=5)
        if datos is not None:
            cabeceras.setdefault("Content-Type", "application/json")
        c.request(metodo, quote(ruta, safe="/%"), None if datos is None else json.dumps(datos), cabeceras)
        r = c.getresponse()
        cuerpo = r.read()
        c.close()
        return r, cuerpo

    def test_recorrido_completo(self):
        self.assertIn(b"Estudio Infantil", self.pide("GET", "/")[1])
        self.assertEqual(json.loads(self.pide("GET", "/api/inicio")[1])["maximo"], 210)
        r, c = self.pide("POST", "/api/proyectos", {"titulo": "Niñas", "letra": LETRA, "estilo": "alegre", "versiones": 1})
        id_ = json.loads(c)["id"]
        self.quieto()
        r, c = self.pide("GET", f"/archivos/{id_}/cancion-1.wav", Range="bytes=2-5")
        self.assertEqual((r.status, c, r.headers["Content-Range"]), (206, b"FF\0\0", "bytes 2-5/1004"))
        self.assertEqual(self.pide("GET", f"/archivos/{id_}/cancion-1.wav", Range="bytes=5000-")[0].status, 416)
        self.assertEqual(self.pide("GET", f"/archivos/{id_}/proyecto.json")[0].status, 404)
        self.assertEqual(self.pide("GET", "/archivos/..%2f..%2fetc/video.mp4")[0].status, 404)

    def test_otra_web_no_puede_usar_la_aplicacion(self):
        self.assertEqual(self.pide("GET", "/api/proyectos", Host="maligna.example")[0].status, 403)
        self.assertEqual(self.pide("POST", "/api/proyectos", {}, **{"Content-Type": "text/plain"})[0].status, 400)

    def test_peticiones_estropeadas(self):
        for ruta, datos in (("/api/proyectos", []), ("/api/proyectos", {"titulo": 3}), ("/api/proyectos/nada/video", {"n": "x"})):
            r, c = self.pide("POST", ruta, datos)
            self.assertEqual(r.status, 400)
            self.assertIn("error", json.loads(c))


if __name__ == "__main__":
    unittest.main()
