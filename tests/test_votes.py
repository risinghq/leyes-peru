"""The votes of the reforms, and the lists of names read from vote sheets and minutes."""

import csv
import shutil
import unittest
from pathlib import Path

from laws import vote_sheets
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
    def setUp(self):
        super().setUp()
        self.step = step_of("ley-31347", "APROBADO EN PRIMERA VOTACIÓN")
        self.list = self.copy / vote_sheets.path_of(self.step).relative_to(ROOT)
        self.original = self.list.read_text(encoding="utf-8")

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
        file = "catalog/bill-files/ley-31347.json"
        record = self.read(file)
        step = next(step for step in record["steps"] if step == self.step)
        detail = step["detail"]
        expected = step.pop("tally")
        # The tool reads the approvals with the names that the portal gives since 2021.
        step["state"] = "APROBADO 1ERA. VOTACIÓN"
        self.write(file, record)
        self.list.unlink()
        readings = self.folder / "readings"
        readings.mkdir()
        printed = READING.read_text(encoding="utf-8")

        counts = []
        for reading in (printed.replace("\t92\n", "\t93\n"), printed):
            (readings / READING.name).write_text(reading, encoding="utf-8")
            result = run_module("tools.read_tallies", readings, root=self.copy)
            self.assertEqual(result.returncode, 0, result.stderr)
            counts.append(next(s for s in self.read(file)["steps"] if s["state"] == step["state"]))

        self.assertEqual([count.get("tally") for count in counts], [None, expected])
        self.assertEqual(counts[1]["detail"], f"{detail} · 92 votos a favor, 0 en contra y 11 abstenciones")

    def test_a_list_that_does_not_add_up_to_its_count_is_rejected(self):
        self.list.write_text(self.original.replace(",abstain", ",in_favor", 1), encoding="utf-8")

        self.assertIn("the list does not add up to the count of ley-31347, 2021-07-14", self.rejection())

    def test_a_count_with_a_list_cannot_be_declared_without_one(self):
        file = "catalog/bill-files/ley-31347.json"
        record = self.read(file)
        for step in record["steps"]:
            if step == self.step:
                step["without_list"] = "La hoja solo imprime el total."
        self.write(file, record)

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

    def minutes(self, votes):
        return "\n".join(
            heading + ", ".join(name for name, vote in votes if vote == direction) + "."
            for direction, heading in self.HEADINGS.items()
            if any(vote == direction for _, vote in votes)
        )

    def test_the_minutes_give_the_list_only_if_they_name_every_voter(self):
        step = next(step for _, step in vote_sheets.steps_with_count() if vote_sheets.key_of(step) == "2002-05-23-7930ffba")
        file = self.copy / vote_sheets.path_of(step).relative_to(ROOT)
        # Two legislators share the surname Rengifo, so the minutes print their first names.
        votes = [(name.partition(",")[0] if "Rengifo" not in name else name, vote) for name, vote in vote_sheets.name_list(step)]
        expected = file.read_text(encoding="utf-8")
        texts = self.folder / "texts"
        texts.mkdir()
        file.unlink()

        written = []
        for named in (votes[1:], votes):
            (texts / f"{vote_sheets.document(step['source'])}.txt").write_text(self.minutes(named), encoding="utf-8")
            reading = run_module("tools.read_minutes", texts, "--write", root=self.copy)
            self.assertEqual(reading.returncode, 0, reading.stderr)
            written.append(file.read_text(encoding="utf-8") if file.exists() else None)

        self.assertEqual(written, [None, expected])


if __name__ == "__main__":
    unittest.main()
