"""The act that an annotation names, the day it was published and the day it takes effect."""

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

from laws.grammar import slug

MONTHS = {
    name: number
    for number, name in enumerate(
        "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1
    )
} | {"setiembre": 9}

PUBLICATION = re.compile(
    r"publicad[oa]s?\s*(?:en el diario oficial\s*(?:El Peruano)?,?\s*)?(?:el|con fecha)?\s*"
    r"(\d{1,2})\s*(?:de\s+)?([a-záéíóú]+)\s*(?:del?\s+)?(\d{4})",
    re.IGNORECASE,
)
NUMERIC_PUBLICATION = re.compile(r"publicad[oa]s?\s*(?:el)?\s*(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})", re.IGNORECASE)
ACT = re.compile(
    r"(Decreto Legislativo|Decreto de Urgencia|Decreto Ley|Decreto Supremo|Ley|Expediente|\bExp\.|"
    r"Resoluci[óo]n(?: Administrativa| Ministerial| Legislativa| SBS| de Superintendencia)?)"
    r"(?: del? (?:la )?Superintenden(?:te|cia) Nacional de los Registros P[úu]blicos)?"
    r"s?\s*(?:N\s*[°ºo.]*\s*)?(\d[0-9A-Z./-]*)",
    re.IGNORECASE,
)

RULING_CLARIFICATION = re.compile(r"\baclaratoria\s+del\s+expediente\b", re.IGNORECASE)
"""A clarification is published on another day than its ruling, so it is an act of its own."""

SBS_RESOLUTION = re.compile(r"^resolucion-sbs-0*(\d+-\d{4})(?:-sbs)?$")
"""SPIJ writes the same resolution with or without leading zeros, and sometimes repeats the acronym at the end."""

COMMENCES = r"(?:\bentr(?:a|ó|ará|an|aron|arán)\s+en\s+vig(?:encia|or)|\brigen?|\bvigentes?)(?:(?!\bhasta\b)[^,.;(]){0,40}?"
COMMENCEMENT_DATE = re.compile(
    COMMENCES + r"(?<!\d)(\d{1,2})\s*(?:de\s+)?([a-z]+)\s+(?:del?\s+)?(\d{4})(?!\d)", re.IGNORECASE
)
NUMERIC_COMMENCEMENT_DATE = re.compile(COMMENCES + r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?!\d)", re.IGNORECASE)
FIRST_DAY_OF_NEXT_MONTH = re.compile(
    COMMENCES + r"primer\s+d[íi]a\s+(?:calendario\s+)?del\s+mes\s+siguiente\s+(?:al?|del?)(?:\s+la)?(?:\s+de)?(?:\s+su)?\s+publicaci[óo]n",
    re.IGNORECASE,
)
TERM_IN_DAYS = re.compile(
    r"en\s+vig(?:encia|or)\b[^.;(]{0,40}?\s+(?:a\s+(?:partir\s+de\s+)?los|en\s+un\s+plazo\s+de)\s+"
    r"(?:[a-z ]*\((\d+)\)|(\d+)(?:\s*\([a-z ]+\))?|(quince|treinta|sesenta|noventa))\s+d[íi]as(?!\s+h[áa]biles)"
    r"[^.;]{0,60}?\s+(?:de|desde|a)\s+(?:su|la(?:\s+fecha\s+de)?(?:\s+su)?)\s+publicaci[óo]n",
    re.IGNORECASE,
)
TERM_IN_MONTHS = re.compile(r"en\s+vig(?:encia|or)\s+a\s+los\s+[a-z]+\s+\((\d+)\)\s+meses\s+de\s+publicada\b", re.IGNORECASE)
DAYS_IN_WORDS = {"quince": 15, "treinta": 30, "sesenta": 60, "noventa": 90}
CONSTITUTION_OF_1979 = date(1980, 7, 28)
CONSTITUTION_OF_1993 = date(1993, 12, 31)
NEXT_DAY = re.compile(r"d[íi]a\s+siguiente\s+(?:de|a)\s+su\s+publicaci[óo]n", re.IGNORECASE)
MENTIONS_COMMENCEMENT = re.compile(r"\bentr(?:a|ó|ará|an|aron|arán|en)\s+en\s+vig(?:encia|or)\b|\ben\s+vigencia\s+desde\b|\bvigentes?\s+a\s+(?:los?|partir)\b", re.IGNORECASE)
COMMENCES_BY_DECREE = re.compile(
    r"\bvigencia (?:a partir del día siguiente de la publicación del decreto supremo que"
    r"|al día siguiente de la publicación de su reglamento)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Act:
    id: str
    publication: date
    start: str
    dated: bool = True


def publication_date(text):
    found = PUBLICATION.search(text)
    if found and found[2].lower() in MONTHS:
        return date(int(found[3]), MONTHS[found[2].lower()], int(found[1])), found.start()

    found = NUMERIC_PUBLICATION.search(text)
    if found is None:
        return None, None
    year = int(found[3])
    if year < 100:
        year += 1900 if year > 30 else 2000
    return date(year, int(found[2]), int(found[1])), found.start()


def act_id(kind, number):
    kind = "Expediente" if kind.lower() == "exp." else kind
    key = f"{slug(kind)}-{slug(number)}"
    return SBS_RESOLUTION.sub(r"resolucion-sbs-\1", key)


def announced_start(text, publication):
    day = COMMENCEMENT_DATE.search(text)
    if day and day[2].lower() in MONTHS:
        return date(int(day[3]), MONTHS[day[2].lower()], int(day[1])).isoformat()

    day = NUMERIC_COMMENCEMENT_DATE.search(text)
    if day:
        return date(int(day[3]), int(day[2]), int(day[1])).isoformat()

    if FIRST_DAY_OF_NEXT_MONTH.search(text):
        return add_months(publication.replace(day=1), 1).isoformat()

    term = TERM_IN_DAYS.search(text)
    if term:
        days = int(term[1] or term[2] or DAYS_IN_WORDS[term[3].lower()])
        return (publication + timedelta(days=days)).isoformat()

    term = TERM_IN_MONTHS.search(text)
    if term:
        return add_months(publication, int(term[1])).isoformat()
    return (publication + timedelta(days=1)).isoformat() if NEXT_DAY.search(text) else None


def add_months(day, months):
    """The same day of the target month, or its last day when that month is shorter."""
    years, month = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def ordinary_start(key, publication):
    """The day an act without a clause of its own takes effect, under the Constitution in force when it was published."""
    is_law = key.startswith(("ley-", "decreto-legislativo-", "decreto-ley-"))
    days = 16 if is_law and CONSTITUTION_OF_1979 <= publication < CONSTITUTION_OF_1993 else 1
    return (publication + timedelta(days=days)).isoformat()


def registered_act(key, publication, start=None):
    day = date.fromisoformat(publication)
    return Act(key, day, start or ordinary_start(key, day))


def read_act(text, commencements):
    publication, position = publication_date(text)
    if publication is None:
        return None
    acts = ACT.findall(text[:position])
    if not acts:
        return None
    key = act_id(*acts[-1])
    if RULING_CLARIFICATION.search(text[:position]):
        key += "-aclaracion"
    start = commencements.get(key) or announced_start(text, publication)
    dated = start is not None or not MENTIONS_COMMENCEMENT.search(text)
    return Act(key, publication, start or ordinary_start(key, publication), dated)
