"""Writing of the name lists of votaciones/leyes."""

import csv

from laws import vote_sheets
from laws.votes import identity


def write(step, votes):
    """Save how each member voted in a step, in alphabetical order."""
    rows = sorted(votes.items(), key=lambda row: identity(row[0]))
    path = vote_sheets.path_of(step)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerows([("name", "vote"), *rows])
