import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from estudio import clips


def linea(texto, inicio, fin):
    ps = texto.split()
    paso = (fin - inicio) / len(ps)
    return {"texto": texto, "inicio": inicio, "fin": fin,
            "palabras": [[p, inicio + k * paso, inicio + (k + 1) * paso] for k, p in enumerate(ps)]}


CLIPS = [{"archivo": "a.mp4", "comodin": True}, {"archivo": "b.mp4", "comodin": True}, {"archivo": "c.mp4", "comodin": True},
         {"archivo": "perro.mp4", "temas": "perr guau"}, {"archivo": "navidad.mp4", "temas": "navidad"}]


class Cortes(unittest.TestCase):
    def test_van_al_compas_y_no_pasan_de_lo_que_dura_un_clip(self):
        for bpm in (72, 100, 112, 124):
            for primero in (0, .1, .45):
                for duracion in (30, 131.7, 210):
                    t = clips.cortes(duracion, bpm, primero, 4.9)
                    tramos = [b - a for a, b in zip(t, [*t[1:], duracion])]
                    self.assertEqual(t[0], 0)
                    self.assertTrue(all(.3 < x <= 4.9 for x in tramos), (bpm, primero, duracion, tramos))
                    pulso = 60 / bpm
                    for x in t[1:]:
                        self.assertAlmostEqual(((x - primero) / pulso + .5) % 1, .5, places=5)


class Elegir(unittest.TestCase):
    def test_la_letra_manda_y_no_se_repite_seguido(self):
        lineas = [linea("El perro hace guau", 8, 12), linea("y el sol nos mira", 12, 16)]
        t = [0, 4, 8, 12, 16, 20]
        usados = [n for n, _ in clips.elegir("Mi canción", lineas, t, 24, CLIPS)]
        self.assertEqual(usados[2], "perro.mp4")
        self.assertNotIn("navidad.mp4", usados)
        self.assertTrue(all(x != y for x, y in zip(usados, usados[1:])))

    def test_lo_de_temporada_solo_sale_en_su_temporada(self):
        nieve = {"archivo": "nieve.mp4", "temas": "perr corre", "solo": "nieve navidad"}
        def usados(texto):
            return [n for n, _ in clips.elegir("x", [linea(texto, 0, 4)], [0, 4], 8, [*CLIPS[:3], nieve])]
        self.assertNotIn("nieve.mp4", usados("mi perro corre mucho"))
        self.assertIn("nieve.mp4", usados("mi perro corre en la nieve"))

    def test_un_clip_repetido_cambia_de_encuadre(self):
        e = clips.elegir("x", [], list(range(0, 40, 4)), 40, CLIPS)
        self.assertEqual(len(set(e[:9])), 9)


class Letra(unittest.TestCase):
    def test_nada_de_la_letra_se_toma_como_orden_de_formato(self):
        s = clips.subtitulos(r"Mi {\b1}título", "", [linea(r"hola {\fs900} \N mundo", 5, 8)], 20)
        eventos = s.split("[Events]")[1]
        self.assertNotIn(r"\fs900", eventos.replace(r"\fs150", ""))
        self.assertNotIn(r"\N", eventos)
        self.assertNotIn(r"{\b1}", eventos)

    def test_una_linea_no_pisa_a_la_siguiente(self):
        s = clips.subtitulos("T", "", [linea("uno dos", 5, 8), linea("tres cuatro", 8.1, 11), linea("cinco", 11, 12)], 13)
        filas = [l.split(",") for l in s.split("\n") if ",Letra," in l]
        for a, b in zip(filas, filas[1:]):
            self.assertLessEqual(a[2], b[1])


class Biblioteca(unittest.TestCase):
    def test_sin_clips_o_con_el_indice_roto_se_usan_los_dibujos(self):
        with tempfile.TemporaryDirectory() as c, mock.patch.object(clips, "CARPETA", Path(c)):
            self.assertIsNone(clips.biblioteca())
            for texto in ("{", "[]", '{"clips": 3}', json.dumps({"clips": CLIPS})):
                (Path(c) / "clips.json").write_text(texto, "utf-8")
                self.assertIsNone(clips.biblioteca(), texto)
            for x in CLIPS[:4]:
                (Path(c) / x["archivo"]).touch()
            self.assertEqual(len(clips.biblioteca()["clips"]), 4)


if __name__ == "__main__":
    unittest.main()
