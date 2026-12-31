"""Servidor local: solo atiende a este ordenador."""
import json
import mimetypes
import re
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from . import letra, rutas
from .musica import ESTILOS
from .taller import Aviso, Taller

PUERTO = 8765
DESCARGABLE = re.compile(r"^(video\.mp4|miniatura\.jpg|cancion-\d+\.wav)$")


class Peticion(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    taller = None

    def log_message(self, *_):
        pass

    def _json(self, datos, codigo=200):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _atender(self, accion):
        # Otra web abierta en el navegador no debe poder usar la aplicación.
        if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self._json({"error": "No permitido"}, 403)
        try:
            accion(unquote(urlsplit(self.path).path))
        except Aviso as e:
            self._json({"error": str(e)}, 400)
        except (BrokenPipeError, ConnectionError):
            self.close_connection = True

    def do_GET(self):
        self._atender(self._leer)

    def do_POST(self):
        self._atender(self._hacer)

    def _leer(self, ruta):
        t = self.taller
        if ruta == "/":
            return self._fichero(rutas.APP / "web" / "index.html")
        if ruta == "/fuente.ttf":
            return self._fichero(rutas.FUENTE)
        if ruta == "/api/inicio":
            return self._json({
                "estilos": {k: v[0] for k, v in ESTILOS.items()}, "maximo": letra.MAXIMO,
                "plantillas": {k: {"titulo": a, "letra": b} for k, (a, b) in letra.PLANTILLAS.items()}})
        if ruta == "/api/estado":
            return self._json(t.estado())
        if ruta == "/api/proyectos":
            return self._json([{k: p[k] for k in ("id", "titulo", "duracion", "video")} for p in t.proyectos()])
        if m := re.fullmatch(r"/api/proyectos/([^/]+)", ruta):
            return self._json(t.leer(m[1]))
        if (m := re.fullmatch(r"/archivos/([^/]+)/([^/]+)", ruta)) and DESCARGABLE.match(m[2]):
            return self._fichero(t.carpeta(m[1]) / m[2])
        self._json({"error": "No encontrado"}, 404)

    def _hacer(self, ruta):
        n = int(self.headers.get("Content-Length") or 0)
        cuerpo = self.rfile.read(min(n, 200_000))
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json" or n > 200_000:
            return self._json({"error": "Petición no válida"}, 400)
        try:
            d = json.loads(cuerpo or b"{}")
            assert isinstance(d, dict)
        except (ValueError, AssertionError):
            return self._json({"error": "Petición no válida"}, 400)
        t = self.taller
        if ruta == "/api/revisar":
            estilo = d.get("estilo") if d.get("estilo") in ESTILOS else "alegre"
            return self._json(letra.revisar(str(d.get("letra", "")), ESTILOS[estilo][1]))
        if ruta == "/api/proyectos":
            versiones = d.get("versiones")
            return self._json(t.crear(d.get("titulo", ""), d.get("letra", ""), d.get("estilo"),
                                      versiones if isinstance(versiones, int) else 2))
        if m := re.fullmatch(r"/api/proyectos/([^/]+)/(version|video|cancelar)", ruta):
            if m[2] == "version":
                return self._json(t.otra_version(m[1]))
            if m[2] == "video":
                return self._json(t.pedir_video(m[1], d.get("n")))
            return self._json(t.cancelar(m[1]))
        self._json({"error": "No encontrado"}, 404)

    def _fichero(self, ruta):
        if not ruta.exists():
            return self._json({"error": "No encontrado"}, 404)
        total = ruta.stat().st_size
        a, b, codigo = 0, total - 1, 200
        # Sin rangos, el navegador no deja avanzar ni rebobinar el vídeo.
        if m := re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "")):
            if m[1]:
                a, b = int(m[1]), min(b, int(m[2]) if m[2] else b)
            elif m[2]:
                a = max(0, total - int(m[2]))
            if a > b:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{total}")
                self.send_header("Content-Length", "0")
                return self.end_headers()
            codigo = 206
        self.send_response(codigo)
        tipo = {".wav": "audio/wav", ".mp4": "video/mp4", ".html": "text/html; charset=utf-8"}.get(ruta.suffix)
        self.send_header("Content-Type", tipo or mimetypes.guess_type(ruta.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(b - a + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        if codigo == 206:
            self.send_header("Content-Range", f"bytes {a}-{b}/{total}")
        self.end_headers()
        with open(ruta, "rb") as f:
            f.seek(a)
            quedan = b - a + 1
            while quedan > 0 and (trozo := f.read(min(1 << 18, quedan))):
                self.wfile.write(trozo)
                quedan -= len(trozo)


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != "win32"  # en Windows permitiría dos copias a la vez

    def handle_error(self, peticion, direccion):
        if not isinstance(sys.exc_info()[1], ConnectionError):  # el navegador corta conexiones al cambiar de página
            super().handle_error(peticion, direccion)


def main():
    direccion = f"http://127.0.0.1:{PUERTO}"
    try:
        servidor = Servidor(("127.0.0.1", PUERTO), Peticion)
    except OSError:
        print("El estudio ya está abierto. Te lo enseño en el navegador.")
        webbrowser.open(direccion)
        return
    Peticion.taller = Taller()
    print(f"\n  Estudio Infantil abierto en {direccion}\n  No cierres esta ventana mientras lo uses.\n", flush=True)
    if "--sin-navegador" not in sys.argv:
        webbrowser.open(direccion)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
