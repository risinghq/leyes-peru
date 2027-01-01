"""List the clauses with which a law sets its own start or end and that its record does not answer.

The comparison with the publication does not see these errors: the text agrees even if the date is wrong. What the
command prints is a hint, decided by reading the law. A start is registered with `start` or `own_starts`, an end in
`suspensions.json`, and what has no certain date in `notice`.

A "mismatch" is a law that changes another on a day when no part of it starts. The date of the change is
registered in the `commencement` of the act.

An "ignored clause" belongs to an act that says it starts the day after its publication and whose change is placed
on another day. Between 1980 and 1993 a law without a clause started on the sixteenth day, which is what applies
if the act does not register its own.
"""

import argparse
import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta

from laws import compilation, law_folder, publications, sources

PHRASE = r"[^.;]"
AMOUNT = r"(?:\S+ ){1,4}(?:días|meses|años?)"
ENTERS = r"(?:entran?|entrarán?|entren?) en (?:vigencia|vigor)"
IS_IN_FORCE = rf"(?:{ENTERS}|(?:rigen?|regirán?)|(?:tienen?|tendrán?) (?:vigencia|vigor)|(?:está|estará)n? vigentes?)"
MOMENT = rf"(?:a partir de|desde|el (?:\d|primero|día)|al (?:día|mes|año)|a los|luego de|transcurrid|{AMOUNT})"
# A start tied to an event, such as the approval of the regulation. It is only searched after «entra en vigencia»,
# because «rige con» means something else.
EVENT = r"(?:a la|al|con|cuando|en (?:un|el)|una vez|conjuntamente|simultáneamente)"
TERM = rf"(?:hasta|durante|temporal|por (?:un|el) (?:período|periodo|plazo|término)|por {AMOUNT}|desde [^.;]{{1,120}} hasta)"

START = re.compile(rf"{PHRASE}{{0,90}}\b(?:{IS_IN_FORCE},? {MOMENT}|{ENTERS},? {EVENT}\b){PHRASE}{{0,160}}", re.I)
START_BEFORE_ITS_VERB = re.compile(rf"\b(?:a partir de|una vez que){PHRASE}{{0,100}}?\b{ENTERS}{PHRASE}{{0,160}}", re.I)
END = re.compile(rf"{PHRASE}{{0,90}}\b{IS_IN_FORCE},? {TERM}{PHRASE}{{0,160}}", re.I)
ORDINARY_START = re.compile(r"día siguiente (?:al )?de (?:la fecha de )?(?:su |la )?publicaci|día siguiente de publicad", re.I)
PUBLICATION_OF_ANOTHER_ACT = re.compile(
    r"publica\S* (?:[^,.;]{0,60} )?(?:del?|su|el|la|los) (?:\S+ )?(?:reglament|decreto supremo|resoluci)", re.I
)
EXCEPTION = re.compile(r"\b(?:except|excepci|salvo\b)", re.I)
# «A los sesenta días contados a partir del día siguiente de su publicación» is not the following day.
COUNTED_TERM = re.compile(rf"\b(?:a los|luego de|transcurrid\S+|después de) {AMOUNT}|\bcontad[oa]s? ", re.I)

KINDS_OF_ACT = {"ley": "ley", "dleg": "decreto-legislativo", "dl": "decreto-ley", "du": "decreto-de-urgencia"}
ACT_IN_A_KEY = re.compile(r"-(ley|dleg|dl|du)-(\d[\d-]*)$")


def starts_another_day(record):
    """If the law is in force since a day other than the one after its publication, its start was already read."""
    printings = record.get("comparison", {}).get("publications")
    if not printings:
        return False
    published = date.fromisoformat(sources.index()[printings[0]]["publication"])
    return date.fromisoformat(record["start"]) != published + timedelta(days=1)


def awaits_its_start(record, suspensions):
    """A law that still waits for another act is registered as suspended since its first day."""
    return any(period["start"] == record["start"] and not period.get("expiry") for period in suspensions)


def act_of(key):
    """The act that published the law, from the end of its key: `pe-ley-…-dleg-1212` is `decreto-legislativo-1212`."""
    found = ACT_IN_A_KEY.search(key)
    return f"{KINDS_OF_ACT[found[1]]}-{found[2]}" if found else None


def changes_by_others(key):
    """Each act that changed this law, with the day when the change started."""
    paragraphs = [paragraph for unit in compilation.reading(key).units for paragraph in unit.paragraphs]
    placed = {(paragraph.act, paragraph.start) for paragraph in paragraphs}
    return placed | {(paragraph.end_act, paragraph.end) for paragraph in paragraphs if paragraph.end_act}


def starting_days(record):
    return {record["start"], *(start["start"] for start in record.get("own_starts", ()))}


def mismatches(changes):
    """The laws that change another on a day when no part of them starts.

    A change to a law that is not yet in force starts on the same day as that law, and does not count.
    """
    records = compilation.instruments()
    for key, record in records.items():
        own_starts = starting_days(record)
        for changed, day in sorted(changes.get(act_of(key), ())):
            if changed != key and day not in own_starts | starting_days(records[changed]):
                yield key, record["start"], changed, day


def orders_the_following_day(act):
    """If the archived publication of the act starts it on the following day, without another start clause."""
    text = " ".join(sources.text(publications.archived(act)).split())
    found = [match[0] for match in START.finditer(text)]
    return bool(found) and all(is_only_ordinary(clause) for clause in found)


def ignored_clauses(changes):
    """The changes placed on a day that contradicts the clause of the act that made them."""
    records = compilation.instruments()
    for act, placed in sorted(changes.items()):
        archived = publications.archived(act)
        is_its_printing = archived and archived.endswith(act)
        if not is_its_printing or "commencement" in compilation.acts().get(act, {}):
            continue

        published = date.fromisoformat(sources.index()[archived]["publication"])
        following = (published + timedelta(days=1)).isoformat()
        others = [(key, day) for key, day in sorted(placed) if day != following and day not in starting_days(records[key])]
        if others and orders_the_following_day(act):
            yield from ((act, following, key, day) for key, day in others)


def clauses(key):
    """The clauses without an answer in the record, with the kind and the unit of each one."""
    record = compilation.instrument(key)
    own_act = record.get("base_act", key)
    has_notice = "notice" in record
    suspensions = law_folder.entries(key, "suspensions")
    start_is_read = has_notice or "own_starts" in record or starts_another_day(record) or awaits_its_start(record, suspensions)
    end_is_read = has_notice or bool(suspensions)

    for unit in compilation.reading(key).units:
        for paragraph in unit.paragraphs:
            if paragraph.act != own_act:
                continue
            if not start_is_read:
                yield from (("start", unit.id, text) for text in starts(paragraph.text))
            if not end_is_read:
                yield from (("end", unit.id, match[0].strip()) for match in END.finditer(paragraph.text))


def starts(text):
    """The start clauses other than the ordinary one, which is the day after the publication."""
    found = (match[0].strip() for pattern in (START, START_BEFORE_ITS_VERB) for match in pattern.finditer(text))
    return [clause for clause in found if not is_only_ordinary(clause)]


def is_only_ordinary(clause):
    """«Al día siguiente de la publicación de su reglamento» is not ordinary: the law waits for another act."""
    if any(pattern.search(clause) for pattern in (PUBLICATION_OF_ANOTHER_ACT, EXCEPTION, COUNTED_TERM)):
        return False
    return bool(ORDINARY_START.search(clause))


def review(key):
    return key, compilation.instrument(key)["start"], list(clauses(key)), changes_by_others(key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="*", metavar="KEY", help="every law if it is left out")
    requested = parser.parse_args().keys
    changes = defaultdict(set)

    with ProcessPoolExecutor() as processes:
        for key, start, found, by_others in processes.map(review, requested or list(compilation.instruments()), chunksize=8):
            for kind, unit, text in found:
                print(f"{key} | since {start} | {kind} | {unit} | {text}")
            for act, day in by_others:
                changes[act].add((key, day))

    for key, start, changed, day in mismatches(changes):
        if not requested or key in requested:
            print(f"{key} | since {start} | mismatch | {changed} | changes it since {day}")

    for act, following, key, day in ignored_clauses(changes):
        print(f"{key} | {act} | ignored clause | in force since {following} | changes it since {day}")


if __name__ == "__main__":
    main()
