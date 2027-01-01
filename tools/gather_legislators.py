"""Propose in catalogo/congresistas.json the members of each term that lacks them, from the sheets read."""

import argparse
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from laws import legislators, vote_sheets
from laws.corpus import ROOT, to_json
from laws.votes import identity
from tools import sheet_reading
from tools.name_recognition import direct_similarity

MINIMUM_SIMILARITY = 0.84
MINIMUM_APPEARANCES = 3
NAMES_OF_A_COMPLETE_TABLE = 110
INITIAL = re.compile(r", \w\.?$")


def readings(folder):
    """The names of each page that has a complete table, by term."""
    steps = {vote_sheets.document(step["fuente"]): step for _, step in vote_sheets.steps_with_count()}
    for path in sorted(folder.glob("*.tsv")):
        step = steps.get(path.stem.rsplit("-", 1)[0])
        with path.open(encoding="utf-8", newline="") as stream:
            names = {row.name for row in sheet_reading.read(stream)}
        if step and len(names) >= NAMES_OF_A_COMPLETE_TABLE:
            yield legislators.list_name(step["fecha"], step.get("camara")), names


def gather(pages):
    """One name per legislator: the most repeated spelling. Two similar ones in the same sheet are two people.

    The sheets of 2006 and 2007 only print the initial, so the full name that others give to those surnames wins.
    """
    appearances = Counter(name for names in pages for name in names)
    together = Counter(
        pair
        for names in pages
        for pair in combinations(sorted(n for n in names if appearances[n] >= MINIMUM_APPEARANCES), 2)
    )

    chosen = []
    for name, times in sorted(appearances.items(), key=lambda pair: (-pair[1], pair[0])):
        if times < MINIMUM_APPEARANCES:
            break
        same_person = (
            direct_similarity(name, other) >= MINIMUM_SIMILARITY and together[tuple(sorted((name, other)))] < 2
            for other in chosen
        )
        if not any(same_person):
            chosen.append(name)

    complete = Counter(identity(name.partition(",")[0]) for name in chosen if not INITIAL.search(name))
    return sorted(
        (n for n in chosen if not INITIAL.search(n) or complete[identity(n.partition(",")[0])] != 1), key=identity
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="folder with the readings of tesseract, in TSV")
    pages = defaultdict(list)
    for term, names in readings(parser.parse_args().folder):
        pages[term].append(names)

    new = sorted(pages.keys() - legislators.catalog().keys())
    proposed = {term: {name: [] for name in gather(pages[term])} for term in new}
    (ROOT / legislators.FILE).write_text(to_json(legislators.catalog() | proposed), encoding="utf-8")
    for term, names in proposed.items():
        print(f"{term}: {len(names)} legislators in {len(pages[term])} pages.", file=sys.stderr)


if __name__ == "__main__":
    main()
