import unittest

from estudio import letra
from estudio.textos import para_youtube


class Letra(unittest.TestCase):
    def test_lo_que_se_repite_es_el_estribillo(self):
        ps = letra.partes("Uno\ndos\n\nLa la\n\nTres\n\nla LA")
        self.assertEqual([p["tipo"] for p in ps], ["Verse", "Chorus", "Verse", "Chorus"])

    def test_etiquetas_en_español_y_texto_de_windows(self):
        ps = letra.partes("[Estribillo]\r\n¡Hola!\r\n[Puente 2]\r\nAdiós\r\n")
        self.assertEqual(ps, [{"tipo": "Chorus", "lineas": ["¡Hola!"]}, {"tipo": "Bridge", "lineas": ["Adiós"]}])

    def test_lineas_sin_palabras_no_se_cantan(self):
        self.assertEqual(letra.partes("***\n---\n\n♪"), [])

    def test_vacia_y_demasiado_larga_avisan(self):
        self.assertTrue(letra.revisar("  \n ", 112)["aviso"])
        larga = letra.revisar("\n\n".join(["Esta es una estrofa que habla del sol\n" * 6] * 12), 112)
        self.assertIn("3:30", larga["aviso"])

    def test_las_plantillas_caben_en_cualquier_estilo(self):
        from estudio.musica import ESTILOS
        for clave, (titulo, texto) in letra.PLANTILLAS.items():
            for estilo in ESTILOS.values():
                r = letra.revisar(texto, estilo[1])
                self.assertTrue(30 <= r["segundos"], clave)
                if clave != "dormir" and estilo[1] < 80:
                    continue  # una letra larga en nana puede pasarse: la web lo avisa
                self.assertIsNone(r["aviso"], (clave, estilo))


class Textos(unittest.TestCase):
    def test_limites_de_youtube(self):
        y = para_youtube("<b>Título</b> larguísimo " * 9, "Hola <niños>\n" * 900)
        self.assertLessEqual(len(y["titulo"]), 100)
        self.assertLessEqual(len(y["descripcion"]), 5000)
        self.assertLessEqual(len(y["etiquetas"]), 500)
        self.assertNotRegex(y["titulo"] + y["descripcion"], "[<>]")

    def test_las_etiquetas_guardan_los_acentos(self):
        e = para_youtube("¡Un día, feliz!", "La la la")["etiquetas"].split(", ")
        self.assertIn("un día feliz", e)
        self.assertIn("canción infantil día", e)


if __name__ == "__main__":
    unittest.main()
