"""Record what a person read about the approvals that wait: the count, or the reason for having no count or no names.

Usage: python -m tools.record_counts READ.tsv

Each line of READ.tsv has five columns: the law, the date, the state of the step, the source and what was read. An empty
source keeps the one that the step has. What was read is either the votes in favor, against and in abstention
("102 0 3") or the reason in Spanish ("El Diario de los Debates no imprime cifras."). If the approval has its count and
waits for its names, the reason says why there are none. Each line must match exactly one approval that waits. If one
does not, nothing is written. When two approvals of a day have the same state, write "STATE | DETAIL" to choose one.
"""

import argparse
import csv
import re
from pathlib import Path

from laws import bill_files, vote_sheets
from laws.corpus import save_records
from laws.votes import DIRECTIONS
from tools.read_tallies import with_tally

COLUMNS = ("law", "date", "state", "source", "read")
COUNT = re.compile(r"\d+ \d+ \d+")


def with_reason(step, reason):
    """The step with the reason in its own field, out of the detail if it was there."""
    detail = " ".join(step.get("detail", "").replace(reason, "").split())
    return {key: value for key, value in (step | {"detail": detail, "without_tally": reason}).items() if value}


def waits(step):
    return bill_files.is_pending(step) or vote_sheets.needs_list(step)


def recorded(step, line):
    is_count = COUNT.fullmatch(line["read"])
    if "tally" in step:
        if is_count or line["source"]:
            raise ValueError(f'the count is already recorded in {line["law"]}, {line["date"]}: {line["state"]}')
        return step | {"without_list": line["read"]}

    if line["source"]:
        step = step | {"source": line["source"]}
    if is_count:
        return with_tally(step, dict(zip(DIRECTIONS, map(int, line["read"].split()))))
    return with_reason(step, line["read"])


def names(state, step):
    """Whether what a line calls a state is the state of the step, or its state and its detail."""
    return state in (step["state"], f'{step["state"]} | {step.get("detail", "")}')


def record(line, catalog):
    """The bill file of the law of a line, with what the line says."""
    steps = list(catalog[line["law"]]["steps"])
    found = [
        position
        for position, step in enumerate(steps)
        if step["date"] == line["date"] and names(line["state"], step) and waits(step)
    ]
    if len(found) != 1:
        raise ValueError(f'{len(found)} approvals wait for {line["law"]}, {line["date"]}: {line["state"]}')

    steps[found[0]] = recorded(steps[found[0]], line)
    return catalog[line["law"]] | {"steps": steps}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("read", type=Path)
    args = parser.parse_args()
    with args.read.open(encoding="utf-8", newline="") as stream:
        lines = list(csv.DictReader(stream, COLUMNS, delimiter="\t", quoting=csv.QUOTE_NONE))

    catalog, changed = dict(bill_files.catalog()), {}
    for line in lines:
        catalog[line["law"]] = changed[line["law"]] = record(line, catalog)

    save_records(bill_files.DIRECTORY, changed)
    print(f"Approvals recorded: {len(lines)}")


if __name__ == "__main__":
    main()
