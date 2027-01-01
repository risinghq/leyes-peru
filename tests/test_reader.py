"""The reader on short texts written for each case."""

import unittest

from laws.reader import Reader


def read(*lines):
    reader = Reader("1995-01-07", "ley-1", {}, acts={})
    return reader.read([(f"H1:{number}", text) for number, text in enumerate(lines, 1)])


class TextWithoutUnitTest(unittest.TestCase):
    def test_a_paragraph_without_an_ordinal_under_provisions_is_not_lost(self):
        law = read(
            "Artículo 1.- Créase el registro de ferias.",
            "DISPOSICIONES TRANSITORIAS",
            "El Ministerio elaborará el proyecto de Reglamento en sesenta días.",
        )

        self.assertEqual([unit.id for unit in law.units], ["1", "transitorias"])
        self.assertEqual([paragraph.text for paragraph in law.units[1].paragraphs], [
            "El Ministerio elaborará el proyecto de Reglamento en sesenta días.",
        ])
        self.assertEqual(law.issues, [])

    def test_a_text_before_the_first_unit_stays_for_review(self):
        law = read("La ley tendrá el siguiente texto:", "Artículo 1.- Créase el registro de ferias.")

        self.assertEqual(
            [(issue.line, issue.reason) for issue in law.issues],
            [("H1:1", "texto fuera de toda unidad")],
        )


class CrossReferenceTest(unittest.TestCase):
    def test_the_provision_after_a_list_is_not_one_of_its_lines(self):
        law = read(
            "DISPOSICIONES FINALES",
            "QUINTA.- Los fondos se incorporan al presupuesto.",
            "CONCORDANCIAS:      D.S. Nº 008-2006-EF",
            "D.S. Nº 017-2006-EF",
            "SEXTA.- El presupuesto suma 1 566 165 soles.",
        )

        self.assertEqual([unit.id for unit in law.units], ["finales-quinta", "finales-sexta"])

    def test_the_item_with_a_capital_letter_after_a_list_is_not_one_of_its_lines(self):
        item = "B. El patrimonio suplementario suma el nivel 2 y el nivel 3."
        law = read(
            "Artículo 1.- El patrimonio se determina así:",
            "CONCORDANCIAS:      R. SBS Nº 4727-2009, Art. 20",
            item,
        )

        self.assertEqual(law.units[0].paragraphs[-1].text, item)

    def test_the_abbreviated_citation_of_an_old_code_stays_in_the_list(self):
        law = read(
            "Artículo 1.- El comercio es libre.",
            "CONCORDANCIAS:      C.C. Art. 9",
            "Const. Art. 2 inc. 14",
            "Reg. Mercantil, Art. 30",
            "Artículo 2.- El comerciante lleva libros.",
        )

        self.assertEqual([paragraph.text for paragraph in law.units[0].paragraphs], ["El comercio es libre."])
        self.assertEqual(law.issues, [])


class AddedBlockTest(unittest.TestCase):
    ADDITION = "(*) Título incorporado por el Artículo 2 de la Ley Nº 27000, publicada el 05-12-1998, cuyo texto es el siguiente:"

    def issues_of(self, closing):
        law = read(
            "TÍTULO I",
            "Artículo 1.- Créase el registro de ferias.",
            self.ADDITION,
            "“TÍTULO II",
            "Artículo 2.- El registro es público.",
            f"Artículo 3.- La sanción es la multa.{closing}",
            "DISPOSICIONES FINALES",
            "PRIMERA.- El Ministerio reglamenta la ley.",
        )
        return [issue.reason for issue in law.issues]

    def test_a_block_without_a_closing_quotation_mark_stays_for_review(self):
        self.assertIn("bloque incorporado sin comillas de cierre", self.issues_of(""))

    def test_a_closed_block_leaves_nothing_for_review(self):
        self.assertEqual(self.issues_of("”"), [])


class RepealedBlockTest(unittest.TestCase):
    def test_the_articles_that_the_repeal_spares_stay_in_force(self):
        reader = Reader("1995-01-07", "ley-1", {}, acts={"ley-27000": {"title": "Ley 27000"}})
        lines = (
            "TÍTULO I",
            "DEL REGISTRO",
            "(*) TÍTULO I, derogado por el Artículo 2 de la Ley Nº 27000, publicada el 05-12-1998,excepto los artículos 2 y 3.",
            "Artículo 1.- Créase el registro de ferias.",
            "Artículo 2.- El registro es público.",
            "Artículo 3.- El registro es gratuito.",
        )

        law = reader.read([(f"H1:{number}", text) for number, text in enumerate(lines, 1)])

        ends = {unit.id: unit.paragraphs[0].end for unit in law.units}
        self.assertEqual(ends, {"titulo-i": "1998-12-06", "1": "1998-12-06", "2": None, "3": None})


class ArticleLabelTest(unittest.TestCase):
    def test_the_dash_of_old_prints_separates_the_label_from_the_text(self):
        law = read("ARTICULO 1º—Créase el registro de ferias.", "Artículo 2o.—El Ministerio lo reglamenta.")

        self.assertEqual(
            [(unit.id, unit.paragraphs[0].text) for unit in law.units],
            [("1", "Créase el registro de ferias."), ("2", "El Ministerio lo reglamenta.")],
        )

    def test_it_recognizes_each_form_of_the_label(self):
        for lines, units in (
            (("Artículo 1.- Créase el registro de ferias.", "Artículo Adicional.- El registro es público."), ["1", "adicional"]),
            (("ARTICULO UNICO:—Créase el registro de ferias.",), ["unico"]),
            (("Art. 1.- Créase el registro de ferias.", "Art. 5 del Código Civil, en lo que corresponda."), ["1"]),
        ):
            with self.subTest(lines=lines):
                self.assertEqual([unit.id for unit in read(*lines).units], units)


if __name__ == "__main__":
    unittest.main()
