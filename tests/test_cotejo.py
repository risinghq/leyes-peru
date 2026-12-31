import unittest

from leyes.cotejo import palabras


class PalabrasTest(unittest.TestCase):
    def test_una_abreviatura_ante_su_numero_es_la_palabra_entera(self):
        self.assertEqual(palabras("Art. 5, inc. b) y Arts. 7"), palabras("Artículo 5, inciso b) y Artículos 7"))

    def test_una_silaba_suelta_no_es_una_abreviatura(self):
        self.assertEqual(palabras("el art ículo"), ["el", "art", "iculo"])


if __name__ == "__main__":
    unittest.main()
