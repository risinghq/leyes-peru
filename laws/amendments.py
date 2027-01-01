"""Changes that the capture announces without their text, or that are later than it, read from their publication."""

import re
from dataclasses import replace

from laws import acts as a
from laws import grammar, sources, units
from laws.reader import UNCONSTITUTIONAL, UNDELIMITED_RULING

WITHOUT_TEXT = "modificación anunciada sin su texto"
# The text layer of El Peruano separates «fi» and «fl» from the rest of the word: «certifi cación».
LIGATURE = re.compile(r"(?<=f[il])(?<![Ww]ifi)(?<![Ww]i-fi) (?=[a-záéíóúñ])")
LOOSE_NUMBER = re.compile(r"^\s*[\"“]?\s*\d+-[A-ZÑ]\.\s*")


def apply(law, amendments, acts):
    by_id = {unit.id: unit for unit in law.units}
    attended, rulings_read = set(), set()
    for amendment in amendments:
        key = amendment["act"]
        if "after" in amendment:
            unit = create_unit(law, by_id, amendment)
        else:
            unit = by_id[amendment["unit"]]

        if "strike" in amendment:
            act = registered(key, acts[key])
            rulings_read.add(amendment["note"])
        elif amendment.get("without_note"):
            act = later_act(law, key, acts[key])
        elif amendment.get("partly_noted"):
            act = noted_act(law, unit, key, acts[key], amendment.get("note"))
        else:
            announcements, act = announced_act(law, unit, amendment, acts[key])
            attended.update(announcement.annotation for announcement in announcements)

        for line, verb in carry_out(law, unit, amendment, act, acts[key]):
            law.changes.append(units.Change(unit.id, line, verb, act))
    law.issues[:] = [
        p for p in law.issues
        if not (p.reason == WITHOUT_TEXT and p.annotation in attended)
        and not (p.reason == UNDELIMITED_RULING and p.line in rulings_read)
    ]


def carry_out(law, unit, amendment, act, record):
    """Apply the amendment and return the line that proves each change, with its verb."""
    if "strike" in amendment:
        removal = amendment["strike"]
        current = units.paragraphs_on(unit, act.start)
        paragraph = current[position_of(current, removal["paragraph"])]
        if "phrases" in removal:
            units.strike_phrases(unit, paragraph, removal["phrases"], act, removal.get("notice", ""))
        else:
            close([paragraph], act)
        return [(note_line(law, amendment["note"], act.id), UNCONSTITUTIONAL)]
    if "restore" in amendment:
        return [(line, "modificado") for line in restore(unit, amendment["restore"], act)]

    printing = publication(record["capture"])
    if "awaiting_regulation" in amendment:
        line, text = printing[amendment["line"] - 1]
        law.issues.append(
            units.Issue(unit.id, line, amendment["awaiting_regulation"], grammar.compact(text), units.AWAITING_REGULATION)
        )
        return []
    if amendment.get("repeal"):
        close(units.paragraphs_on(unit, act.start), act)
        return [(printing[amendment["line"] - 1][0], "derogado")]
    return rewrite(unit, amendment, act, printing)


def rewrite(unit, amendment, act, printing):
    if amendment.get("whole_unit"):
        close(units.paragraphs_on(unit, act.start), act)

    changes = []
    for stretch in amendment["passages"]:
        corrected = publication(stretch["corrected"]) if "corrected" in stretch else printing
        new = transcribe(corrected, stretch, act, amendment.get("renumber"))
        substitute(unit, act, stretch, new)
        modifies = amendment.get("whole_unit") or "start" in stretch or stretch.get("is_title")
        changes.append((new[0].line, "modificado" if modifies and "after" not in amendment else "incorporado"))
    return changes


def restore(unit, annulled, act):
    """Close the text that the annulled act gave and put back, in its place, the text that it had replaced."""
    close([paragraph for paragraph in unit.paragraphs if paragraph.act == annulled and not paragraph.end], act)

    restored, paragraphs = [], []
    for paragraph in unit.paragraphs:
        paragraphs.append(paragraph)
        if paragraph.end_act == annulled:
            copy = replace(paragraph, start=act.start, act=act.id, end=None, end_act=None)
            restored.append(copy)
            paragraphs.append(copy)
    if not restored:
        raise ValueError(f"the unit has no text to restore: {annulled}, {unit.id}")

    unit.paragraphs[:] = paragraphs
    return [paragraph.line for paragraph in restored]


def publication(capture):
    if not sources.source(capture)["official"]:
        raise ValueError(f"the amendment requires an official publication: {capture}")
    return sources.lines(capture)


def create_unit(law, by_id, amendment):
    """Open an article, a division or a disposition after the unit that `after` names."""
    key, previous = amendment["unit"], by_id[amendment["after"]]
    if key in by_id:
        raise ValueError(f"the amendment adds a unit that already exists: {key}")

    line = f'{amendment["act"]}:{amendment["passages"][0]["lines"][0]}'
    if "division" in amendment:
        kind, number = amendment["division"]
        path = (*(division for division in previous.path if division[0] != kind), (kind, number))
        unit = units.Unit(key, "division", line, path, previous.section, f"{kind} {number}".upper())
    elif previous.kind == "disposition":
        ordinal = key.removeprefix(f"{previous.section}-").replace("-", " ").capitalize()
        unit = units.Unit(key, "disposition", line, previous.path, previous.section, ordinal)
    else:
        unit = units.Unit(key, "article", line, previous.path, previous.section, f"Artículo {key}")
    by_id[key] = unit
    law.units.insert(law.units.index(previous) + 1, unit)
    return unit


def later_act(law, key, record):
    """Date from the catalog an act that the capture does not annotate because it is older."""
    if any(note.act == key for unit in law.units for note in unit.notes):
        raise ValueError(f"the capture annotates the act that the amendment declares without a note: {key}")
    return registered(key, record)


def noted_act(law, unit, key, record, note=None):
    """The act that the capture already annotates, in the unit or on the line `note`, even if it omits part of the change."""
    for change in law.changes:
        is_noted = change.line == note if note else change.unit == unit.id
        if is_noted and change.act.id == key:
            return change.act

    # A note without a verb of change, such as «se reajustará de la siguiente manera», still gives the act and its day.
    commencements = {key: record["commencement"]["start"]} if "commencement" in record else {}
    for mention in unit.notes:
        act = a.read_act(mention.text, commencements) if mention.act == key else None
        if act and act.publication.isoformat() == record["publication"]:
            return act
    raise ValueError(f"the capture does not annotate the act of the amendment in the unit: {key}, {unit.id}")


def registered(key, record):
    return a.registered_act(key, record["publication"], record.get("commencement", {}).get("start"))


def note_line(law, line, key):
    if not any(note.line == line and note.act == key for unit in law.units for note in unit.notes):
        raise ValueError(f"the capture does not annotate the act on the given line: {key}, {line}")
    return line


def announced_act(law, unit, amendment, record):
    """The annotation that announces the change, in the unit itself or on the line that `note` gives."""
    key = amendment["act"]
    if "note" in amendment:
        notes = {note.line: note for other in law.units for note in other.notes if note.line == amendment["note"]}
    else:
        notes = {note.line: note for note in unit.notes if note.act == key}
    announcements = [p for p in law.issues if p.line in notes and p.reason == WITHOUT_TEXT]

    commencements = {key: record["commencement"]["start"]} if "commencement" in record else {}
    read = {a.read_act(notes[p.line].text, commencements) for p in announcements}
    if len(read) != 1:
        raise ValueError(f"the amendment has no single date in the capture: {key}, {unit.id}")
    act = read.pop()
    if not act or act.id != key or not act.dated or act.publication.isoformat() != record["publication"]:
        raise ValueError(f"the amendment does not match the published act: {key}, {unit.id}")
    return announcements, act


def transcribe(printing, stretch, act, renumbering):
    first, last = stretch["lines"]
    if not 1 <= first <= last <= len(printing):
        raise ValueError(f"range outside the publication: {act.id}, {first}-{last}")
    lines = [(line, LIGATURE.sub("", grammar.compact(text))) for line, text in printing[first - 1:last] if text.strip()]
    if stretch.get("join"):
        lines = join(lines)

    is_title = stretch.get("is_title", False)
    new = []
    for line, text in lines:
        body = clean_title(line, text) if is_title else clean_paragraph(text)
        if renumbering:
            old_number, new_number = renumbering
            body = re.sub(rf"^{re.escape(old_number)}(?=\.\d|\))", new_number, body)
        if body:
            new.append(units.Paragraph(body, act.start, act.id, is_title=is_title, line=line))

    if not new:
        raise ValueError(f"empty range in the publication: {act.id}, {first}-{last}")
    if "numbered_items" in stretch:
        number_paragraphs(new, stretch["numbered_items"])
    return new


def join(lines):
    """Join the lines that the PDF split: only a label, such as «a)» or «63.1», opens a paragraph."""
    joined = []
    for line, text in lines:
        if joined and grammar.label(text) is None:
            joined[-1] = (joined[-1][0], f"{joined[-1][1]} {text}")
        else:
            joined.append((line, text))
    return joined


def clean_title(line, text):
    heading = grammar.ARTICLE.match(text) or LOOSE_NUMBER.match(text) or grammar.DISPOSITION.match(text)
    title = text[heading.end():] if heading else grammar.split_quotes(text)[0]
    title = title.strip().rstrip(".")
    # After the number of the article, a final parenthesis is an acronym and not the end of a paragraph.
    if not grammar.is_title(title.removesuffix(")") if heading else title, maximum=300):
        raise ValueError(f"the line is not a title: {line}")
    return title


def clean_paragraph(text):
    """Remove the quotes of the quotation and the heading that the publication prints on the same line."""
    body, _, _ = grammar.split_quotes(text)
    division = grammar.DIVISION.match(body)
    if division and division[3]:
        return division[3]
    disposition = grammar.DISPOSITION.match(body)
    if disposition:
        return body[disposition.end():]
    return grammar.ARTICLE.sub("", body, count=1)


def number_paragraphs(paragraphs, numerals):
    """Put the numbers of the ordered text before the paragraphs that the publication leaves without one."""
    if len(paragraphs) != len(numerals):
        raise ValueError(f"the amendment numbers {len(numerals)} paragraphs and the publication has {len(paragraphs)}")
    for paragraph, numeral in zip(paragraphs, numerals):
        paragraph.text = f"{numeral} {paragraph.text}"


def position_of(current, prefix):
    matching = [i for i, paragraph in enumerate(current) if paragraph.text.startswith(prefix)]
    if len(matching) != 1:
        raise ValueError(f"the amendment requires a single paragraph that begins: {prefix}")
    return matching[0]


def substitute(unit, act, stretch, new):
    current = units.paragraphs_on(unit, act.start)
    if stretch.get("is_title"):
        close([paragraph for paragraph in current if paragraph.is_title], act)
        unit.paragraphs[0:0] = new
        return

    end = position_of(current, stretch["end"]) if "end" in stretch else len(current)
    start = position_of(current, stretch["start"]) if "start" in stretch else end
    if start > end:
        raise ValueError(f"limits out of order in the amendment: {act.id}, {unit.id}")
    close(current[start:end], act)
    index = unit.paragraphs.index(current[start]) if start < len(current) else len(unit.paragraphs)
    unit.paragraphs[index:index] = new


def close(paragraphs, act):
    if any(paragraph.start >= act.start or paragraph.end for paragraph in paragraphs):
        raise ValueError(f"the amendment overlaps another interval: {act.id}")
    for paragraph in paragraphs:
        paragraph.end, paragraph.end_act = act.start, act.id
