"""The questions of the command line about laws, compilations, bill files and the registers of bills."""

import unittest

from tests.support import LawTest, ask


class LawCommandTest(LawTest):
    def test_a_quoted_article_stays_in_the_article_that_quotes_it(self):
        law = "pe-ley-publicacion-normativa-municipal-ley-31649"

        self.assertIn("Artículo 9-A.- Publicación de normativa municipal", self.text(law, "unico", "2024-01-01"))
        self.assertEqual(ask("show", "9-A", "--law", law, "--date", "2024-01-01").returncode, 1)

    def test_it_reads_an_article_with_its_letter_apart_from_its_number(self):
        law = "pe-reglamento-unificado-sistema-nacional-pensiones-ds-354-2020-ef"

        self.assertIn("added from 2021-10-17", self.text(law, "115-A", "2021-10-16"))
        self.assertIn("sesenta y cinco (65) años de edad", self.text(law, "115-A", "2021-10-17"))

    def test_law_32153_renumbers_the_annexes_of_the_claim(self):
        law = "pe-codigo-procesal-constitucional-ley-31307"
        before, after = (self.text(law, "101", day) for day in ("2024-11-05", "2024-11-06"))

        self.assertEqual(before.count("A la demanda se acompañan"), 1)
        self.assertIn("\n2) certificación de las firmas", before)
        self.assertIn("\n4) certificación de las firmas", after)

    def test_each_part_changes_on_its_own_day(self):
        for law, unit, day, present, absent in (
            ("pe-codigo-consumidor-ley-29571", "36", "2011-03-30", None, "grasas trans"),
            ("pe-codigo-consumidor-ley-29571", "36", "2011-03-31", "grasas trans", None),
            ("pe-ley-inspeccion-trabajo-ley-28806", "11", "2020-05-10", "Las funciones de orientación", None),
            ("pe-ley-inspeccion-trabajo-ley-28806", "11", "2020-05-11", "podrán proseguirse", "Las funciones de orientación"),
            ("pe-ley-inspeccion-trabajo-ley-28806", "11", "2021-07-05", "pueden proseguirse", None),
            ("pe-codigo-consumidor-ley-29571", "106", None, "106.2 Procedimiento de", "g. Procedimiento de liquidación"),
        ):
            self.check_texts(law, [(unit, day, present, absent)])

    def test_a_new_table_replaces_the_whole_earlier_one(self):
        law = "pe-reglamento-compensaciones-servicio-civil-ds-138-2014-ef"
        before, after = (self.text(law, "8", day) for day in ("2015-12-27", "2015-12-28"))

        self.assertIn("Programa / Proyecto", before)
        self.assertNotIn("Programa / Proyecto", after)
        self.assertEqual(after.count("Más de 20 Servidores"), 1)

    def test_a_temporary_text_gives_notice_when_it_expires(self):
        law, unit = "pe-reglamento-inspeccion-trabajo-ds-019-2006-tr", "finales-y-transitorias-novena"

        self.assertNotIn("expired", self.notices(law, unit, "2023-05-25"))
        self.assertIn("expired since 2023-05-26 by decreto-supremo-010-2020-tr", self.notices(law, unit, "2023-05-26"))

    def test_the_tax_code_does_not_print_the_marks_of_its_footnotes(self):
        text = self.text("pe-codigo-tributario-dl-816", "18", "2014-01-01")

        self.assertIn("*RESPONSABLES SOLIDARIOS*", text)
        self.assertNotRegex(text, r"(?m)^\(\d+\)")
        self.assertNotIn("publicado el 5 de febrero de 2004", text)


class AskTest(unittest.TestCase):
    def ask(self, *arguments):
        result = ask(*arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout


class CatalogueCommandTest(AskTest):
    def test_it_searches_the_compilation_of_the_civil_code(self):
        found = self.ask("compilation", "pe-codigo-civil-dl-295", "--search", "propiedad")

        self.assertIn("idNorma=60", found)
        self.assertIn("pe-codigo-civil-dl-295\t", found)

    def test_the_review_shows_the_resolution_of_each_annotation(self):
        review = self.ask("review", "pe-codigo-penal-dl-635")

        self.assertIn("cambia la mención del Capítulo Único a Capítulo I", review)
        self.assertIn("La Ley 29499 remite el inicio a calendarios", review)
        self.assertNotIn("anotación sin forma reconocida", review)
        self.assertNotIn("entrada en vigor sin fecha calculable", review)


class BillCommandTest(AskTest):
    def test_the_register_gives_the_outcome_and_the_page_of_a_bill(self):
        bill = self.ask("bills", "02280/2021-CR", "--period", "2021")

        self.assertIn("2022-06-06\tPublicada en el Diario Oficial El Peruano", bill)
        self.assertIn("/expediente/2021/2280", bill)

    def test_it_filters_the_register_by_state(self):
        rows = self.ask("bills", "--period", "2021", "--state", "Al Archivo").splitlines()

        self.assertEqual({row.split("\t")[2] for row in rows}, {"Al Archivo"})

    def test_the_search_ignores_accents(self):
        with_accents, without = (
            self.ask("bills", query, "--period", "2021") for query in ("remuneración mínima", "REMUNERACION MINIMA")
        )

        self.assertIn("REMUNERACIÓN MÍNIMA", without)
        self.assertEqual(with_accents, without)

    def test_a_bill_file_of_the_previous_congress(self):
        bill_file = self.ask("bill-file", "ley-31333")

        for expected in (
            "/visbusqptramdoc1621/04912",
            "Joined bills · 04833/2019-CR",
            "pe-codigo-penal-dl-635 · 121, 122",
            "AV0491220210709.pdf",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, bill_file)

    def test_a_bill_file_lists_every_joined_bill_with_its_proponent(self):
        for law, numbers in (
            ("ley-29263", ("00728/2006-CR", "01625/2007-CR", "02547/2007-PE")),
            ("ley-30997", ("01866/2017-CR", "03641/2018-CR", "04189/2018-PE", "04468/2018-CR")),
            ("ley-31146", ("05556/2020-CR", "02949/2017-PE", "04415/2018-PE", "05557/2020-CR")),
        ):
            bill_file = self.ask("bill-file", law)
            for number in numbers:
                with self.subTest(law=law, number=number):
                    self.assertIn(number, bill_file)


if __name__ == "__main__":
    unittest.main()
