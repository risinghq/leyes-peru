"""Read the table of names and votes of a vote sheet from the words that tesseract found.

The sheet prints three columns of "group, surnames and names, vote", the same since 2004.
"""

import csv
import re
from itertools import groupby
from statistics import median
from typing import NamedTuple

from laws.corpus import plain

COLUMNS = 3
MINIMUM_ROWS = 5
# Distances in pixels, in a page of 300 points per inch.
GAP = 60
MARGIN = 30
WIDTH_OF_THE_VOTE = 150
DISTINCT_FIRST_WORDS = 0.7
CLEAR_VOTE = re.compile(r"S[Il1]\+{2,3}|S[IÍ]|NO-{2,3}|NO|Abst\.?|aus|LO|LE|LP|lic|Rep|Sus|sus|Si?nRes")
FOOTER = re.compile(r"Resultados\s+de|Grupo\s+Parlament")

# The forms in which the optical reader distorts each vote. The order matters: «SinRes» starts like «SI».
NO_ANSWER = re.compile(r"\W*S\w{0,5}[EF][S5]")
ABSENT = re.compile(r"\W*\d?[ÁA2-4QDJ1][UY4]?[US5]?[S5%]")
ABSTENTION = re.compile(r"[AÁ4M][BDLSE]{1,2}[S5YI]*T|A[BD][S5]|A[AE]?BS|AB|A[SG][IT]$")
OTHER_STATE = re.compile(r"AUS|SUS|[L1][O0EPR]\b|LIC|REP|COM|[S5$][I1Í]{0,2}NK?R[EAO]|PRES|\*|LO|JP|BAN")
AGAINST = re.compile(r"[NMHRK][O0QD9GÓU]|(MM?|N|O|W|A)?[O0D]?[-=—_]{2,}")
FAVOUR = re.compile(r"[S5$]|.*\+")
BLURRED_FAVOUR = re.compile(r"(3[1L]|L[LI]|%L|DL)(\W|4|$)")

INITIALS = (("y.", "J."), ("$.", "S."), ("|.", "I."), ("1.", "I."), ("4.", "J."))


class Word(NamedTuple):
    left: int
    top: int
    text: str


class Row(NamedTuple):
    name: str
    vote: str | None
    read: str


def lines_of(tsv):
    words = [row for row in csv.DictReader(tsv, delimiter="\t", quoting=csv.QUOTE_NONE) if row["level"] == "5"]
    for _, line in groupby(words, key=lambda row: (row["block_num"], row["par_num"], row["line_num"])):
        read = [Word(int(w["left"]), int(w["top"]), w["text"]) for w in line if w["text"].strip()]
        if read:
            yield sorted(read)


def cluster(positions):
    groups = []
    for position in sorted(positions):
        if groups and position - groups[-1][-1] <= GAP:
            groups[-1].append(position)
        else:
            groups.append([position])
    return groups


def edges_of_votes(table):
    """The left edge of the vote in each column: the three positions where a clear vote appears most."""
    clear = [word.left for line in table for word in line if CLEAR_VOTE.fullmatch(word.text)]
    groups = sorted(cluster(clear), key=len, reverse=True)[:COLUMNS]
    return sorted(median(group) for group in groups if len(group) >= MINIMUM_ROWS)


def has_vote(line, edge):
    return any(abs(w.left - edge) <= MARGIN and CLEAR_VOTE.fullmatch(w.text) for w in line)


def edges_of_groups(table, votes):
    """The left edge of each column: the first word of the line, or the one that follows the previous vote."""
    yield median(line[0].left for line in table)
    for vote, following in zip(votes, votes[1:]):
        first = [
            next((w.left for w in line if vote + 40 < w.left < following and re.search(r"\w{2}", w.text)), None)
            for line in table
            if has_vote(line, vote)
        ]
        found = [edge for edge in first if edge is not None]
        yield median(found) if found else vote + WIDTH_OF_THE_VOTE


def direction(read):
    """The vote that the cell prints, "ninguno" if the legislator did not vote or None if it cannot be read."""
    text = re.sub(r"[\s.:'\"|”“»«]", "", read).upper()
    if NO_ANSWER.fullmatch(text) or ABSENT.fullmatch(text):
        return "ninguno"
    if ABSTENTION.match(text):
        return "abstencion"
    if OTHER_STATE.match(text):
        return "ninguno"
    if AGAINST.match(text):
        return "contra"
    if FAVOUR.match(text) or (BLURRED_FAVOUR.match(text) and "." in read):
        return "favor"
    return None


def body_of(tsv):
    """The lines between the title and the totals. The attendance sheet has the same table and does not count."""
    found = list(lines_of(tsv))
    texts = [" ".join(word.text for word in line) for line in found]
    title = " ".join(texts[:9])
    if "ASISTENCIA" in title and not re.search(r"VOTACI[OÓ]N\s*:", title):
        return []
    end = next((position for position, text in enumerate(texts) if FOOTER.search(text)), len(found))
    return found[:end]


def edge_of_names(table, group, vote):
    """Where the surnames start: the most common position of the second word, so an unreadable group does not cut them.

    The sheets of 2001 and 2002 do not print the group: the first word is almost never repeated and is a surname.
    """
    cells = [[w for w in line if group - MARGIN <= w.left < vote - MARGIN] for line in table]
    cells = [words for words in cells if len(words) >= 2]
    if not cells or len({words[0].text for words in cells}) > DISTINCT_FIRST_WORDS * len(cells):
        return group
    return max(cluster([words[1].left for words in cells]), key=len)[0]


def read(tsv):
    lines = body_of(tsv)
    votes = edges_of_votes(lines)
    if len(votes) < COLUMNS:
        return []
    first = next(i for i, line in enumerate(lines) if any(has_vote(line, edge) for edge in votes))
    table = lines[first:]
    groups = [*edges_of_groups(table, votes), float("inf")]

    rows = []
    for group, vote, following in zip(groups, votes, groups[1:]):
        names = edge_of_names(table, group, vote)
        for line in table:
            name = join(line, names - MARGIN / 2, vote - MARGIN / 2)
            cell = join(line, vote - MARGIN / 2, following - MARGIN)
            if re.search(r"\w{3}", name):
                rows.append(Row(clean(name), direction(cell), cell))
    return rows


def join(line, start, end):
    return " ".join(word.text for word in line if start <= word.left < end)


def clean(name):
    """Remove the stray strokes and repair the initials that the reader confuses, such as «y.» for «J.»."""
    name = name.strip(" -—–_|*:;,").strip()
    for read_as, initial in INITIALS:
        if name.endswith(f", {read_as}"):
            name = name[: -len(read_as)] + initial
    return " ".join(capitalize(word, position) for position, word in enumerate(name.split()))


def capitalize(word, position):
    if position and plain(word) in {"de", "del", "la", "las", "los", "y"}:
        return word.lower()
    return "-".join(part[:1].upper() + part[1:].lower() for part in word.split("-"))
