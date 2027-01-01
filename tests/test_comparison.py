"""The comparison of each law with its printed publication, and the checks on its corrections and decisions."""

import hashlib
import re
import unittest

from laws import comparison
from tests.support import WithCopy, ask

CRIMINAL = "pe-codigo-penal-dl-635"
JUDICIARY = "pe-ley-organica-poder-judicial-tuo-ds-017-93-jus"
MILITARY = "pe-codigo-penal-militar-policial-dleg-1094"
PLASTIC = "pe-ley-plastico-un-solo-uso-ley-30884"
DECISIONS = f"catalog/laws/{CRIMINAL}/comparison.json"


class DecisionTest(unittest.TestCase):
    def test_the_decision_on_a_whole_paragraph_wins_over_those_that_begin_the_same(self):
        short, long = "El monto del impuesto", "El monto del impuesto se paga cada mes"
        decisions = [
            {"unit": "24", "begins": text, "kind": "unpublished-erratum", "detail": text} for text in (short, long)
        ]

        found = comparison.decide(CRIMINAL, [("24", short), ("24", long)], decisions)

        self.assertEqual([decision["detail"] for decision in found], [short, long])


class WithBuild(WithCopy):
    def build(self):
        result = ask("build", root=self.copy)
        self.assertEqual(result.returncode, 0, result.stderr)

    def differences(self, law):
        return (self.copy / f"review/{law}-comparison.tsv").read_text(encoding="utf-8")

    def drop_corrections(self, law, dropped):
        file = f"catalog/laws/{law}/corrections.json"
        self.write(file, [correction for correction in self.read(file) if not dropped(correction)])

    def check_rejects(self, reason):
        result = ask("check", root=self.copy)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(reason, result.stderr)


class DifferenceTest(WithBuild):
    def test_what_the_corpus_lacks_appears_from_the_reference(self):
        self.drop_corrections(CRIMINAL, lambda correction: "5. La víctima tenga discapacidad" in correction["read_as"])

        self.build()

        self.assertIn("reference\tundecided\t\t5 la victima tenga discapacidad sea adulta mayor", self.differences(CRIMINAL))

    def test_the_text_that_a_reform_gave_is_compared_with_its_publication(self):
        file = f"catalog/laws/{MILITARY}/record.json"
        record = self.read(file)
        record["comparison"]["publications"].remove("elperuano-ley-32735")
        self.write(file, record)

        self.build()

        differences = self.differences(MILITARY)
        self.assertIn("65\tundecided\t\tSi el militar o el policía colabora con cualquier grupo armado", differences)
        self.assertNotIn("62\tundecided", differences)

    def test_the_way_to_print_a_number_is_not_a_difference(self):
        publication = self.copy / "sources/elperuano/ley-29325.txt"
        printed = publication.read_text(encoding="utf-8")
        typed = re.sub(r"(?<=\d)º", "o", printed).replace("Nº ", "No. ")
        publication.write_text(typed, encoding="utf-8")
        record = "sources/elperuano/ley-29325.json"
        self.write(record, self.read(record) | {"sha256": hashlib.sha256(typed.encode()).hexdigest()})

        self.build()

        self.assertNotEqual(typed, printed)
        self.assertNotIn("undecided", self.differences("pe-ley-fiscalizacion-ambiental-ley-29325"))

    def test_a_repeal_announced_with_other_numbering_stays_for_review(self):
        self.drop_corrections(JUDICIARY, lambda correction: correction["line"] == "H759647:3692")

        self.build()

        queue = (self.copy / f"review/{JUDICIARY}.tsv").read_text(encoding="utf-8")
        self.assertIn("223\tto-review\tH759647:3692\tmodificación anunciada sin su texto", queue)

    def test_the_formula_does_not_hide_an_undeclared_annex_that_precedes_it(self):
        file = f"catalog/laws/{PLASTIC}/record.json"
        record = self.read(file)
        del record["captures"][0]["annexes"]
        self.write(file, record)

        self.build()

        self.assertRegex(
            self.differences(PLASTIC),
            r"reference\tundecided\t\tanexo glosario de terminos .*comuniquese al señor presidente",
        )

    def test_the_heading_of_the_decree_does_not_hide_the_article_that_the_capture_omits(self):
        law = "pe-ley-ministerio-ambiente-dleg-1013"
        file = f"catalog/laws/{law}/record.json"
        complete = self.differences(law)
        record = self.read(file)
        record["captures"][0]["first_line"] = "Artículo 2.- Creación y naturaleza jurídica del Ministerio del Ambiente"
        record["articles"] -= 1
        self.write(file, record)

        self.build()

        self.assertRegex(complete, r"reference\tnot-of-the-law\t[^\t]+\t.*el presidente de la republica por cuanto")
        self.assertRegex(
            self.differences(law), r"reference\tundecided\t\t.*la presente ley crea el ministerio del ambiente"
        )


class RejectionTest(WithBuild):
    def test_a_verified_code_admits_no_undecided_differences(self):
        decisions = self.read(DECISIONS)
        for side, omitted in (("paragraph", decisions[0]), ("reference", decisions[-1])):
            with self.subTest(side=side):
                self.write(DECISIONS, [decision for decision in decisions if decision != omitted])
                ask("build", root=self.copy)

                self.check_rejects("keeps undecided differences")

    def test_a_file_that_the_program_would_not_read_is_rejected(self):
        own = self.copy / "catalog/laws" / JUDICIARY
        (own / "corrections.json").rename(own / "correccion.json")

        self.check_rejects(f"with an unknown name in catalog/laws: ['{JUDICIARY}/correccion.json']")

    def test_the_corrections_of_a_foreign_capture_are_rejected(self):
        file = f"catalog/laws/{JUDICIARY}/corrections.json"
        corrections = self.read(file)
        corrections[0]["line"] = "H75964:1"
        self.write(file, corrections)

        self.check_rejects(f"corrections of {JUDICIARY} to a capture that is not its own: ['H75964']")

    def test_a_misprint_that_the_line_no_longer_has_is_rejected(self):
        file = "catalog/laws/pe-ley-general-sociedades-ley-26887/corrections.json"
        corrections = self.read(file)
        misprint = next(correction for correction in corrections if correction.get("says") == "constituyenla")
        misprint["says"] = "constituyenlas"
        self.write(file, corrections)

        self.check_rejects("the line H777285:181 must say «constituyenlas» once and says it 0 times")

    def test_a_decision_without_its_difference_is_rejected(self):
        decisions = self.read(DECISIONS)
        decisions[0]["begins"] = "Texto que el código no contiene"
        self.write(DECISIONS, decisions)

        self.check_rejects("the decision does not match a single difference")

    def test_a_formula_admits_no_decision_by_hand(self):
        self.write(f"catalog/laws/{PLASTIC}/comparison.json", [
            {
                "unit": "reference",
                "begins": "comuniquese al señor presidente de la republica",
                "kind": "not-of-the-law",
                "detail": "Fórmula de promulgación.",
            }
        ])

        self.check_rejects(f"the decision does not match a single difference of {PLASTIC}")


if __name__ == "__main__":
    unittest.main()
