"""Repealed articles that still apply until another law takes effect in each judicial district.

The versions of the article record its repeal. This records until when its last
text applies, according to the calendar of the law that replaces it.
"""

from laws import calendar, law_folder
from laws.corpus import require_https


def rule(key, unit):
    record = law_folder.read(key, "residual-force")
    return record if record and unit in record["units"] else None


def pending_districts(record, day):
    districts = calendar.calendar(record["replacement"])["districts"]
    return [district for district in districts if district["start"] > day]


def applies(key, unit, day):
    record = rule(key, unit)
    return record is not None and record["start"] <= day and bool(pending_districts(record, day))


def last_text(versions, day):
    return next(version for version in reversed(versions) if version["start"] <= day and version["text"])


def notices(key, unit, day, name=None):
    record = rule(key, unit)
    yield (
        f'Article repealed since {record["start"]} by {record["act"]}, which still applies: '
        f'«{record["clause"]}». Its last text is shown. {record["source"]}'
    )
    pending = pending_districts(record, day)
    if name is None:
        total = len(calendar.calendar(record["replacement"])["districts"])
        yield f"On this date it applies in {len(pending)} of {total} judicial districts. Give one with --district."
        return

    district = calendar.find_district(record["replacement"], name)
    state = "It applies" if district in pending else "It no longer applies"
    preposition = "until" if district in pending else "since"
    yield f'{state} in {district["name"]} {preposition} {district["start"]}, by {district["act"]}: {district["source"]}'


def check(key, versions):
    """Check that each article of the rule exists and was repealed on the date that the rule gives."""
    record = law_folder.read(key, "residual-force")
    if record is None:
        return
    require_https(record["source"])
    calendar.calendar(record["replacement"])
    for unit in record["units"]:
        last = versions(unit)[-1]
        if last["text"] or last["start"] != record["start"]:
            raise ValueError(f"article of {key} with residual force that was not repealed on {record['start']}: {unit}")
