"""Read the annexed tables that a publication prints, one row in each line and its cells between bars.

Each reader returns, by the label of each table, its rows as (key, line, text).
"""

import re

from laws import grammar

TABLE = re.compile(r"[“\"]?(TABLA [IVX]+)")
COLUMNS = "Infracciones | Referencia | Sanción"
NOTES = "Notas:"
TOPIC = re.compile(r"(\d+)\. .+ \| Artículo (\d+)")
ITEM = re.compile(r"\| Numeral (\d+)\b")
NOTE = re.compile(r"\((\d+(?:-[A-Z])?)\) ")
# The «(…)» with which an act skips what it does not change. It also closes the last cell that it copies.
OMISSION = re.compile(r"\s*[(\[](?:…|\.{3})[)\]][.”\"]*$")

CHART = re.compile(r"cuadro de tipificación", re.IGNORECASE)
PART_OF_CHART = re.compile(r"([IVX]+)\. (?:CONDUCTOR|PEATON)")
GROUP = re.compile(r"([A-Z])[A-Z]?\.? (?:MUY GRAVES|GRAVES|LEVES)")
CODE = re.compile(r"([A-Z])\.? ?0*(\d+) \|")

ANNEX = re.compile(r"ANEXO(?: [IVX]+)?")


def by_items(lines):
    """Tables whose rows are named by article and item, followed by their notes."""
    tables, rows, section, group = {}, None, None, None
    for line, printed in lines:
        text = clean(printed)
        if start := TABLE.fullmatch(text):
            rows = tables.setdefault(start[1], [])
            section, group, text = "rotulo", "rotulo", start[1]
        elif section == "rotulo" and TOPIC.match(text):
            section, group = "filas", row_key(text, rows, line)
        elif text == COLUMNS:
            section, group = "filas", "columnas"
        elif text == NOTES:
            section, group = "notas", "notas"
        elif not text or rows is None:
            continue
        elif section == "filas":
            group = row_key(text, rows, line)
        elif section == "notas" or NOTE.match(text):
            section, group = "notas", note_key(text, group, rows)
        elif section == "rotulo" and "SANCIONES)" in rows[-1][2]:
            group = "nombre"
        rows.append((group, line, text))
    return tables


def by_codes(lines):
    """Tables whose rows are named by their code, such as «M.20». A line that opens no row continues the previous one."""
    tables, rows, group, name = {}, None, None, []
    for line, printed in lines:
        text = clean(printed)
        if not text:
            continue
        if CHART.match(text):
            # The name is printed before the part of the chart that it heads.
            name = [("nombre", line, text)]
            continue

        if part := PART_OF_CHART.match(text):
            rows = tables.setdefault(part[1], [])
            rows += name
            group, name = "rotulo", []
        elif rows is None:
            raise ValueError(f"row without a table: {line}")
        elif text.startswith("CÓDIGO | "):
            group = "columnas"
        elif family := GROUP.fullmatch(text):
            group = f"grupo {family[1]}"
        elif code := CODE.match(text):
            group = f"{code[1]}.{code[2]}"
        rows.append((group, line, text))
    return tables


def by_lines(lines):
    """Tables that no act changes: each line under the label of the annex is a row."""
    tables, rows = {}, None
    for line, printed in lines:
        text = grammar.compact(printed)
        if ANNEX.fullmatch(text):
            rows = tables.setdefault(text, [])
        elif text and rows is None:
            raise ValueError(f"row without a table: {line}")
        elif text:
            rows.append((f"renglón {len(rows) + 1}", line, text))
    return tables


READERS = {"numerales": by_items, "codigos": by_codes, "renglones": by_lines}


def clean(printed):
    """Remove from each cell the omissions and the quote that closes the quotation of the act."""
    cells = [OMISSION.sub("", cell) for cell in grammar.compact(printed).split(" | ")]
    return " | ".join(cell.removesuffix("”") if cell.count("”") > cell.count("“") else cell for cell in cells).strip()


def row_key(text, rows, line):
    if topic := TOPIC.match(text):
        return f"rubro {topic[1]}"
    item = ITEM.search(text)
    article = next((TOPIC.match(earlier)[2] for key, _, earlier in reversed(rows) if key.startswith("rubro")), None)
    if not item or not article:
        raise ValueError(f"row without an article or item: {line}")
    return f"{article}/{item[1]}"


def note_key(text, group, rows):
    """A dash before the first numbered note is a note of its own. Inside a numbered note it is one of its paragraphs."""
    if note := NOTE.match(text):
        return f"nota {note[1]}"
    if group == "notas" or group.startswith("guion"):
        return f"guion {len({key for key, *_ in rows if key.startswith('guion')}) + 1}"
    return group
