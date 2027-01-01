"""The review that looks for start and end clauses that the records do not answer."""

import unittest
from unittest import mock

from tools import review_dates


class StartTest(unittest.TestCase):
    def test_the_day_after_the_publication_of_the_law_is_not_a_clue(self):
        self.assertEqual(review_dates.starts("La presente Ley entra en vigencia al día siguiente de su publicación."), [])

    def test_a_law_that_waits_for_another_act_or_has_exceptions_is_a_clue(self):
        for clause in (
            "La presente ley entra en vigor al día siguiente de la publicación de su reglamento",
            "La presente ley entra en vigencia al día siguiente de su publicación, con excepción del artículo 7",
            "La presente ley entra en vigencia a los sesenta días calendario contados a partir del día siguiente de su publicación",
        ):
            with self.subTest(clause=clause):
                self.assertEqual(review_dates.starts(clause), [clause])

    def test_a_law_suspended_since_its_first_day_already_has_an_answer(self):
        record = {"desde": "2025-08-16"}

        self.assertTrue(review_dates.awaits_its_start(record, [{"desde": "2025-08-16", "indefinida": True}]))
        self.assertFalse(review_dates.awaits_its_start(record, [{"desde": "2025-08-16", "vencimiento": True}]))
        self.assertFalse(review_dates.awaits_its_start(record, [{"desde": "2026-01-01"}]))


class MismatchTest(unittest.TestCase):
    RECORDS = {
        "pe-ley-conciliacion-ley-26872": {"desde": "1998-01-12"},
        "pe-codigo-procesal-civil-dl-768": {"desde": "1993-07-28"},
        "pe-ley-posterior-ley-99999": {"desde": "2030-01-01", "comienzos": [{"desde": "2030-06-01"}]},
    }

    def mismatches(self, *changes):
        with mock.patch.object(review_dates.compilation, "instruments", return_value=self.RECORDS):
            return list(review_dates.mismatches({"ley-26872": set(changes)}))

    def test_a_law_does_not_change_another_before_it_is_in_force(self):
        found = self.mismatches(("pe-codigo-procesal-civil-dl-768", "1997-11-14"))

        self.assertEqual(
            found, [("pe-ley-conciliacion-ley-26872", "1998-01-12", "pe-codigo-procesal-civil-dl-768", "1997-11-14")]
        )

    def test_a_change_that_starts_with_either_law_is_right(self):
        changes = (("pe-codigo-procesal-civil-dl-768", "1998-01-12"), ("pe-ley-posterior-ley-99999", "2030-06-01"))

        self.assertEqual(self.mismatches(*changes), [])


class IgnoredClauseTest(unittest.TestCase):
    """Decreto Legislativo 122 came out on 15 June 1981 and says that it is in force on the following day."""

    DRUGS = "pe-ley-represion-trafico-drogas-dl-22095"

    def ignored(self, day, acts):
        with mock.patch.object(review_dates.compilation, "acts", return_value=acts):
            return list(review_dates.ignored_clauses({"decreto-legislativo-122": {(self.DRUGS, day)}}))

    def test_the_term_of_the_constitution_does_not_apply_if_the_act_sets_its_start(self):
        found = self.ignored("1981-07-01", {})

        self.assertEqual(found, [("decreto-legislativo-122", "1981-06-16", self.DRUGS, "1981-07-01")])

    def test_the_day_that_the_act_orders_and_a_registered_day_are_right(self):
        registered = {"decreto-legislativo-122": {"vigencia": {"desde": "1981-07-01"}}}

        self.assertEqual(self.ignored("1981-06-16", {}), [])
        self.assertEqual(self.ignored("1981-07-01", registered), [])


if __name__ == "__main__":
    unittest.main()
