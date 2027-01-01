"""Write in votaciones/leyes the lists of the sheets that `tools.recognize_sheets` read.

A list is only written when each name belongs to a legislator of the period and the votes add up to the count.
The other readings stay in DRAFTS, to compare them with the image.
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from laws import legislators, vote_sheets
from laws.votes import DIRECTIONS
from tools import sheet_reading, vote_lists
from tools.name_recognition import recognize


def adds_up(rows, votes):
    counts = Counter(row.vote for row in rows)
    return all(counts[direction] == votes.get(direction, 0) for direction in DIRECTIONS)


def readings(folders, step):
    for folder in folders:
        for path in sorted(folder.glob(f'{vote_sheets.document(step["fuente"])}-*.tsv')):
            with path.open(encoding="utf-8", newline="") as stream:
                if rows := sheet_reading.read(stream):
                    names = recognize([row.name for row in rows], legislators.members(step))
                    yield path, rows, names


def voters(rows, names):
    return {name or f"¿{row.name}?": row.vote for row, name in zip(rows, names) if row.vote in DIRECTIONS}


def choose(step, read):
    """The list where every reading that adds up to the count agrees, or None if there is none or they differ."""
    exact = [voters(rows, names) for _, rows, names in read if adds_up(rows, step["votos"])]
    clean = [votes for votes in exact if not any(name.startswith("¿") for name in votes)]
    return clean[0] if clean and all(votes == clean[0] for votes in clean) else None


def write_draft(path, rows, names):
    cells = [(name or "", row.name, row.vote or "", row.read) for row, name in zip(rows, names)]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerows([("name", "read", "vote", "cell"), *cells])


def settle(law, step, args):
    """Write the list of a step, or its drafts, and say what happened."""
    read = list(readings(args.folders, step))
    if votes := choose(step, read):
        vote_lists.write(step, votes)
        return "written"

    for path, rows, names in read:
        write_draft(args.drafts / f"{vote_sheets.key_of(step)}.{law}.{path.parent.name}.{path.stem}.csv", rows, names)
    return "draft" if read else "without a sheet"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drafts", type=Path, help="folder for the readings that do not add up to their count")
    parser.add_argument("folders", type=Path, nargs="+", help="folders with the readings of tesseract, in TSV")
    args = parser.parse_args()

    results = {}
    for law, step in vote_sheets.steps_with_count():
        key = vote_sheets.key_of(step)
        if step["fecha"] < legislators.FIRST_DATE or key in results:
            continue
        results[key] = "already there" if vote_sheets.has_list(step) else settle(law, step, args)
    for result, total in sorted(Counter(results.values()).items()):
        print(f"{result}: {total}", file=sys.stderr)


if __name__ == "__main__":
    main()
