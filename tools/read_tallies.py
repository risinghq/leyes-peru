"""Give each approval its count of votes, read from the sheet that the bill file cites.

A count is only written when the total that the sheet prints equals its names one by one, the sheet names a bill of the
law and the date of the step, and no other vote of the same day meets those conditions. The other approvals are listed
with the reason, to read their sheet by eye.

Usage: python -m tools.read_tallies READINGS [READINGS ...] [--candidates CAPTURES/candidates.json]

READINGS are the folders that `tools.recognize_sheets` wrote, one for each --dpi. The candidates are the sheets that
`tools.gather_sheets` found for the approvals whose source is not a sheet. The one that gives the count becomes the
source of the step.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

from laws import bill_files, vote_sheets
from laws.corpus import plain, save_records
from laws.votes import DIRECTIONS
from tools import sheet_reading

# Votes that share the PDF and the date with the vote on the text. The step names the one that it records.
# Many laws are about tax exonerations, so an exoneration only counts if it spares a step of the procedure.
PROCEDURE = re.compile(
    r"cuestion previa|cuestion de orden|reconsideracion|admision|ampliacion de agenda"
    r"|exoneracion(?= (?:de |del |de la )?(?:\S+ votacion|dictamen|tramite|plazo de publicacion))"
)
PORTAL = "https://api.congreso.gob.pe/"
# The sheets of 1998 and 1999 print the year with two digits.
DATE = re.compile(r"fecha\W+(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})\b")
HOUR = re.compile(r"hora\W+(\d{1,2}:\d{2}\s*[ap])")
# The OCR garbles the signs of each label ("SI4++", "SIH++", "ADST-"), not the number that follows it. "SinRes" is another.
TOTALS = {
    "in_favor": re.compile(r"^S(?!in)\S*\s+(\d+)\b", re.IGNORECASE),
    "against": re.compile(r"^N[O0][^\w\s]*(?:\s*[^\w\s]+)*\s*(\d+|[Oo])(?!\w)", re.IGNORECASE),
    "abstain": re.compile(r"^A[bd]s\w*\W*\s(\d+|[Oo])(?!\w)", re.IGNORECASE),
}


class Sheet(NamedTuple):
    subject: str
    date: str | None
    hour: str | None
    printed: dict
    counted: dict

    def is_rival(self, step):
        """Whether this sheet can be the vote of the step, even if its bill or its figures were misread."""
        return self.date in (step["date"], None) and procedure(self.subject) == procedure_of(step)

    def doubts(self, step, bills):
        """Why this sheet cannot be taken for the vote of the step."""
        if self.date != step["date"]:
            yield f"its date is {self.date}"
        if procedure(self.subject) != procedure_of(step):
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


def procedure_of(step):
    """The procedure that a step approves, or None if it approves the text."""
    return "exoneracion" if step["state"].startswith("EXONERADO") else procedure(step.get("detail", ""))


def date_of(text):
    if found := DATE.search(text):
        day, month, year = map(int, found.groups())
        century = 0 if year > 99 else 1900 if year > 50 else 2000
        return f"{century + year}-{month:02}-{day:02}"
    return None


def hour_of(text):
    """The hour that tells apart two votes of the same day, such as "07:06p"."""
    found = HOUR.search(text)
    return found and "".join(found[1].split())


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
    return Sheet(heading, date_of(heading), hour_of(heading), totals(lines[footer:]), {vote: counted[vote] for vote in DIRECTIONS})


def numbers(record):
    """The numbers of the bills as the sheets print them, with and without zeros on the left."""
    found = {bill.partition("/")[0] for bill in bill_files.bills_of(record)}
    return found | {number.lstrip("0") for number in found}


def readings_of(source, folders):
    """The path of each reading of a document, in every folder."""
    return [path for folder in folders for path in sorted(folder.glob(f"{vote_sheets.document(source)}-*.tsv"))]


def choose(step, record, candidates, folders):
    """The step with its count, or None and the reason why it cannot be read."""
    sources = [*filter(None, [step.get("source")]), *candidates]
    readings = {source: readings_of(source, folders) for source in sources}
    if not any(readings.values()):
        return None, "without a reading"
    # The sheet that is missing could be the vote of the step, and the one at hand another vote of the same day.
    if missing := [source for source in candidates if not readings[source]]:
        return None, f"without a reading of {', '.join(missing)}"

    accepted, rivals, rejected = [], {}, []
    for source, paths in readings.items():
        for path in paths:
            sheet = read_sheet(path)
            if sheet is None:
                continue
            if sheet.is_rival(step):
                rivals.setdefault(path.stem, set()).add(sheet.hour)
            if doubts := list(sheet.doubts(step, numbers(record))):
                rejected.append(f"{path.stem}: {', '.join(doubts)}")
                continue
            page = path.stem.rpartition("-")[2]
            accepted.append(with_tally(step | {"source": cited(source, page, candidates)}, sheet.counted))

    # A law can have several votes on the same day, such as one for each article. If any of them was misread, the one
    # that adds up is not necessarily the vote on the whole text.
    if accepted and not are_one_vote(rivals):
        return None, f"{len(rivals)} votes of the same day: {', '.join(sorted(rivals))}"
    if accepted and any(counted["tally"] != accepted[0]["tally"] for counted in accepted):
        return None, f"{', '.join(rivals)}: its readings add up to different counts"
    if accepted:
        return accepted[0], None
    return None, "; ".join(dict.fromkeys(rejected)) or "no page is a vote sheet"


def are_one_vote(hours_by_page):
    """Whether the pages are copies of the same sheet: there is one, or every reading of them prints the same hour."""
    hours = set().union(*hours_by_page.values())
    return len(hours_by_page) == 1 or (len(hours) == 1 and None not in hours)


def cited(source, page, candidates):
    """The address of a sheet. A PDF of the historical archive gathers several, and one of the portal has only one."""
    return f"{source}#page={page}" if source in candidates and not source.startswith(PORTAL) else source


def with_tally(step, tally):
    count = f'{tally["in_favor"]} votos a favor, {tally["against"]} en contra y {tally["abstain"]} abstenciones'
    return step | {"detail": " · ".join(filter(None, (step.get("detail"), count))), "tally": tally}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("readings", type=Path, nargs="+")
    parser.add_argument("--candidates", type=Path)
    args = parser.parse_args()
    candidates = json.loads(args.candidates.read_text(encoding="utf-8")) if args.candidates else {}

    changed, written = {}, 0
    for law, record in bill_files.catalog().items():
        steps = list(record.get("steps", ()))
        for position, step in enumerate(steps):
            if not bill_files.is_pending(step):
                continue
            counted, reason = choose(step, record, candidates.get(f'{law} {step["date"]}', ()), args.readings)
            if counted:
                steps[position] = counted
                changed[law] = record | {"steps": steps}
                written += 1
            elif reason != "without a reading":
                print(f'{law}\t{step["date"]}\t{step["state"]}\t{reason}')

    save_records(bill_files.DIRECTORY, changed)
    print(f"Counts written: {written}", file=sys.stderr)


if __name__ == "__main__":
    main()
