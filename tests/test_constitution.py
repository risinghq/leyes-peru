"""The Constitution: its printed editions, its reforms and the text in force on each date."""

import unittest

from laws.compilation import CONSTITUTION
from tests.support import LawTest, ask


class EditionTest(unittest.TestCase):
    def ask(self, *arguments):
        result = ask(*arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_a_whole_edition_includes_the_text_and_the_dispositions(self):
        edition = self.ask("edition", "2023-12-31")

        for section in ("Preámbulo", "Artículo 1\n", "Artículo 206\n", "Declaración"):
            self.assertIn(f"## {section}", edition)

    def test_it_compares_the_addition_of_the_senate_between_editions(self):
        difference = self.ask("compare", "102-A", "2023-12-31", "2026-05")

        self.assertIn("+++ 2026-05/102-A", difference)
        self.assertIn("atribuciones del", difference)
        self.assertIn("Senado", difference)

    def test_an_edition_shows_and_searches_an_article_without_history(self):
        article = self.ask("show", "1", "--edition", "2023-12-31")

        self.assertIn("La defensa de la persona humana", article)
        self.assertNotIn("Artículo 2", article)
        self.assertIn("1\tLa defensa", self.ask("search", "fin supremo", "--edition", "2023-12-31"))


class ReformTest(unittest.TestCase):
    def reform(self, key):
        result = ask("reform", key)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_the_reforms_of_an_article_come_from_the_appendix(self):
        self.assertIn("2020-09-15\tley-31042", ask("reforms", "--article", "34-A").stdout)

        reform = self.reform("ley-31042")
        self.assertIn("34-A, 39-A", reform)
        self.assertIn("confirma 31042", reform)

    def test_a_reform_links_its_articles_and_the_evidence_of_its_votes(self):
        reform = self.reform("ley-31988")

        for expected in (
            "Publication · 2024-03-20",
            "90-A · derogado · 2026-04-12",
            "102-B · incorporado · 2026-04-12",
            "List of names in PDF",
            "votaciones/31988-2024-03-06.csv",
            "favor 87, contra 30, abstencion 1",
            "favor 91, contra 30, abstencion 1",
            "Limachi Quispe",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, reform)

    def test_a_reform_outside_the_coverage_is_an_error(self):
        result = ask("reform", "ley-0")

        self.assertEqual(result.returncode, 1)
        self.assertIn("reform outside the coverage: ley-0", result.stderr)


class TextOnADateTest(LawTest):
    def on(self, unit, day):
        return self.text(CONSTITUTION, unit, day)

    def found(self, query, day):
        result = ask("search", query, "--date", day)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_the_recognition_of_the_afro_peruvian_people(self):
        self.assertNotIn("Pueblo Afroperuano", self.on("89", "2024-12-11"))
        self.assertIn("Pueblo Afroperuano", self.on("89", "2024-12-12"))
        self.assertIn("favor 109, contra 0, abstencion 1", ask("reform", "ley-32189").stdout)

    def test_the_powers_of_each_chamber_are_added_when_the_reform_starts(self):
        for article, chamber in (("102-A", "Senado"), ("102-B", "Cámara de Diputados")):
            with self.subTest(article=article):
                self.assertIn("added from 2026-04-12", self.on(article, "2026-04-11"))
                self.assertIn(chamber, self.on(article, "2026-04-12"))
                self.assertIn("\tincorporado", self.history(CONSTITUTION, article))

    def test_a_repealed_article_keeps_its_earlier_text(self):
        before, after = (self.on("90-A", day) for day in ("2026-04-11", "2026-04-12"))

        self.assertIn("no pueden ser reelegidos", before)
        self.assertIn("Derogado desde 2026-04-12", after)
        self.assertNotIn("no pueden ser reelegidos", after)
        self.assertIn("\tderogado", self.history(CONSTITUTION, "90-A"))

    def test_an_article_changes_on_the_day_the_reform_starts(self):
        self.assertIn("cámara única", self.on("90", "2026-04-11"))
        self.assertIn("Senado y la Cámara de Diputados", self.on("90", "2026-04-12"))

    def test_the_search_finds_only_the_text_in_force(self):
        for query, article, day_without, day_with in (
            ("aprobar las propuestas normativas", "102-B", "2026-04-11", "2026-04-12"),
            ("no pueden ser reelegidos", "90-A", "2026-04-12", "2026-04-11"),
            ("SENADO", "90", "2024-03-20", "2026-04-12"),
        ):
            with self.subTest(query=query):
                self.assertEqual(self.found(query, day_without), "")
                self.assertIn(f"{article}\t", self.found(query, day_with))

    def test_a_date_before_the_coverage_is_an_error(self):
        result = ask("show", "90", "--date", "1993-12-30")

        self.assertEqual(result.returncode, 1)
        self.assertIn("date before the coverage", result.stderr)

    def test_the_history_links_the_reform(self):
        history = self.history(CONSTITUTION, "90")

        self.assertIn("2026-04-12\tley-31988\t", history)
        self.assertIn("2272076-2", history)

    def test_the_history_links_a_reform_without_a_dated_text(self):
        history = self.history(CONSTITUTION, "206")

        self.assertIn("Edition\t2026-05", history)
        self.assertIn("2024-03-20\tley-31988", history)


if __name__ == "__main__":
    unittest.main()
