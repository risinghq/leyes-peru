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

    def test_reconoce_las_firmas_de_un_gabinete_militar(self):
        ministros = "General de Brigada EP. JAVIER TANTALEAN VANINI, Ministro de Pesquería. " * 14
        cierre = f"Dado en la Casa de Gobierno, en Lima, a dieciséis días del mes de noviembre. {ministros} Por tanto: Mando se publique y cumpla."

        self.assertTrue(es_formula(cierre))
        self.assertTrue(es_formula(f"EL PRESIDENTE DE LA REPÚBLICA POR CUANTO: El Gobierno Revolucionario ha dado el Decreto Ley siguiente: {TITULO}"))
        self.assertFalse(es_formula(f"{cierre} Artículo 9.- Los ovinos se entregan en Lima."))

    def test_no_da_por_formula_el_texto_de_la_ley(self):
        for tramo in (f"{CIERRE} ANEXO Lista de bienes", "Los ovinos se entregan en Lima", "Por cuanto el Congreso ha dado la ley siguiente"):
            with self.subTest(tramo=tramo):
                self.assertFalse(es_formula(tramo))

    def test_reconoce_un_trozo_del_preambulo_que_el_diario_partio(self):
        delegacion = "el Congreso ha delegado en el Poder Ejecutivo la facultad de legislar en materia de salud"
        publicacion = f"EL PRESIDENTE DE LA REPÚBLICA POR CUANTO: {delegacion}; Ha dado el Decreto Legislativo siguiente: {TITULO} Artículo 1 Los ovinos se entregan en Lima"
        preambulo = formulas.preambulo_de(" ".join(palabras(publicacion)))
        ultimo = "la facultad de legislar en materia de salud ha dado el decreto legislativo siguiente"
        titulo = " ".join(palabras(TITULO))

        for tramo in ("ha delegado en el poder ejecutivo la facultad de legislar", ultimo, f"{ultimo} {titulo}"):
            with self.subTest(tramo=tramo):
                self.assertTrue(formulas.es_formula(tramo, titulo, preambulo))

        for tramo in ("la facultad de legislar", f"{ultimo} los ovinos se entregan en lima", "los ovinos se entregan en lima los dias de fiesta"):
            with self.subTest(tramo=tramo):
                self.assertFalse(formulas.es_formula(tramo, titulo, preambulo))


if __name__ == "__main__":
    unittest.main()
