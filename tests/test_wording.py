"""Recognizing the same wording in two printings, and what surrounds a law in the gazette."""

import unittest

from laws import formulas, origins
from laws.wording import words

TITLE = "Ley que autoriza la compra de ovinos de pelo"
CLOSING = "Comuníquese al señor Presidente de la República para su promulgación. En Lima, a los dos días del mes de abril."


def normalized(text):
    return " ".join(words(text))


def is_formula(stretch):
    return formulas.is_formula(normalized(stretch), normalized(TITLE))


class WordsTest(unittest.TestCase):
    def test_an_abbreviation_before_its_number_is_the_whole_word(self):
        self.assertEqual(words("Art. 5, inc. b) y Arts. 7"), words("Artículo 5, inciso b) y Artículos 7"))

    def test_a_loose_syllable_is_not_an_abbreviation(self):
        self.assertEqual(words("el art ículo"), ["el", "art", "iculo"])


class FormulaTest(unittest.TestCase):
    def test_it_recognizes_what_surrounds_the_law_in_the_gazette(self):
        heading = (
            "LEY Nº 26944 EL PRESIDENTE DE LA REPÚBLICA POR CUANTO: El Congreso ha dado la Ley siguiente: "
            f"{TITLE} Artículo 1"
        )

        for stretch in (heading, CLOSING, "la compra de ovinos"):
            with self.subTest(stretch=stretch):
                self.assertTrue(is_formula(stretch))

    def test_it_recognizes_the_signatures_of_a_military_cabinet(self):
        heading = "EL PRESIDENTE DE LA REPÚBLICA POR CUANTO: El Gobierno Revolucionario ha dado el Decreto Ley siguiente:"
        ministers = "General de Brigada EP. JAVIER TANTALEAN VANINI, Ministro de Pesquería. " * 14
        closing = (
            "Dado en la Casa de Gobierno, en Lima, a dieciséis días del mes de noviembre. "
            f"{ministers} Por tanto: Mando se publique y cumpla."
        )

        self.assertTrue(is_formula(closing))
        self.assertTrue(is_formula(f"{heading} {TITLE}"))
        self.assertFalse(is_formula(f"{closing} Artículo 9.- Los ovinos se entregan en Lima."))

    def test_the_text_of_the_law_is_not_a_formula(self):
        for stretch in (
            f"{CLOSING} ANEXO Lista de bienes",
            "Los ovinos se entregan en Lima",
            "Por cuanto el Congreso ha dado la ley siguiente",
        ):
            with self.subTest(stretch=stretch):
                self.assertFalse(is_formula(stretch))

    def test_it_recognizes_a_piece_of_the_preamble_that_the_gazette_split(self):
        printed = (
            "EL PRESIDENTE DE LA REPÚBLICA POR CUANTO: el Congreso ha delegado en el Poder Ejecutivo la facultad de "
            f"legislar en materia de salud; Ha dado el Decreto Legislativo siguiente: {TITLE} "
            "Artículo 1 Los ovinos se entregan en Lima"
        )
        preamble, title = formulas.preamble_of(normalized(printed)), normalized(TITLE)
        last = "la facultad de legislar en materia de salud ha dado el decreto legislativo siguiente"

        for expected, stretches in (
            (True, ("ha delegado en el poder ejecutivo la facultad de legislar", last, f"{last} {title}")),
            (False, (
                "la facultad de legislar",
                f"{last} los ovinos se entregan en lima",
                "los ovinos se entregan en lima los dias de fiesta",
            )),
        ):  # fmt: skip
            for stretch in stretches:
                with self.subTest(stretch=stretch):
                    self.assertEqual(formulas.is_formula(stretch, title, preamble), expected)


class OriginTest(unittest.TestCase):
    """A consolidated text prints after each paragraph, in parentheses, the act that it comes from."""

    RULE = "La concesión es irrevocable."

    def without_origins(self, *lines):
        return [text for _, text in origins.remove(list(enumerate(lines, 1)))]

    def test_the_origin_is_not_a_paragraph_of_the_law(self):
        for origin in (
            "(Artículo 12, Decreto Legislativo Nº 109)",
            "(Art. 20, inc. a), Dec. Leg. Nº 708)",
            "(Primera Disposición Final, Dec. Leg. Nº 708)",
            "(Texto según el artículo 20 del Decreto Legislativo Nº 861)",
            "(Textos incorporados como párrafos finales del artículo 20 del Decreto Legislativo Nº 861, según la Ley Nº 30050).",
        ):
            with self.subTest(origin=origin):
                self.assertEqual(self.without_origins(self.RULE, origin), [self.RULE])

    def test_the_mark_of_the_origin_moves_to_the_previous_paragraph(self):
        self.assertEqual(
            self.without_origins(self.RULE, "", "(Artículo 12, Decreto Legislativo Nº 109) (*)"), [f"{self.RULE} (*)", ""]
        )

    def test_a_parenthesis_of_the_text_is_kept(self):
        for line in ("(3) meses de notificada la resolución.", "(Artículo 12 de la presente ley)"):
            with self.subTest(line=line):
                self.assertEqual(self.without_origins(line), [line])


if __name__ == "__main__":
    unittest.main()
