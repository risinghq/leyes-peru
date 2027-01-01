"""Write in votaciones/leyes the lists that a person read by looking at the sheet.

Usage: python -m tools.annotate_sheets READING [--certain DIR]

Each line of READING says "KEY direction: surnames, surnames". KEY is the name of the file of the list, without
".csv". The direction "rest" gives that vote to every member that no other line names, and "remove" leaves out who
did not vote. DIR has the files KEY.certain.csv, with the rows "name,vote" that are already settled and that the
reading completes. A list is only written when it adds up to the count of its step.
"""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

from laws import legislators, vote_sheets
from laws.votes import DIRECTIONS, identity, words
from tools import vote_lists


def read(path):
    readings = defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        heading, names = line.split(": ")
        key, direction = heading.split()
        readings[key] += [(short_name, direction) for short_name in names.split(", ")]
    return readings


def find(short_name, members):
    found = [name for name in members if words(short_name) <= words(name)]
    by_surname = [name for name in found if identity(name).startswith(identity(short_name))]
    found = by_surname or found
    if len(found) != 1:
        raise ValueError(f"{short_name!r} matches {found or 'nobody'}")
    return found[0]


def apply(certain, reading, members):
    votes = dict(certain)
    of_the_rest = None

    for short_name, direction in reading:
        if short_name == "rest":
            of_the_rest = direction
        else:
            votes[find(short_name, members)] = direction

    if of_the_rest:
        votes = dict.fromkeys(members, of_the_rest) | votes
    return {name: direction for name, direction in votes.items() if direction in DIRECTIONS}


def adds_up(votes, step):
    counts = Counter(votes.values())
    return all(counts[direction] == step["votos"].get(direction, 0) for direction in DIRECTIONS)


def certain_votes(key, folder):
    file = folder and folder / f"{key}.certain.csv"
    if not file or not file.is_file():
        return []
    with file.open(encoding="utf-8", newline="") as stream:
        return list(csv.reader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reading", type=Path)
    parser.add_argument("--certain", type=Path)
    args = parser.parse_args()

    steps = {vote_sheets.key_of(step): step for _, step in vote_sheets.steps_with_count()}
    failures = 0
    for key, reading in read(args.reading).items():
        step = steps[key]
        try:
            votes = apply(certain_votes(key, args.certain), reading, legislators.members(step))
        except ValueError as error:
            print(f"{key}: {error}")
            failures += 1
            continue

        if adds_up(votes, step):
            vote_lists.write(step, votes)
        else:
            print(f"{key}: the reading gives {dict(Counter(votes.values()))} and the sheet prints {step['votos']}")
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
