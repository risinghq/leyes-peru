"""Reading of a printed edition: which paragraphs it contains and which stretches none of them covers."""

import re
from bisect import bisect_left
from difflib import SequenceMatcher
from itertools import accumulate, groupby

from laws import wording

EDITION_NOTE = re.compile(r"\(\*+\)(?=\s*[A-ZÁÉÍÓÚ])[^\n]*?(?:\n[^\n]*?)*?\.\s*?(?:\n|\Z)")
DIVISION = re.compile(
    r"^ *(?:(?:LIBRO|SECCIÓN|TÍTULO|CAPÍTULO|SUB-?CAPÍTULO)\b[^\n]*\n(?:\s*\n)?"
    r"(?:(?![\"“]?\s*(?:Art[íi]culo|(?:Primera|PRIMERA|Única|ÚNICA)(?: +Disposición +\w+)?[.:]))[^\n]+\n){0,4}"
    # Under «DISPOSICION FINAL» the text can begin without a numeral: only capitals continue the heading.
    r"|DISPOSICION(?:ES)?\b[^\n]*\n(?:\s*\n)?(?:[^\na-záéíóúñ]+\n){0,4})",
    re.MULTILINE,
)
HEADING = re.compile(r"^[ \"“]*Art[íi]culo\s+(?:\d+[°ºo]?(?:-[A-ZÑ])?|[IVXL]+)\b\s*(?:\.|-|–|$)[.\-–]*", re.MULTILINE)
# The edition marks this way a misprint of the publication that it keeps.
SIC = re.compile(r"\[\s*sic\s*\]", re.IGNORECASE)

LETTERS_OF_A_PIECE = 4
WORDS_OF_A_BLOCK = 3
# A shorter stretch is not reported: almost all are titles, headings and loose numbers.
WORDS_OF_A_STRETCH = 8

UNCOVERED, EQUAL, SIMILAR = range(3)


class RunningText:
    """The printed text without spaces, because the extraction of a PDF joins and splits words."""

    def __init__(self, printed):
        self.words = wording.words(SIC.sub("", printed))
        self.letters = "".join(self.words)
        self.starts = [0, *accumulate(map(len, self.words))]
        self.limits = set(self.starts)

    def places(self, paragraph):
        """The ranges of words where the whole text appears."""
        wanted = "".join(wording.words(paragraph))
        place = self.letters.find(wanted)
        while place >= 0:
            end = place + len(wanted)
            if {place, end} <= self.limits:
                yield range(bisect_left(self.starts, place), bisect_left(self.starts, end))
            place = self.letters.find(wanted, place + 1)

    def contains(self, paragraph):
        return next(self.places(paragraph), None) is not None


def without_apparatus(printed):
    """Remove what the edition adds to the text of the law: notes, headings of divisions and labels of articles."""
    for pattern in (EDITION_NOTE, DIVISION, HEADING):
        printed = pattern.sub("\n", printed)
    return printed


def mark_similar(running, coverage, paragraph):
    """Cover the words that the paragraph shares with what is still uncovered."""
    free = [place for place, state in enumerate(coverage) if state == UNCOVERED]
    own = wording.words(paragraph)
    matcher = SequenceMatcher(None, [running.words[place] for place in free], own, autojunk=False)
    for block in matcher.get_matching_blocks():
        if block.size >= min(WORDS_OF_A_BLOCK, len(own)):
            for place in free[block.a:block.a + block.size]:
                coverage[place] = SIMILAR


def uncovered_stretches(printed, equal, similar):
    """The stretches of the printing that are in no equal piece and in no similar paragraph."""
    running = RunningText(without_apparatus(printed))
    coverage = [UNCOVERED] * len(running.words)

    # An article of another law that the law quotes keeps its label, which `without_apparatus` removed from the printing.
    for piece in {HEADING.sub("", text) for text in equal}:
        if len("".join(wording.words(piece))) < LETTERS_OF_A_PIECE:
            continue
        for places in running.places(piece):
            coverage[places.start:places.stop] = [EQUAL] * len(places)
    for paragraph in similar:
        mark_similar(running, coverage, paragraph)

    for state, group in groupby(range(len(coverage)), key=coverage.__getitem__):
        stretch = [running.words[place] for place in group]
        if state == UNCOVERED and len(stretch) >= WORDS_OF_A_STRETCH:
            yield " ".join(stretch)
