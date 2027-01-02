"""Give each approval its count of votes, read from the sheet that the bill file cites.

A count is only written when the total that the sheet prints equals its names one by one, the sheet names a bill of the
law and the date of the step, and no other vote of the same PDF meets those conditions. The other approvals are listed
with the reason, to read their sheet by eye.

Usage: python -m tools.read_tallies READINGS

READINGS is the folder that `tools.recognize_sheets` wrote.
"""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

from laws import bill_files, legislators, vote_sheets
from laws.corpus import plain, save_records
from laws.votes import DIRECTIONS
from tools import sheet_reading

APPROVALS = {"APROBADO", "APROBADO 1ERA. VOTACIÓN"}
# Votes that share the PDF and the date with the vote on the text. The step names the one that it records.
PROCEDURE = re.compile(r"cuestion previa|cuestion de orden|reconsideracion|exoneracion|admision|ampliacion de agenda")
DATE = re.compile(r"fecha\W+(\d{1,2})/(\d{1,2})/(\d{4})")
# The OCR garbles the signs of each label ("SI4++", "SIH++", "ADST-"), not the number that follows it. "SinRes" is another.
TOTALS = {
    "in_favor": re.compile(r"^S(?!in)\S*\s+(\d+)\b", re.IGNORECASE),
    "against": re.compile(r"^N[O0][^\w\s]*(?:\s*[^\w\s]+)*\s*(\d+|[Oo])(?!\w)", re.IGNORECASE),
    "abstain": re.compile(r"^A[bd]s\w*\W*\s(\d+|[Oo])(?!\w)", re.IGNORECASE),
}


class Sheet(NamedTuple):
    subject: str
    date: str | None
    printed: dict
    counted: dict

    def doubts(self, step, bills):
        """Why this sheet cannot be taken for the vote of the step."""
        if self.date != step["date"]:
            yield f"its date is {self.date}"
        if procedure(self.subject) != procedure(step.get("detail", "")):
            yield f"it votes on {procedure(self.subject) or 'the text'}"
        if not bills & set(re.findall(r"\d+", self.subject)):
            yield "it names no bill of the law"
        if self.printed != self.counted:
            yield f"it prints {self.printed} and its names give {self.counted}"
        elif self.counted["in_favor"] <= self.counted["against"]:
            yield "it does not approve"


def procedure(text):
    found = PROCEDURE.search(plain(text))
    return found and found[0]


def date_of(text):
    if found := DATE.search(text):
        day, month, year = found.groups()
        return f"{year}-{int(month):02}-{int(day):02}"
    return None


def totals(lines):
    """The totals of the sheet, that open the lines after the table."""
    found = {}
    for direction, pattern in TOTALS.items():
        if match := next(filter(None, map(pattern.match, lines)), None):
            found[direction] = int(match[1].replace("O", "0").replace("o", "0"))
    return found


def read_sheet(path):
    """The vote that a page records, or None if the page is not a vote sheet."""
    with path.open(encoding="utf-8", newline="") as stream:
        rows = sheet_reading.read(stream)
        stream.seek(0)
        lines = [" ".join(word.text for word in line) for line in sheet_reading.lines_of(stream)]
    if not rows:
        return None

    first_name = plain(rows[0].name.split(",")[0])
    table = next((i for i, line in enumerate(lines) if first_name in plain(line)), len(lines))
    footer = next((i for i, line in enumerate(lines) if sheet_reading.FOOTER.search(line)), len(lines))
    heading = plain(" ".join(lines[:table]))
    counted = Counter(row.vote for row in rows)
    return Sheet(heading, date_of(heading), totals(lines[footer:]), {vote: counted[vote] for vote in DIRECTIONS})


def numbers(record):
    """The numbers of the bills as the sheets print them, with and without zeros on the left."""
    found = {bill.partition("/")[0] for bill in bill_files.bills_of(record)}
    return found | {number.lstrip("0") for number in found}


def choose(step, record, folder):
    """The count of a step, or None and the reason why it cannot be read."""
    pages = sorted(folder.glob(f'{vote_sheets.document(step["source"])}-*.tsv'))
    if not pages:
        return None, "without a reading"

    sheets = [(path.stem, sheet) for path in pages if (sheet := read_sheet(path))]
    doubts = {page: list(sheet.doubts(step, numbers(record))) for page, sheet in sheets}
    accepted = [sheet.counted for page, sheet in sheets if not doubts[page]]
    if len(accepted) == 1:
        return accepted[0], None
    if accepted:
        return None, f"{len(accepted)} votes of the same day name its bills"
    return None, "; ".join(f"{page}: {', '.join(found)}" for page, found in doubts.items()) or "no page is a vote sheet"


def with_tally(step, tally):
    count = f'{tally["in_favor"]} votos a favor, {tally["against"]} en contra y {tally["abstain"]} abstenciones'
    return step | {"detail": " · ".join(filter(None, (step.get("detail"), count))), "tally": tally}


def waits(step):
    return step["state"] in APPROVALS and "tally" not in step and step["date"] >= legislators.FIRST_DATE


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("readings", type=Path)
    folder = parser.parse_args().readings

    changed, written = {}, 0
    for law, record in bill_files.catalog().items():
        steps = list(record.get("steps", ()))
        for position, step in enumerate(steps):
            if not waits(step) or "source" not in step:
                continue
            tally, reason = choose(step, record, folder)
            if tally:
                steps[position] = with_tally(step, tally)
                changed[law] = record | {"steps": steps}
                written += 1
            elif reason != "without a reading":
                print(f'{law}\t{step["date"]}\t{step["state"]}\t{reason}')

    save_records(bill_files.DIRECTORY, changed)
    print(f"Counts written: {written}", file=sys.stderr)


if __name__ == "__main__":
    main()
