"""The votes of the reforms, and the lists of names read from vote sheets and minutes."""

import csv
import json
import shutil
import unittest
from pathlib import Path

from laws import bill_files, vote_sheets
from tests.support import ROOT, WithCopy, ask, run_module

ROUND = "votes/31988-2023-06-08"

# The reading by tesseract of page 2 of the sheet that approved Ley 31347.
READING = ROOT / "tests" / "readings" / "d33bffaab05f-2.tsv"


class WithChecks(WithCopy):
    def rejection(self):
        result = ask("check", root=self.copy)
        self.assertEqual(result.returncode, 1)
        return result.stderr


class ReformVoteTest(WithChecks):
    def test_a_statement_by_surname_replaces_the_vote_of_the_list(self):
        record = self.read(f"{ROUND}.json")
        record["statements"]["in_favor"].append("Persona Ausente")
        record["statements"]["against"].append("Aguinaga Recuenco")
        self.write(f"{ROUND}.json", record)

        result = ask("check", root=self.copy)

        self.assertEqual(result.returncode, 0, result.stderr)

    def record_incomplete_list(self, **announced):
        record = self.read(f"{ROUND}.json")
        record["result"] = "approved"
        record["roll_call"]["difference"] = "A la lista le falta un voto a favor."
        record["tallies"].append({"scope": "Resultado final", "source": record["source"]} | announced)
        self.write(f"{ROUND}.json", record)

    def test_the_ruling_count_decides_and_the_incomplete_list_is_kept(self):
        self.record_incomplete_list(in_favor=87, against=35, abstain=2, prevails=True)

        check = ask("check", root=self.copy)
        vote = ask("vote", Path(ROUND).name, root=self.copy)

        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertIn("Resultado final · in favor 87, against 35, abstain 2 · prevails over the incomplete list", vote.stdout)
        self.assertRegex(vote.stdout, "Transcribed list of names .* in favor 84, against 32, abstain 3\n")

    def test_a_count_that_contradicts_the_list_cannot_rule(self):
        self.record_incomplete_list(in_favor=90, against=30, abstain=4, prevails=True)

        self.assertIn(
            "does not complete the list of names and its statements: 31988-2023-06-08", self.rejection()
        )

    def reject_a_round_of_2026(self, **chamber):
        new = ROUND.replace("2023-06-08", "2026-08-01")
        self.write(f"{new}.json", self.read(f"{ROUND}.json") | {"date": "2026-08-01"} | chamber)
        shutil.copy(self.copy / f"{ROUND}.csv", self.copy / f"{new}.csv")

        return self.rejection()

    def test_a_round_of_the_congress_of_two_chambers_names_its_own(self):
        self.assertIn("chamber missing or wrong for the date in the vote 31988-2026-08-01", self.reject_a_round_of_2026())

    def test_a_round_of_the_senate_needs_the_votes_of_its_chamber(self):
        self.assertRegex(self.reject_a_round_of_2026(chamber="S"), "31988-2026-08-01, [0-9]+ of 41 required")


def step_of(law, state):
    return next(step for law_of_step, step in vote_sheets.steps_with_count() if (law_of_step, step["state"]) == (law, state))


def voters(file):
    with file.open(encoding="utf-8", newline="") as stream:
        return {row["name"]: row["vote"] for row in csv.DictReader(stream)}


class VoteSheetTest(WithChecks):
    FILE = "catalog/bill-files/ley-31347.json"

    def setUp(self):
        super().setUp()
        self.step = step_of("ley-31347", "APROBADO EN PRIMERA VOTACIÓN")
        self.list = self.copy / vote_sheets.path_of(self.step).relative_to(ROOT)
        self.original = self.list.read_text(encoding="utf-8")

    def current_step(self):
        steps = self.read(self.FILE)["steps"]
        return next(s for s in steps if (s["date"], s["state"]) == (self.step["date"], self.step["state"]))

    def change_step(self, **fields):
        """Write the step of the vote with other fields. A field that is None is left out."""
        changed = {key: value for key, value in (self.step | fields).items() if value is not None}
        record = self.read(self.FILE)
        current = self.current_step()
        record["steps"] = [changed if step == current else step for step in record["steps"]]
        self.write(self.FILE, record)

    def forget_the_count(self, **fields):
        """Leave the vote as nobody had read its sheet, and return an empty folder for the readings."""
        self.change_step(tally=None, **fields)
        self.list.unlink(missing_ok=True)
        readings = self.folder / "readings"
        readings.mkdir(exist_ok=True)
        return readings

    def test_a_count_without_a_list_or_a_reason_is_rejected_until_its_sheet_is_read(self):
        self.list.unlink()
        self.assertIn("counts without a list of names or a reason: ['ley-31347, 2021-07-14']", self.rejection())

        readings = self.folder / "readings"
        readings.mkdir()
        shutil.copy(READING, readings)
        result = run_module("tools.read_sheets", self.folder / "drafts", readings, root=self.copy)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.list.read_text(encoding="utf-8"), self.original)

    def test_a_printed_total_is_only_taken_if_its_names_give_the_same_one(self):
        readings = self.forget_the_count()
        printed = READING.read_text(encoding="utf-8")

        counts = []
        for reading in (printed.replace("\t92\n", "\t93\n"), printed):
            (readings / READING.name).write_text(reading, encoding="utf-8")
            result = run_module("tools.read_tallies", readings, root=self.copy)
            self.assertEqual(result.returncode, 0, result.stderr)
            counts.append(self.current_step())

        self.assertEqual([count.get("tally") for count in counts], [None, self.step["tally"]])
        self.assertEqual(
            counts[1]["detail"], f'{self.step["detail"]} · 92 votos a favor, 0 en contra y 11 abstenciones'
        )

    def test_the_candidate_sheet_that_gives_the_count_becomes_the_source(self):
        sheet = self.step["source"].partition("#")[0]
        readings = self.forget_the_count(source="https://example.org/follow-up")
        shutil.copy(READING, readings)
        candidates = self.folder / "candidates.json"
        candidates.write_text(json.dumps({f'ley-31347 {self.step["date"]}': [sheet]}), encoding="utf-8")

        result = run_module("tools.read_tallies", readings, "--candidates", candidates, root=self.copy)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.current_step()["tally"], self.step["tally"])
        self.assertEqual(self.current_step()["source"], f"{sheet}#page=2")

    def test_a_count_read_by_eye_or_a_reason_settles_an_approval_once(self):
        self.forget_the_count()
        read = self.folder / "read.tsv"
        line = "\t".join(("ley-31347", self.step["date"], self.step["state"], ""))

        read.write_text(f"{line}\tLa hoja es ilegible.\n", encoding="utf-8")
        explained = run_module("tools.record_counts", read, root=self.copy)
        reason = self.current_step().get("without_tally")
        read.write_text(f"{line}\t92 0 11\n", encoding="utf-8")
        repeated = run_module("tools.record_counts", read, root=self.copy)

        self.assertEqual((explained.returncode, reason), (0, "La hoja es ilegible."), explained.stderr)
        self.assertIn("0 approvals wait for ley-31347", repeated.stderr)
        self.assertNotIn("tally", self.current_step())

        self.forget_the_count()
        counted = run_module("tools.record_counts", read, root=self.copy)

        self.assertEqual(counted.returncode, 0, counted.stderr)
        self.assertEqual(self.current_step()["tally"], self.step["tally"])

    def test_a_reason_settles_a_count_that_waits_for_its_names(self):
        self.list.unlink()
        read = self.folder / "read.tsv"
        line = "\t".join(("ley-31347", self.step["date"], self.step["state"], ""))

        outcomes = []
        for content in ("92 0 11", "La hoja solo imprime el total."):
            read.write_text(f"{line}\t{content}\n", encoding="utf-8")
            outcomes.append(run_module("tools.record_counts", read, root=self.copy))

        self.assertIn("the count is already recorded in ley-31347", outcomes[0].stderr)
        self.assertEqual(outcomes[1].returncode, 0, outcomes[1].stderr)
        self.assertEqual(self.current_step(), self.step | {"without_list": "La hoja solo imprime el total."})

    def test_the_detail_chooses_between_two_approvals_of_a_day_with_the_same_state(self):
        self.forget_the_count()
        record = self.read(self.FILE)
        record["steps"].append(self.current_step() | {"detail": "Artículo 2."})
        self.write(self.FILE, record)
        read = self.folder / "read.tsv"

        outcomes = []
        for state in (self.step["state"], f'{self.step["state"]} | Artículo 2.'):
            read.write_text(f'ley-31347\t{self.step["date"]}\t{state}\t\tLa hoja es ilegible.\n', encoding="utf-8")
            outcomes.append(run_module("tools.record_counts", read, root=self.copy))

        self.assertIn("2 approvals wait for ley-31347", outcomes[0].stderr)
        self.assertEqual(outcomes[1].returncode, 0, outcomes[1].stderr)
        self.assertEqual(self.read(self.FILE)["steps"][-1]["without_tally"], "La hoja es ilegible.")
        self.assertNotIn("without_tally", self.current_step())

    def test_a_reason_for_a_missing_count_is_rejected_beside_a_count(self):
        self.change_step(without_tally="La hoja es ilegible.")

        self.assertIn("reason for a missing count out of place in ley-31347, 2021-07-14", self.rejection())

    def test_a_list_that_does_not_add_up_to_its_count_is_rejected(self):
        self.list.write_text(self.original.replace(",abstain", ",in_favor", 1), encoding="utf-8")

        self.assertIn("the list does not add up to the count of ley-31347, 2021-07-14", self.rejection())

    def test_a_count_with_a_list_cannot_be_declared_without_one(self):
        self.change_step(without_list="La hoja solo imprime el total.")

        self.assertIn("list of a count that is declared without a list in ley-31347, 2021-07-14", self.rejection())

    def test_a_reading_by_hand_is_only_written_if_it_adds_up_to_the_count(self):
        votes = voters(self.list)
        lines = [
            f"{self.list.stem} {direction}: "
            + ", ".join(name.replace(",", "") for name, vote in votes.items() if vote == direction)
            + "\n"
            for direction in ("in_favor", "abstain")
        ]
        reading = self.folder / "reading.txt"
        self.list.unlink()

        reading.write_text(lines[0], encoding="utf-8")
        incomplete = run_module("tools.annotate_sheets", reading, root=self.copy)
        was_written = self.list.exists()
        reading.write_text("".join(lines), encoding="utf-8")
        complete = run_module("tools.annotate_sheets", reading, root=self.copy)

        self.assertEqual((incomplete.returncode, was_written), (1, False), incomplete.stdout)
        self.assertEqual(complete.returncode, 0, complete.stdout + complete.stderr)
        self.assertEqual(voters(self.list), votes)


class MinutesTest(WithCopy):
    HEADINGS = {
        "in_favor": "Señores congresistas que votaron a favor: ",
        "against": "Señores congresistas que votaron en contra: ",
        "abstain": "Señores congresistas que se abstuvieron: ",
    }

    def minutes(self, bill, votes):
        return f"Votación del Proyecto de Ley N.° {bill}\n" + "\n".join(
            heading + ", ".join(name for name, vote in votes if vote == direction) + "."
            for direction, heading in self.HEADINGS.items()
            if any(vote == direction for _, vote in votes)
        )

    def setUp(self):
        super().setUp()
        law, self.step = next(
            (law, step) for law, step in vote_sheets.steps_with_count() if vote_sheets.key_of(step) == "2002-05-23-7930ffba"
        )
        self.bill = bill_files.catalog()[law]["bill"].partition("/")[0].lstrip("0")
        # Two legislators share the surname Rengifo, so the minutes print their first names.
        self.votes = [
            (name.partition(",")[0] if "Rengifo" not in name else name, vote) for name, vote in vote_sheets.name_list(self.step)
        ]
        self.list = self.copy / vote_sheets.path_of(self.step).relative_to(ROOT)
        self.expected = self.list.read_text(encoding="utf-8")
        self.list.unlink()

    def list_from(self, minutes):
        texts = self.folder / "texts"
        texts.mkdir(exist_ok=True)
        (texts / f"{vote_sheets.document(self.step['source'])}.txt").write_text(minutes, encoding="utf-8")
        reading = run_module("tools.read_minutes", texts, "--write", root=self.copy)
        self.assertEqual(reading.returncode, 0, reading.stderr)
        return self.list.read_text(encoding="utf-8") if self.list.exists() else None

    def test_the_minutes_give_the_list_only_if_they_name_the_bill_and_every_voter(self):
        self.assertIsNone(self.list_from(self.minutes(self.bill, self.votes[1:])))
        self.assertIsNone(self.list_from(self.minutes("99999", self.votes)))
        self.assertEqual(self.list_from(self.minutes(self.bill, self.votes)), self.expected)

    def test_the_list_survives_a_text_without_full_stops_or_without_some_spaces(self):
        minutes = self.minutes(self.bill, self.votes)
        without_stops = minutes.replace(".\nSeñores", "\nSeñores")
        without_spaces = minutes.replace(", ", ",")
        for heading in self.HEADINGS.values():
            without_spaces = without_spaces.replace(heading, heading.replace(" ", ""))

        for text in (without_stops, without_spaces):
            with self.subTest(text[:200]):
                self.assertNotEqual(text, minutes)
                self.assertEqual(self.list_from(text), self.expected)
                self.list.unlink()


if __name__ == "__main__":
    unittest.main()
