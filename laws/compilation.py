"""Read a law from its captures: bound the lines, correct them, give them to the reader and apply its amendments."""

import re
from functools import cache, reduce
from itertools import pairwise

from laws import acts as a
from laws import amendments, footnotes, grammar, law_folder, origins, reader, sources, tables, titles
from laws.corpus import records, require_https

CONSTITUTION = "constitucion-1993"
LABELS = {
    "titulo": "Título",
    "capitulo": "Capítulo",
    "subcapitulo": "Subcapítulo",
    "seccion": "Sección",
    "libro": "Libro",
}
SEPARATORS = {":": ": ", "=": " = "}
# The lines that the SPIJ capture advances from one cell to the next, and inside a cell from one line to the next.
BETWEEN_CELLS, BETWEEN_LINES = 4, (5, 17)
# What opens a paragraph even after a definition: an annotation or the next item.
OPENS_PARAGRAPH = re.compile(r"\(\*\)|[“\"]?\w{1,2}\)")
INDENTED_CELLS = re.compile(r"\s*(?P<term>\S.*?)\s{2,}(?P<definition>\S.*)")


def instruments():
    return law_folder.records()


def instrument(key):
    if key not in instruments():
        raise ValueError(f"law outside the coverage: {key}")
    return instruments()[key]


def acts():
    return records("catalog/acts")


def acts_for(law):
    """The acts, without the commencement clauses that name units of another law."""
    own = dict(acts())
    for key, act in own.items():
        commencement = act.get("commencement", {})
        if any("law" in clause for clause in commencement.get("separate_starts", ())):
            separate = [clause for clause in commencement["separate_starts"] if clause.get("law", law) == law]
            own[key] = act | {"commencement": commencement | {"separate_starts": separate}}
    return own


def provenance(key, law, evidence):
    capture = sources.source(evidence[0].partition(":")[0])
    if not capture["official"]:
        return {"source": capture["url"], "official": False}
    return {"source": act_source(key, law)}


def act_source(key, law):
    act = acts().get(key)
    if act is None:
        return sources.source(instrument(law)["captures"][0]["id"])["url"]
    return act.get("source") or sources.source(act["capture"])["url"]


def commencements():
    return {
        key: commencement["start"]
        for key, act in acts().items()
        if (commencement := act.get("commencement")) and "units" not in commencement
    }


def locate(lines, text, occurrence):
    positions = [i for i, (_, line) in enumerate(lines) if " ".join(line.split()).startswith(text)]
    exact = [i for i in positions if lines[i][1].rstrip() == text] or positions
    if len(exact) < occurrence:
        raise ValueError(f"the capture does not contain the starting line: {text}")
    return exact[occurrence - 1]


def correct_phrase(lines, correction):
    """Change some words of a line, which must have them exactly once."""
    line, misprint = correction["line"], correction["says"]
    positions = [i for i, (number, text) in enumerate(lines) if number == line and misprint in grammar.compact(text)]
    times = sum(grammar.compact(lines[position][1]).count(misprint) for position in positions)
    if times != 1:
        raise ValueError(f"the line {line} must say «{misprint}» once and says it {times} times")
    position = positions[0]
    reading = grammar.compact(lines[position][1]).replace(misprint, correction["read_as"])
    lines[position:position + 1] = [(line, part) for part in reading.split("\n")]


def corrections_of_part(bounded, capture, record, corrections):
    """The corrections of a capture. If the record reads it in several parts, only those that fall in this one."""
    own = [c for c in corrections if law_folder.capture_of(c) == capture]
    if sum(part["id"] == capture for part in record["captures"]) == 1:
        return own
    lines = {line for line, _ in bounded}
    return [c for c in own if c.get("line") in lines]


def require_applied(key, corrections, applied):
    """A correction whose line falls in no part that the record reads would correct nothing."""
    if lost := [c.get("line", c["read_as"]) for c in corrections if c not in applied]:
        raise ValueError(f"corrections of {key} outside the text that the record reads: {lost}")


def correct_reading(lines, corrections):
    for correction in corrections:
        require_https(correction["source"])
        if "says" in correction:
            correct_phrase(lines, correction)
            continue
        expected = correction["begins"]
        positions = [
            i for i, (line, text) in enumerate(lines)
            if correction.get("line", line) == line and grammar.compact(text).startswith(expected)
        ]
        if len(positions) != correction.get("appearances", 1):
            raise ValueError(f"the number of lines of the correction for {expected} changed: {len(positions)}")

        for position in reversed(positions):
            number, text = lines[position]
            body = grammar.compact(text)
            rest = "" if correction.get("whole_line") else body[len(expected):]
            reading = correction["read_as"] + rest
            last = [line for line, _ in lines].index(correction.get("end", number), position)
            lines[position:last + 1] = [(number, part) for part in reading.split("\n")]


def replace_references(lines, substitutions):
    for substitution in substitutions:
        require_https(substitution["source"])
        reference = substitution["reference"]
        occurrences = sum(text.count(reference) for _, text in lines)
        if occurrences != substitution["appearances"]:
            raise ValueError(f"the number of occurrences of {reference} changed: {occurrences}")
        lines = [(number, text.replace(reference, substitution["read_as"])) for number, text in lines]
    return lines


def lines_of(key, record, texts=None):
    """The corrected lines that the record reads, in order. TEXTS replaces the archived text of some captures."""
    corrections = law_folder.entries(key, "corrections")
    gathered, applied = [], []

    for part in record["captures"]:
        own = sources.lines(part["id"], (texts or {}).get(part["id"]))
        end = locate(own, part["end_line"], part.get("end_occurrence", 1)) if "end_line" in part else len(own)
        start = locate(own, part["first_line"], part["occurrence"])
        bounded = own[start:end]

        printed = part.get("annexes", ())
        for annex, (first, last) in zip(printed, annex_ranges(own, end, printed)):
            bounded += join_indented(own[first:last], annex["indent"]) if "indent" in annex else own[first:last]
        if glossary := part.get("glossary"):
            first, last = (locate(bounded, glossary[edge], 1) for edge in ("first_line", "end_line"))
            bounded[first:last] = join_indented(bounded[first:last], glossary["indent"])

        for_part = corrections_of_part(bounded, part["id"], record, corrections)
        correct_reading(bounded, for_part)
        applied += for_part
        gathered += replace_references(join_definitions(bounded), part.get("substitutions", ()))
    require_applied(key, corrections, applied)

    for insert in record.get("inserts", ()):
        position = locate(gathered, insert["before"], insert.get("occurrence", 1))
        foreign = sources.lines(insert["id"])
        gathered[position:position] = foreign[locate(foreign, insert["first_line"], 1):locate(foreign, insert["end_line"], 1)]
    return gathered


def annex_ranges(own, closing, annexes):
    """Where each annex starts and ends. They follow the closing of the law, in the order of the record.

    Without an ending line of its own, an annex ends where the next one starts.
    """
    endings = [annex["first_line"] for annex in annexes[1:]] + [None]
    for annex, following in zip(annexes, endings):
        start = closing + locate(own[closing:], annex["first_line"], 1)
        end = annex.get("end_line", following)
        closing = start + 1 + locate(own[start + 1:], end, 1) if end else len(own)
        yield start, closing


def join_text(previous, line):
    """Join two lines. The hyphen that split a word goes. That of a number or an acronym, as in «054-99-EF», stays."""
    previous, line = previous.rstrip(), line.lstrip()
    if not previous.endswith("-"):
        return f"{previous} {line}"
    return previous[:-1] + line if previous[-2:-1].isalpha() and line[:1].islower() else previous + line


def join_indented(lines, indent):
    """Join to its paragraph each line of a two-column glossary: the definition continues below itself, at that indent.

    A long term also continues below itself, on the same line as its definition and before that indent.
    """
    joined, written = [], None
    for number, text in lines:
        cells = INDENTED_CELLS.fullmatch(text)
        continues_term = (
            cells and written is not None and cells.start("definition") >= indent
            and ":" in joined[written][1] and ":" not in cells["term"] and not cells["definition"].startswith(":")
        )
        if written is not None and text.strip() and len(text) - len(text.lstrip()) >= indent:
            joined[written] = joined[written][0], join_text(joined[written][1], text)
        elif continues_term:
            line, previous = joined[written]
            term, _, definition = previous.partition(":")
            joined[written] = line, f"{join_text(term, cells['term'])} : {join_text(definition.lstrip(), cells['definition'])}"
        else:
            joined.append((number, text))
            if text.strip():
                written = len(joined) - 1
    return joined


def join_definitions(lines):
    """Join in one paragraph each row of a glossary that SPIJ prints cell by cell: «ANP», «:» and the definition.

    The capture advances BETWEEN_CELLS lines from one cell to the next. The row starts in its first cell, which can
    be a numeral, and the definition continues at BETWEEN_LINES, unless another row starts there.
    """
    written = [(position, text.strip()) for position, (_, text) in enumerate(lines) if text.strip()]
    places = [int(lines[position][0].rsplit(":", 1)[1]) for position, _ in written]
    advances = [following - previous for previous, following in pairwise(places)] + [0]

    joined = list(lines)
    next_row = 0
    for i in range(1, len(written) - 1):
        separator = SEPARATORS.get(written[i][1])
        if separator is None or advances[i - 1:i + 1] != [BETWEEN_CELLS, BETWEEN_CELLS]:
            continue

        start, end = i - 1, i + 1
        while start > next_row and advances[start - 1] == BETWEEN_CELLS:
            start -= 1
        while (
            advances[end] in BETWEEN_LINES and advances[end + 1] != BETWEEN_CELLS
            and not OPENS_PARAGRAPH.match(written[end + 1][1])
        ):
            end += 1
        next_row = end + 1

        term = " ".join(text for _, text in written[start:i])
        definition = reduce(join_text, (text for _, text in written[i + 1:end + 1]))
        for position, _ in written[start:end + 1]:
            joined[position] = lines[position][0], ""
        first = written[start][0]
        joined[first] = lines[first][0], f"{term}{separator}{definition}"
    return joined


def annexes(record, texts=None):
    """The identifier of each annex, by the line of its heading."""
    identified = {}
    for part in record["captures"]:
        if "annexes" not in part:
            continue
        own = sources.lines(part["id"], (texts or {}).get(part["id"]))
        closing = locate(own, part["end_line"], part.get("end_occurrence", 1))
        for annex, (start, _) in zip(part["annexes"], annex_ranges(own, closing, part["annexes"])):
            identified[own[start][0]] = annex["unit"]
    return identified


def additions(record, lines):
    blocks = record.get("additions", {})
    if not blocks:
        return

    by_line = {
        line: (position, grammar.compact(text))
        for position, (line, text) in enumerate(lines)
    }
    for start, block in blocks.items():
        end, key = block["annotation"], block["act"]
        first, heading = by_line[start]
        last, text = by_line[end]
        division = grammar.DIVISION.match(heading) or grammar.LOOSE_DIVISION.match(heading)
        note = grammar.ANNOTATION.match(text)
        act = a.read_act(note[2], commencements()) if note else None

        if (
            first >= last or not division or not note or not re.search("incorporad|adicionad|incluid", note[2].lower())
            or not act or act.id != key or not act.dated
            or acts()[key]["publication"] != act.publication.isoformat()
        ):
            raise ValueError(f"addition without a verified heading or annotation: {start}, {end}")
        require_https(acts()[key]["source"])
        yield start, reader.Addition(end, act)


def expand(units):
    """A range such as `143..311` names every article between those two numbers."""
    for unit in units:
        first, is_range, last = unit.partition("..")
        if not is_range:
            yield unit
            continue
        if int(first) >= int(last):
            raise ValueError(f"range of articles in reverse: {unit}")
        yield from map(str, range(int(first), int(last) + 1))


def own_starts(record):
    """The units that the law itself puts in force on a date different from the general one."""
    starts = {}
    for entry in record.get("own_starts", ()):
        require_https(entry["source"])
        if "paragraph" in entry:
            continue
        for unit in expand(entry["units"]):
            if unit in starts:
                raise ValueError(f"unit with two start dates: {unit}")
            starts[unit] = entry["start"]
    return starts


def date_paragraphs(law, record):
    """The commencement clause can delay a single paragraph of an article that is already in force."""
    units = {unit.id: unit for unit in law.units}
    starts = own_starts(record)
    for entry in record.get("own_starts", ()):
        if "paragraph" not in entry:
            continue
        for unit in entry["units"]:
            found = [
                paragraph for paragraph in units[unit].paragraphs
                if paragraph.start == starts.get(unit, record["start"]) and paragraph.text.startswith(entry["paragraph"])
            ]
            if len(found) != 1:
                raise ValueError(f"the start date does not point to a single paragraph: {unit}, {entry['paragraph']}")
            found[0].start = entry["start"]


def read(key, texts=None):
    return compose(key, instrument(key), texts)


def compose(key, record, texts=None):
    lines = lines_of(key, record, texts)
    if record.get("footnotes"):
        lines = list(footnotes.remove(lines, record["start"], commencements()))
    if record.get("origins"):
        lines = origins.remove(lines)
    lines = titles.remove_stops(lines, record)

    law = reader.Reader(
        record["start"],
        record.get("base_act", key),
        commencements(),
        record.get("sections", ()),
        law_folder.entries(key, "decisions"),
        edition=record.get("is_edition", False),
        acts=acts_for(key),
        additions=dict(additions(record, lines)),
        starts=own_starts(record),
        repeated=record.get("repeated_numbers", ()),
        tables=record.get("printed_tables", ()),
        quoted=record.get("quoted_articles", ()),
        without_final_stop=record.get("without_final_stop", ()),
        labels=record.get("labels", ()),
        annexes=annexes(record, texts),
    ).read(lines)

    date_paragraphs(law, record)
    amendments.apply(law, law_folder.entries(key, "amendments"), acts())
    if declared := law_folder.read(key, "tables"):
        add_tables(law, key, record, declared, texts)
    return law


def add_tables(law, key, record, declared, texts):
    capture = sources.lines(declared["capture"], (texts or {}).get(declared["capture"]))
    correct_reading(capture, declared["corrections"])
    base = a.Act(record.get("base_act", key), None, record["start"])
    tables.add(law, declared, acts(), base, capture)


@cache
def reading(key):
    return read(key)


def version_on(versions, day):
    return next((version for version in reversed(versions) if version["start"] <= day), None)


def commencement_notice(versions, day):
    for version in versions:
        for key in version["acts"]:
            for commencement in commencement_clauses(key):
                if commencement["not_before"] <= day < commencement["start"] == version["start"]:
                    return (
                        f"{key} was published before this date and is in force since {commencement['start']}: "
                        f"«{commencement['clause']}». The last text in force is shown."
                    )
    return None


def commencement_clauses(key):
    """The general clause of an act and those that set another date for some of its units."""
    commencement = acts().get(key, {}).get("commencement")
    return (commencement, *commencement.get("separate_starts", ())) if commencement else ()


def territorial_notices(keys, unit):
    """The acts whose date for the unit holds only in a part of the territory."""
    for key in keys:
        for commencement in commencement_clauses(key):
            governs_unit = "units" not in commencement or unit in commencement["units"]
            if "territory" in commencement and governs_unit:
                yield (
                    f"{key} is in force since {commencement['start']} only in {commencement['territory']}. "
                    f"{commencement['rest']} Source: {commencement['source']}"
                )


def title(unit):
    if unit.kind == "article" and unit.id.startswith("TP-"):
        return f"{unit.heading} del Título Preliminar"
    if unit.kind == "annex" or unit.kind == "article" and unit.section is None:
        return unit.heading
    if unit.kind == "division":
        return ", ".join(f"{LABELS[kind]} {number.upper()}" for kind, number in unit.path)
    if unit.kind == "section":
        return {"PREAMBULO": "Preámbulo", "DECLARACION": "Declaración"}.get(unit.heading, unit.heading)
    section = unit.section.replace("-", " ")
    label = "Disposiciones" if section.partition(" ")[0].endswith("s") else "Disposición"
    ordinal = unit.heading.strip(" .-").capitalize()
    return f"{label} {section}. {ordinal}" if ordinal else f"{label} {section}"


def evidence(law, unit, version):
    by_act = [
        change for change in law.changes
        if change.unit in {unit.id, "block"} and change.act.id in version["acts"]
    ]
    # An act can change the same unit on two dates: each version cites only its own.
    changes = [change.line for change in by_act if change.act.start == version["start"]] or [change.line for change in by_act]
    texts = [
        paragraph.line
        for paragraph in unit.paragraphs
        if paragraph.start == version["start"] and paragraph.act in version["acts"] and not paragraph.is_title
    ]
    found = list(dict.fromkeys(changes + texts[:1]))
    if not found:
        raise ValueError(f"version without evidence: {unit.id} since {version['start']}")
    return found
