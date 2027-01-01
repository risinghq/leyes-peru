import unittest

from leyes import procedencias


def quitar(*renglones):
    return [texto for _, texto in procedencias.quitar(list(enumerate(renglones, 1)))]


class ProcedenciasTest(unittest.TestCase):
    def test_la_procedencia_no_es_un_parrafo_de_la_ley(self):
        for procedencia in (
            "(Artículo 12, Decreto Legislativo Nº 109)",
            "(Art. 20, inc. a), Dec. Leg. Nº 708)",
            "(Primera Disposición Final, Dec. Leg. Nº 708)",
        ):
            with self.subTest(procedencia):
                self.assertEqual(quitar("La concesión es irrevocable.", procedencia), ["La concesión es irrevocable."])

    def test_la_marca_de_la_procedencia_pasa_al_parrafo_anterior(self):
        self.assertEqual(
            quitar("La concesión es irrevocable.", "", "(Artículo 12, Decreto Legislativo Nº 109) (*)"),
            ["La concesión es irrevocable. (*)", ""],
        )

    def test_un_parentesis_del_texto_se_conserva(self):
        for renglon in ("(3) meses de notificada la resolución.", "(Artículo 12 de la presente ley)"):
            with self.subTest(renglon):
                self.assertEqual(quitar(renglon), [renglon])


if __name__ == "__main__":
    unittest.main()
