"""The annexed tables that the capture only links to: their original text and the changes of each act, row by row.

`tables.json` names the publications that print them, which `printed_tables` reads.
"""

import re

from laws import acts as a
from laws import grammar, printed_tables, sources, units

# What an act prints to place the row that it changes, even if it does not change it.
CONTEXT = re.compile(r"rotulo|columnas|notas|nombre|rubro \d+|grupo [A-Z]")
CORRECTED = "(*) RECTIFICADO POR FE DE ERRATAS"
POINTS = "PUNTOS QUE ACUMULA"
BAR = re.compile(r" ?\| ?")
CODE = re.compile(r"([A-Z])\.(\d+)")


def add(law, declared, acts, base, lines):
    """Add to LAW one annex for each table. LINES are those of the capture, already corrected."""
    capture = dict(lines)
    noted = {table["unit"]: notes_of(table, declared["capture"], capture) for table in declared["tables"]}
    attended = check_notes(declared, noted)

    for table in declared["tables"]:
        key = table["unit"]
        own = original_rows(table, declared, base)
        for change in declared["changes"]:
            if key in change["units"]:
                law.changes += apply(own, table, change, acts, noted[key], declared)

        unit = units.Unit(key, "annex", own[0][1].line, heading=table["heading"])
        unit.paragraphs = [paragraph for _, paragraph in own]
        unit.notes = [
            units.Note(line, text, act.id if act else None)
            for line, (text, act) in noted[key].items()
            if line in attended[key]
        ]
        law.units.append(unit)

    law.annotations += len(set().union(*attended.values()))
    check_rows(declared)


def read(source, declared):
    reader = printed_tables.READERS[declared.get("rows_by", "items")]
    return reader(sources.lines(source))


def original_rows(table, declared, base):
    """The rows of the original text. A table without a source is born with the act that adds it."""
    source = table.get("source", declared.get("source"))
    if source is None:
        return []
    return [
        (key, units.Paragraph(text, base.start, base.id, line=line))
        for key, line, text in read(source, declared)[table["caption"]]
    ]


def notes_of(table, capture, lines):
    """The annotations of the capture under the link of the table, by line, with the act that each one cites."""
    notes = {}
    for number in range(table["link_line"] + 1, table["end_line"] + 1):
        line = f"{capture}:{number}"
        text = grammar.compact(lines[line])
        if not text:
            continue
        act = a.read_act(text, {})
        if not text.startswith("(*)") or (act is None and text != CORRECTED):
            raise ValueError(f"the capture does not annotate an act on the line: {line}")
        notes[line] = text, act
    return notes


def check_notes(declared, noted):
    """The annotations that each table attends to.

    Each annotation of the capture has its declared change, or the notice of why it changes no row.
    Each change has its annotation, or the reason why there is none.
    """
    capture = declared["capture"]
    attended = {unit: set() for unit in noted}
    for change in declared["changes"]:
        for unit, detail in change["units"].items():
            if ("notes" in detail) == ("without_note" in detail):
                raise ValueError(f"the change requires its notes or the reason why there are none: {change['act']}, {unit}")
            for number in detail.get("notes", ()):
                line = f"{capture}:{number}"
                _, act = noted[unit].get(line, (None, None))
                if act is None or act.id != change["act"]:
                    raise ValueError(f"the capture does not annotate the act on the given line: {change['act']}, {line}")
                attended[unit].add(line)

    for notice in declared.get("notices", ()):
        lines = {f"{capture}:{number}" for number in notice["notes"]}
        for unit in notice["units"]:
            if foreign := lines - noted[unit].keys():
                raise ValueError(f"the notice points to lines without an annotation: {unit}, {sorted(foreign)}")
            attended[unit] |= lines

    if forgotten := set().union(*noted.values()) - set().union(*attended.values()):
        raise ValueError(f"annotations of the tables without their change: {sorted(forgotten)}")
    return attended


def apply(own, table, change, acts, notes, declared):
    """Change the rows of a table and return the changes with the line that proves each one."""
    detail, record = change["units"][table["unit"]], acts[change["act"]]
    act = date(change, record, notes)
    printed = {}
    if "rows" in detail or "dotted_rows" in detail:
        for key, line, text in read(source_of(change), declared)[table["caption"]]:
            printed.setdefault(key, []).append((line, text))

    copies = [(row, False) for row in detail.get("rows", ())]
    copies += [(row, True) for row in detail.get("dotted_rows", ())]
    changes = []
    for row, only_points in copies:
        target, origin = row if isinstance(row, list) else (row, row)
        if origin not in printed:
            raise ValueError(f"the publication does not print the row: {act.id}, {table['unit']}, {origin}")
        # A topic that the publication repeats in two articles is the same text.
        lines = printed[origin][:1] if origin.startswith("rubro") else printed[origin]
        if only_points:
            lines = [(line, with_its_points(own, target, text, act)) for line, text in lines]
        new = [units.Paragraph(text, act.start, act.id, line=line) for line, text in lines]
        changes.append(units.Change(table["unit"], new[0].line, put(own, target, new, act), act))

    for key in detail.get("remove", ()):
        close(live_rows(own, key), key, act)
    if "remove" in detail:
        lines = evidence(change, detail, declared["capture"])
        changes += [units.Change(table["unit"], line, "derogado", act) for line in lines]
    return changes


def with_its_points(own, key, printed, act):
    """The row in force with the points of the PRINTED one, for an act that changes only the points."""
    earlier = live_rows(own, key)
    if len(earlier) != 1:
        raise ValueError(f"the points change in a row that does not take a single line in force: {act.id}, {key}")

    column = BAR.split(live_rows(own, "columnas")[0].text).index(POINTS)
    cells = BAR.split(earlier[0].text)
    cells[column] = BAR.split(printed)[column]
    return grammar.compact(" | ".join(cells))


def source_of(change):
    return f"elperuano-{change['act'].replace('decreto-supremo-', 'ds-')}-tablas"


def date(change, record, notes):
    """The day on which the change takes effect: that of the act, or the one in `start` if its clause separates some rows."""
    key, commencement = change["act"], record.get("commencement", {})
    general = None if "units" in commencement else commencement.get("start")
    act = a.registered_act(key, record["publication"], general)
    if any(note.publication != act.publication for _, note in notes.values() if note and note.id == key):
        raise ValueError(f"the capture and the catalog disagree on the publication: {key}")
    if "start" not in change:
        return act

    days = {act.start, commencement.get("start"), *(clause["start"] for clause in commencement.get("separate_starts", ()))}
    if change["start"] not in days:
        raise ValueError(f"the date is not that of a clause of the act: {key}, {change['start']}")
    return a.registered_act(key, record["publication"], change["start"])


def evidence(change, detail, capture):
    """The lines that repeal rows: those of the publication that `proof` gives, or the last annotation of the act."""
    if "proof" in change:
        return [f"{source_of(change)}:{number}" for number in change["proof"]]
    return [f"{capture}:{detail['notes'][-1]}"]


def live_rows(own, key):
    """The paragraphs in force of a row or note. «nota 4 párrafo 1» is only the first of its paragraphs."""
    row, _, order = key.partition(" párrafo ")
    paragraphs = [paragraph for owner, paragraph in own if owner == row and paragraph.end is None]
    return paragraphs[int(order) - 1:int(order)] if order else paragraphs


def close(paragraphs, key, act):
    if not paragraphs:
        raise ValueError(f"the act changes a row that is not in force: {act.id}, {key}")
    for paragraph in paragraphs:
        if paragraph.start >= act.start:
            raise ValueError(f"the changes of the row are not in order: {act.id}, {key}")
        paragraph.end, paragraph.end_act = act.start, act.id


def put(own, key, new, act):
    """Replace the row, or add it in its place, and say which of the two it did."""
    row = key.partition(" párrafo ")[0]
    earlier = live_rows(own, key)
    if earlier:
        close(earlier, key, act)
        position = next(i for i, (_, paragraph) in enumerate(own) if paragraph is earlier[-1]) + 1
    else:
        position = place_of(row, [owner for owner, _ in own])

    own[position:position] = [(row, paragraph) for paragraph in new]
    return "modificado" if earlier else "incorporado"


def place_of(row, keys):
    """Where a new row goes: after the previous code, at the end of its article or of the notes, or at the end."""
    if code := CODE.fullmatch(row):
        group, number = code[1], int(code[2])
        before = [f"grupo {group}", *(f"{group}.{lower}" for lower in range(1, number + 1))]
        earlier = [i for i, key in enumerate(keys) if key in before]
    else:
        family = row.partition("/")[0] + "/" if "/" in row else "nota "
        earlier = [i for i, key in enumerate(keys) if row.startswith(family) and key.startswith(family)]
    return earlier[-1] + 1 if earlier else len(keys)


def check_rows(declared):
    """Each row that the publication of an act prints appears in the declared changes."""
    copied = {}
    for change in declared["changes"]:
        for unit, detail in change["units"].items():
            rows = [*detail.get("rows", ()), *detail.get("dotted_rows", ())]
            origins = {row[1] if isinstance(row, list) else row for row in rows}
            if origins:
                copied.setdefault((source_of(change), unit), set()).update(origins)

    labels = {table["unit"]: table["caption"] for table in declared["tables"]}
    for source in {source for source, _ in copied}:
        printings = read(source, declared)
        for unit, label in labels.items():
            printed = {key for key, *_ in printings.get(label, ()) if not CONTEXT.fullmatch(key)}
            if forgotten := printed - copied.get((source, unit), set()):
                raise ValueError(f"published rows without their change: {source}, {unit}, {sorted(forgotten)}")
