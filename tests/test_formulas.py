import unittest

from leyes import formulas
from leyes.cotejo import palabras

TITULO = "Ley que autoriza la compra de ovinos de pelo"
CIERRE = "Comuníquese al señor Presidente de la República para su promulgación. En Lima, a los dos días del mes de abril."


def es_formula(tramo):
    return formulas.es_formula(" ".join(palabras(tramo)), " ".join(palabras(TITULO)))


class FormulasTest(unittest.TestCase):
    def test_reconoce_lo_que_rodea_a_la_ley_en_el_diario(self):
        encabezado = f"LEY Nº 26944 EL PRESIDENTE DE LA REPÚBLICA POR CUANTO: El Congreso ha dado la Ley siguiente: {TITULO} Artículo 1"

        for tramo in (encabezado, CIERRE, "la compra de ovinos"):
            with self.subTest(tramo=tramo):
                self.assertTrue(es_formula(tramo))

    def test_no_da_por_formula_el_texto_de_la_ley(self):
        for tramo in (f"{CIERRE} ANEXO Lista de bienes", "Los ovinos se entregan en Lima", "Por cuanto el Congreso ha dado la ley siguiente"):
            with self.subTest(tramo=tramo):
                self.assertFalse(es_formula(tramo))


if __name__ == "__main__":
    unittest.main()
