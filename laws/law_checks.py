"""The review queue of each law and the rules that its reading must meet."""

import re
from collections import Counter

from laws import calendar, comparison, compilation, grammar, publications, residual_force, suspensions, units
from laws.law_texts import unit_of

REVIEW_STATES = (units.TO_REVIEW, units.UNDATED, units.AWAITING_REGULATION, units.NO_EFFECT)
REVIEW_FIELDS = {"unidad": "unit", "estado": "state", "linea": "line", "motivo": "reason", "anotacion": "annotation"}


def review_count(key):
    tally = Counter(issue.state for issue in compilation.reading(key).issues)
    return [tally[state] for state in REVIEW_STATES]


def queue(key):
    rows = ["\t".join(REVIEW_FIELDS)]
    for issue in compilation.reading(key).issues:
        fields = (getattr(issue, field) for field in REVIEW_FIELDS.values())
        rows.append("\t".join(" ".join(field.split()) for field in fields))
    return "\n".join(rows) + "\n"


def derived(key):
    files = {f"revision/{key}.tsv": queue(key)}
    if comparison.has_reference(key):
        files[f"revision/{key}-contraste.tsv"] = comparison.table(key)
    return files


def lacks_text(unit):
    """An article that another law adds can have no text yet. The rest always have it."""
    return unit.kind in ("articulo", "disposicion") and not unit.paragraphs and not unit.pending_addition


def born_with(unit, key):
    return bool(unit.paragraphs) and unit.paragraphs[0].act == key


def check_numbering(key, articles):
    """The law has the articles from 1 to its count, except the omitted ones. A higher one is of the law that it quotes."""
    record = compilation.instrument(key)
    numbers = [str(number) for number in range(1, record["articulos"] + 1)]
    omitted = set(compilation.expand(record.get("articulos_omitidos", ())))
    read = {unit.id for unit in articles}

    if missing := [number for number in numbers if number not in read | omitted]:
        raise ValueError(f"articles missing from {key}: {missing[:5]}")
    if found := sorted(omitted & read):
        raise ValueError(f"articles of {key} declared as omitted and read: {found[:5]}")
    own = [unit.id for unit in articles if unit.id.isdigit() and born_with(unit, key)]
    if foreign := [number for number in own if number not in numbers]:
        raise ValueError(f"articles of {key} above its count, perhaps quoted from another law: {foreign[:5]}")


def disposition_number(unit):
    return grammar.ordinal_number(unit.id.removeprefix(unit.section or ""))


def shares_number(unit):
    """«Primera-A» and a disposition with a repeated number follow another of the same number."""
    return unit.id.endswith("-repetido") or re.search(r"-[a-h]$", unit.id) is not None


def next_ordinal(number, omitted):
    following = number + 1
    while following in omitted:
        following += 1
    return following


def check_dispositions(key, dispositions):
    """In each section the ordinals rise one by one. A jump hides a disposition, or shows one of the law that this one quotes."""
    omitted = compilation.instrument(key).get("disposiciones_omitidas", {})
    last_numbers = {}

    for unit in filter(disposition_number, dispositions):
        number, previous = disposition_number(unit), last_numbers.get(unit.section, 0)
        repeats = number == previous and shares_number(unit)
        if not repeats and number != next_ordinal(previous, omitted.get(unit.section, ())):
            raise ValueError(f"disposition of {key} out of order, perhaps quoted from another law: {unit.id} ({unit.line})")
        last_numbers[unit.section] = number


def check_acts_without_publication(key):
    given = publications.paragraphs_by_act(key) if comparison.acts_without_publication(key) else {}
    for act in comparison.acts_without_publication(key):
        if act not in given:
            raise ValueError(f"{key} declares without publication an act that gave it no text: {act}")
        if archived := publications.archived(act):
            raise ValueError(f"{key} declares without publication an archived act: {act} is in {archived}")


def check_law(key):
    record = compilation.instrument(key)
    articles = [unit for unit in compilation.reading(key).units if unit.kind == "articulo"]
    check_numbering(key, articles)
    check_dispositions(key, [unit for unit in compilation.reading(key).units if unit.kind == "disposicion"])
    if empty := [unit.id for unit in compilation.reading(key).units if lacks_text(unit)]:
        raise ValueError(f"units of {key} with a title and no text, because a paragraph has no final stop: {empty[:5]}")
    if record["estado"] == "verificado" and compilation.reading(key).to_review:
        raise ValueError(f"{key} is marked as verified and keeps unresolved annotations")
    if record["estado"] == "verificado" and not comparison.has_reference(key):
        raise ValueError(f"{key} is marked as verified and has no reference text")
    if record["estado"] == "verificado" and comparison.undecided(key):
        raise ValueError(f"{key} is marked as verified and keeps undecided differences")
    check_acts_without_publication(key)
    calendar.check(key, {unit.id for unit in articles})
    residual_force.check(key, lambda identifier: units.versions(unit_of(key, identifier)))
    suspensions.check(key, compilation.reading(key).units)
