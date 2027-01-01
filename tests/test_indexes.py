"""The bill indexes of 1980 to 1992 and the subject index of SPIJ."""

import unittest

from laws import bills, index
from tests.support import ask


def bills_numbered(number):
    first = number.split(",")[0]
    period = first.split("/")[-1][:4]
    return [line.split("\t") for line in ask("bills", number, "--period", period).stdout.splitlines()]


class BillIndexTest(unittest.TestCase):
    def test_a_bill_gives_its_author_and_the_page_of_the_index(self):
        for number, date, title, page, authors in (
            ("00003/1985-S", "1985-08-06", "Derógase la Ley N° 23231", "1985-1990.pdf#page=1", "Poder Ejecutivo"),
            ("02099/1985-D", "1988-11-10", "Folios : 02", "1985-1990.pdf#page=408", "Terrones Negrete, Eudoro"),
            ("1116/83-CD-SEN/1980-D", "1983-08-08", "(9 folios)", "1985-1.pdf#page=155", "Bernales Ballesteros, Enrique."),
        ):
            with self.subTest(number=number):
                [(_, filed, state, description, url, author)] = bills_numbered(number)

                self.assertEqual((filed, author), (date, authors))
                self.assertEqual(state, "El índice no indica resultado")
                self.assertIn(title, description)
                self.assertTrue(url.endswith(page), url)

    def test_the_last_line_of_a_row_does_not_enter_the_next_one(self):
        [row] = bills_numbered("00054/1980-S")
        self.assertTrue(row[3].startswith("El jefe del Servicio de Inteligencia"), row[3])

    def test_a_number_of_the_senate_in_the_index_of_deputies_links_to_that_index(self):
        pages = {row[4].rsplit("/", 1)[-1] for row in bills_numbered("00075/1990-S")}
        self.assertEqual(pages, {"senado_90-92.pdf#page=16", "copia_de_diputados_90-92.pdf#page=547"})

    def test_each_number_of_a_row_with_several_finds_it(self):
        for number in ("01232/1990-S", "01341/1990-S", "01435/1990-S"):
            with self.subTest(number=number):
                [row] = bills_numbered(number)
                self.assertEqual(row[0], "01232/1990-S,01341/1990-S,01435/1990-S")

    def test_an_impossible_date_is_shown_as_printed(self):
        [row] = bills_numbered("00453/1990-D")
        self.assertEqual(row[1], "1210/1990")

    def test_an_index_neither_confirms_nor_rejects_numbers(self):
        bills.verify("00263/1990-CR")
        with self.assertRaises(ValueError):
            bills.verify("09999/1995-CR")


class SpijIndexTest(unittest.TestCase):
    def test_a_consolidated_text_covers_the_law_that_it_orders(self):
        rows = [line.split("\t") for line in ask("index").stdout.splitlines()]
        states = {row[2]: row[1] for row in rows}

        self.assertEqual(states["LEY Nº 27444"], "con texto")
        self.assertEqual(states["DECRETO LEGISLATIVO Nº 654"], "con texto")
        self.assertEqual(states["LEY N° 9024"], "derogada")

    def test_a_law_under_two_subjects_gives_one_row_with_its_number_and_title(self):
        links = [["H9", "Ley que modifica la Ley N° 100"], ["H9", "DECRETO LEY N° 19990, art. 3"], ["H1", "Volver"]]

        [row] = index.gather({"H1": links, "H2": links[:2]})

        self.assertEqual(row["norma"], "DECRETO LEY N° 19990")
        self.assertEqual(row["titulo"], "Ley que modifica la Ley N° 100")
        self.assertEqual(row["materias"], "H1 H2")
        self.assertEqual(index.law_of(row), ("ley", 19990))


if __name__ == "__main__":
    unittest.main()
