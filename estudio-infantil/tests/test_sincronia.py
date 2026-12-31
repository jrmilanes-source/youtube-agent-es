import unittest

from estudio.sincronia import sincronizar


def oido(texto, desde=0, paso=.5):
    return [(p, desde + k * paso, desde + (k + 1) * paso) for k, p in enumerate(texto.split())]


class Sincronia(unittest.TestCase):
    def test_cada_palabra_recibe_su_tiempo(self):
        r = sincronizar("[Verse]\nEl sol sale ya\n\n[Chorus]\nLa la canta", oido("el sol sale ya la la canta", 10), 20)
        self.assertEqual(r["puntuacion"], 100)
        self.assertEqual([l["parte"] for l in r["lineas"]], [0, 1])
        self.assertEqual([p[1] for l in r["lineas"] for p in l["palabras"]], [10, 10.5, 11, 11.5, 12, 12.5, 13])

    def test_los_tiempos_nunca_van_hacia_atras(self):
        r = sincronizar("uno dos tres cuatro\ncinco seis siete ocho", oido("uno dos tes ... cinco seis sete ocho", 5), 30)
        t = [p[1] for l in r["lineas"] for p in l["palabras"]]
        self.assertEqual(t, sorted(t))

    def test_si_no_se_entiende_nada_reparte_la_letra(self):
        r = sincronizar("una línea\notra línea", [], 40)
        self.assertEqual(len(r["lineas"]), 2)
        self.assertLessEqual(r["lineas"][-1]["fin"], 40)
        self.assertEqual(r["puntuacion"], 0)


if __name__ == "__main__":
    unittest.main()
