"""Cutting one act out of an edition of El Peruano, and reading its pages and its search engine."""

import unittest

from tools import gazette

OLD_EDITION = """DECRETO DE URGENCIA
N° 041-2002
Artículo 1.- Objeto
Créase el Programa.
Artículo 2.- Recursos
Se financia según el Informe Nº 0002-94
con cargo a la partida
498981
Lima, jueves 8 de agosto de 2002
que se indica.
ALEJANDRO TOLEDO MANRIQUE
Presidente de la República
15210
ORDENANZA Nº 7
LUIS CASTAÑEDA LOSSIO
Alcalde de Lima
15211
FE DE ERRATAS
LEY Nº 27333
DICE: rectoras del
DEBE DECIR: rectoras el
15212
FE DE ERRATAS
LEY Nº 27334
DICE: abtenida
DEBE DECIR: obtenida
15213
"""
EDITION = """LEY Nº 27.762
Artículo Único.- Precisa la ley
\fLa presente Ley rige desde mañana. 15211-1
FE DE ERRATAS
DECRETO LEGISLATIVO Nº 1132
DICE: siete
DEBE DECIR: ocho
876543-2
"""


def first_cutting(act, edition):
    return next(gazette.cuttings(act, edition))


class CuttingTest(unittest.TestCase):
    def test_an_old_announcement_ends_at_the_number_after_the_signature(self):
        text, pages = first_cutting("decreto-de-urgencia-041-2002", OLD_EDITION)

        self.assertTrue(text.startswith("DECRETO DE URGENCIA\nN° 041-2002\n"))
        self.assertIn("498981\nque se indica.\n", text)
        self.assertTrue(text.endswith("Presidente de la República\n"))
        self.assertEqual(pages, (1, 1))

    def test_a_law_over_two_pages_keeps_its_last_line_without_the_announcement_number(self):
        text, pages = first_cutting("ley-27762", EDITION)

        self.assertTrue(text.endswith("Precisa la ley\nLa presente Ley rige desde mañana.\n"))
        self.assertEqual(pages, (1, 2))

    def test_a_correction_notice_is_not_taken_for_the_act_that_it_corrects(self):
        text, _ = first_cutting("fe-de-erratas-decreto-legislativo-1132", EDITION)

        self.assertTrue(text.startswith("FE DE ERRATAS\n"))
        self.assertTrue(text.endswith("DEBE DECIR: ocho\n"))
        self.assertEqual(list(gazette.cuttings("ley-1132", EDITION)), [])

    def test_an_old_correction_notice_ends_at_its_number_without_a_signature(self):
        text, _ = first_cutting("fe-de-erratas-ley-27333", OLD_EDITION)

        self.assertTrue(text.endswith("DEBE DECIR: rectoras el\n"))

    def test_a_year_on_its_own_line_does_not_close_a_correction_notice(self):
        notice = "FE DE ERRATAS\nLEY Nº 28770\nPublicada el 4 de julio de\n2006.\nDICE: técnica\nDEBE DECIR: médica\n15214\n"

        text, _ = first_cutting("fe-de-erratas-ley-28770", OLD_EDITION + notice)

        self.assertTrue(text.endswith("DEBE DECIR: médica\n"))

    def test_an_edition_with_quotation_marks_for_the_degree_sign_gives_its_law(self):
        edition = "LEY N” 27005\nArtículo l”.- Referencia\nALBERTO FUJIMORI FUJIMORI\n14117-1\n"

        text, _ = first_cutting("ley-27005", edition)

        self.assertTrue(text.startswith("LEY N” 27005\n"))


class SearchTest(unittest.TestCase):
    def test_the_number_of_an_act_leaves_out_its_kind_and_its_correction_notice(self):
        for act, number in (
            ("ley-28476", "28476"),
            ("decreto-legislativo-1447", "1447"),
            ("decreto-de-urgencia-035-2010", "035-2010"),
            ("fe-de-erratas-ley-27333", "27333"),
        ):
            with self.subTest(act=act):
                self.assertEqual(gazette.number(act), number)

    def test_the_days_of_an_act_leave_out_the_announcements_that_only_name_it(self):
        found = [
            {"tipoDispositivo": "LEY", "numeroDispositivo": "N° 31025", "fechaPublicacion": "20200618"},
            {"tipoDispositivo": "DECRETO SUPREMO", "numeroDispositivo": "N° 31025", "fechaPublicacion": "20200701"},
            {"tipoDispositivo": "Avisos Diversos", "fechaPublicacion": "20200812"},
            {"tipoDispositivo": None, "numeroDispositivo": None, "fechaPublicacion": "20201221"},
        ]

        self.assertEqual(gazette.days_of_the_act("ley-31025", found), ["2020-06-18"])

    def test_a_value_that_the_page_shares_is_copied_once(self):
        data = [[1, 1, -1], {"_2": 3}, "titulo", "Fe de erratas"]

        first, second, nothing = gazette.resolve(data, 0, {})

        self.assertEqual(first, {"titulo": "Fe de erratas"})
        self.assertIs(first, second)
        self.assertIsNone(nothing)


class PageTest(unittest.TestCase):
    def test_a_header_without_a_title_stays_out_of_the_text(self):
        date_words = "Miércoles 10 de julio de 2013".split()
        words = [
            (89, 89, 94, 97, "El"), (95, 89, 130, 97, "Peruano"), (481, 95, 510, 103, "498981"),
            *((90 + 22 * place, 98, 108 + 22 * place, 106, word) for place, word in enumerate(date_words)),
            (81, 112, 140, 120, "vinculados"), (323, 112, 380, 120, "mecanismos"),
        ]  # fmt: skip

        self.assertEqual(gazette.read_page(595, words), ["vinculados", "mecanismos"])

    def test_the_header_of_1999_is_the_first_line_at_any_height(self):
        words = [
            (100, 149, 130, 157, "Pág."), (132, 149, 170, 157, "172762"), (330, 149, 370, 157, "NORMAS"),
            (372, 149, 410, 157, "LEGALES"), (100, 166, 160, 174, "lada"), (390, 166, 440, 174, "Artículo"),
        ]  # fmt: skip

        self.assertEqual(gazette.read_page(739, words), ["lada", "Artículo"])

    def test_the_front_page_of_1998_ends_at_the_date(self):
        date_words = "Lima, sábado 19 de diciembre de 1998 AÑO XVI - N” 6751 Pás. 167439".split()
        words = [
            (200, 125, 300, 133, "LEGALES"),
            *((40 + 30 * place, 172, 68 + 30 * place, 180, word) for place, word in enumerate(date_words)),
            (40, 200, 140, 208, "CONGRESO"), (330, 188, 400, 196, "presente"),
        ]  # fmt: skip

        self.assertEqual(gazette.read_page(593, words), ["CONGRESO", "presente"])

    def test_a_full_width_title_separates_two_stretches_of_columns(self):
        def word(left, top, text, width=60):
            return left, top, left + width, top + 10, text

        words = [
            word(50, 100, "uno"), word(350, 100, "tres"),
            word(50, 112, "dos"), word(350, 112, "cuatro"),
            word(200, 300, "TÍTULO", 200),
            word(50, 500, "cinco"), word(350, 500, "seis"),
        ]  # fmt: skip

        self.assertEqual(gazette.read_page(600, words), ["uno", "dos", "tres", "cuatro", "TÍTULO", "cinco", "seis"])


if __name__ == "__main__":
    unittest.main()
