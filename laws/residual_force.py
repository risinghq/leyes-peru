"""Repealed articles that still apply until another law takes effect in each judicial district.

The versions of the article record its repeal. This records until when its last
text applies, according to the calendar of the law that replaces it.
"""

from laws import calendar, law_folder
from laws.corpus import require_https


def rule(key, unit):
    record = law_folder.read(key, "ultractividad")
    return record if record and unit in record["unidades"] else None


def pending_districts(record, day):
    districts = calendar.calendar(record["reemplazo"])["distritos"]
    return [district for district in districts if district["desde"] > day]


def applies(key, unit, day):
    record = rule(key, unit)
    return record is not None and record["desde"] <= day and bool(pending_districts(record, day))


def last_text(versions, day):
    return next(version for version in reversed(versions) if version["desde"] <= day and version["texto"])


def notices(key, unit, day, name=None):
    record = rule(key, unit)
    yield (
        f'Article repealed since {record["desde"]} by {record["acto"]}, which still applies: '
        f'«{record["clausula"]}». Its last text is shown. {record["fuente"]}'
    )
    pending = pending_districts(record, day)
    if name is None:
        total = len(calendar.calendar(record["reemplazo"])["distritos"])
        yield f"On this date it applies in {len(pending)} of {total} judicial districts. Give one with --district."
        return

    district = calendar.find_district(record["reemplazo"], name)
    state = "It applies" if district in pending else "It no longer applies"
    preposition = "until" if district in pending else "since"
    yield f'{state} in {district["nombre"]} {preposition} {district["desde"]}, by {district["acto"]}: {district["fuente"]}'


def check(key, versions):
    """Check that each article of the rule exists and was repealed on the date that the rule gives."""
    record = law_folder.read(key, "ultractividad")
    if record is None:
        return
    require_https(record["fuente"])
    calendar.calendar(record["reemplazo"])
    for unit in record["unidades"]:
        last = versions(unit)[-1]
        if last["texto"] or last["desde"] != record["desde"]:
            raise ValueError(f"article of {key} with residual force that was not repealed on {record['desde']}: {unit}")
