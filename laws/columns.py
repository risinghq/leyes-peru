"""Read a table that the edition prints in columns: each printed line carries a piece of several cells."""

import re

GAP = re.compile(r"\s{3,}")
BULLET = re.compile(r"^([\"“]?(?:-|\d+\.))\s+")
NOTE = re.compile(r"\(\*\)[\s\S]*")
FINISHED_CELL = re.compile(r"[.”]$")


def read_row(lines):
    """The first cell, the reference cell and the last one, each with its pieces in order.

    The extraction removes the indentation: a lone piece belongs to the last cell if the first one already ended.
    """
    first, reference, *last = GAP.split(BULLET.sub(r"\1 ", lines[0]))
    description = [first]
    for line in lines[1:]:
        piece, *others = GAP.split(line)
        if others or piece.startswith("(*)") or not FINISHED_CELL.search(description[-1]):
            description.append(piece)
            last += others
        else:
            last.append(piece)
    return [NOTE.sub("", "\n".join(description)), reference, "\n".join(last)]


def as_rows(printing, reference):
    """The printing with each row in one paragraph, its cells separated by bars.

    `reference` is the expression of the middle column, which appears only on the first line of a row.
    """
    row_start = re.compile(rf"\S\s{{3,}}(?:{reference})[”\"]?(?:\s{{3,}}|$)")
    paragraphs, row = [], []

    def close_row():
        if row:
            paragraphs.append("\n" + " | ".join(read_row(row)) + "\n")
            row.clear()

    for line in printing.split("\n"):
        if row_start.search(line):
            close_row()
            row.append(line)
        elif row and line.strip():
            row.append(line)
        else:
            close_row()
            paragraphs.append(line)
    close_row()
    return "\n".join(paragraphs)
