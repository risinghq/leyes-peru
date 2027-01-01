"""Tables of infractions and penalties of a PDF: each row in one line, with its cells separated by « | ».

The notes that follow a table come out with one paragraph per line.
"""

import argparse
import html
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

PAGE = re.compile(r"<page [^>]*>(.*?)</page>", re.S)
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
TABLE_HEADING = re.compile(r"infracci(ón|ones) referencia sanción")
BULLET = re.compile(r"^[-−–•í]$")
SECTION = re.compile(r"^\d{1,2}\.$")
FOOTNOTE = re.compile(r"^\(\d{3}\)$")
REFERENCE = re.compile(r"^(Numerales|Numeral|Artículo|\d+°?)$")
# The font of the gazette separates the letters «fi» and «fl» from the rest of the word.
LIGATURE = re.compile(r"(?<=f[il]) (?=[a-záéíóúñ])")
PAGE_HEADER = re.compile(r"NORMAS\s+LEGALES|El Peruano /|/ El Peruano")
# The quotation of the amending law ends with the table.
CLOSING = re.compile(r"”[.;]?$")
TITLE = re.compile(r"^(\(\d+\) )?[“\"]?TABLA I{1,3}$")
# Who the table applies to: each line of the title starts at a different margin.
CENTRED_TITLE = re.compile(r"^PERSONAS [^a-z]*$")
# Points of height between two words of the same line.
SAME_LINE = 3


@dataclass
class Word:
    x: float
    y: float
    end: float
    text: str


@dataclass
class Row:
    infraction: list = field(default_factory=list)
    reference: list = field(default_factory=list)
    penalty: list = field(default_factory=list)

    def line(self):
        return " | ".join(filter(None, (join(cell) for cell in (self.infraction, self.reference, self.penalty))))


def join(words):
    text = LIGATURE.sub("", " ".join(words))
    text = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", text)
    return re.sub(r"(?<=[A-ZÁÉÍÓÚÑ]{3})- (?=[A-ZÁÉÍÓÚÑ]{3})", "", text)


def read_column(pdf, page, start, end, top, bottom):
    xml = subprocess.run(
        ["pdftotext", "-bbox", "-f", str(page), "-l", str(page), str(pdf), "-"],
        check=True, capture_output=True, text=True,
    ).stdout
    body = PAGE.search(xml)[1]
    words = [
        Word(float(x), (float(y) + float(word_bottom)) / 2, float(word_end), html.unescape(text).strip())
        for x, y, word_end, word_bottom, text in WORD.findall(body)
    ]
    return [w for w in words if w.text and start <= w.x < end and top <= w.y < bottom]


def lines_of(words):
    """The words of each line, from left to right."""
    current, height = [], None
    for word in sorted(words, key=lambda w: w.y):
        if current and word.y - height > SAME_LINE:
            yield sorted(current, key=lambda w: w.x)
            current = []
        if not current:
            height = word.y
        current.append(word)
    if current:
        yield sorted(current, key=lambda w: w.x)


def is_table_heading(line):
    return TABLE_HEADING.fullmatch(" ".join(w.text.lower() for w in line)) is not None


class TableReader:
    def __init__(self):
        self.lines = []
        self.row = None
        self.limits = None
        self.paragraph = []
        self.margin = None

    def read(self, column):
        self.margin = min((w.x for w in column), default=0)
        for line in lines_of(column):
            if PAGE_HEADER.search(" ".join(w.text for w in line)):
                continue
            if is_table_heading(line):
                self.open_table(line)
            elif self.limits:
                self.read_row(line)
            else:
                self.read_paragraph(line)

    def open_table(self, line):
        self.close_paragraph()
        reference = line[1]
        # The penalty is centred under its title: its words start before it, almost next to the reference.
        self.limits = reference.x - 8, reference.end - 8
        if not self.lines or " | " not in self.lines[-1]:
            self.lines.append("Infracciones | Referencia | Sanción")

    def read_row(self, line):
        first = line[0].text
        is_note = first.lower().startswith("notas") or FOOTNOTE.match(first) and len(line) > 1
        if is_note or TITLE.match(" ".join(w.text for w in line)):
            self.close_table()
            self.read_paragraph(line)
            return

        if BULLET.match(first) or SECTION.match(first):
            self.close_row()
            self.row = Row()
            if SECTION.match(first):
                self.row.infraction.append(first)
            line = line[1:]
        if self.row is None:
            self.row = Row()

        for word in line:
            self.cell_of(word).append(word.text)
        if CLOSING.search(line[-1].text):
            self.close_table()

    def cell_of(self, word):
        reference, penalty = self.limits
        tolerance = 25 if word.text in ("Numeral", "Artículo") else 0
        if reference - tolerance <= word.x < penalty + 14 and REFERENCE.match(word.text):
            return self.row.reference
        return self.row.penalty if word.x >= penalty else self.row.infraction

    def read_paragraph(self, line):
        first = line[0]
        is_indented = first.x - self.margin > 6
        if BULLET.match(first.text) or is_indented:
            self.close_paragraph()
        self.paragraph += [w.text for w in line]

    def close_row(self):
        if self.row:
            self.lines.append(self.row.line())
        self.row = None

    def close_table(self):
        self.close_row()
        self.limits = None

    def close_paragraph(self):
        text = join(self.paragraph)
        self.paragraph = []
        if self.lines and text.isupper() and CENTRED_TITLE.match(self.lines[-1]):
            self.lines[-1] += f" {text}"
        elif text:
            self.lines.append(text)

    def close(self):
        self.close_row()
        self.close_paragraph()
        return self.lines


def stretch(text):
    start, end = text.split("-")
    return int(start), int(end)


def read_options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--pages", type=int, nargs=2, required=True, metavar=("FIRST", "LAST"))
    parser.add_argument("--columns", default="0-10000", help="horizontal limits of each column, such as 0-297,297-600")
    parser.add_argument("--height", default="0-10000", help="vertical limits, without the header or the footer of the page")
    return parser.parse_args()


def main():
    args = read_options()
    first, last = args.pages
    columns = [stretch(column) for column in args.columns.split(",")]

    reader = TableReader()
    for page in range(first, last + 1):
        for start, end in columns:
            reader.read(read_column(args.pdf, page, start, end, *stretch(args.height)))
    print("\n".join(reader.close()))


if __name__ == "__main__":
    main()
