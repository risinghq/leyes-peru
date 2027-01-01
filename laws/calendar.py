"""Commencement of a law that started on different dates in each judicial district.

The versions of an article say what its text was. The calendar says where that
text applied on a date.
"""

from laws import law_folder
from laws.corpus import require_https


def has_calendar(key):
    return law_folder.read(key, "calendar") is not None


def calendar(key):
    if not has_calendar(key):
        raise ValueError(f"the law has no calendar by judicial district: {key}")
    return law_folder.read(key, "calendar")


def find_district(key, name):
    districts = calendar(key)["districts"]
    for district in districts:
        names = [district["name"], *district.get("other_names", ())]
        if name.casefold() in (known.casefold() for known in names):
            return district
    known = ", ".join(sorted(district["name"] for district in districts))
    raise ValueError(f"unknown judicial district: {name}. They are: {known}")


def early_starts_on(key, unit, day):
    """The laws that already applied the unit in the whole country on that date."""
    return [
        early for early in calendar(key)["early_starts"]
        if unit in early["units"] and early["start"] <= day < early.get("end", "9999")
    ]


def matters_on(key, district, day):
    for matter in calendar(key)["subjects"]:
        start = matter["start"].get(district["name"], matter["others"])
        if start <= day:
            yield matter | {"start": start}


def notices(key, unit, day, name=None):
    if name is None and not has_calendar(key):
        return
    district = name and find_district(key, name)
    districts = calendar(key)["districts"]
    started = [record for record in districts if record["start"] <= day]

    if district in started:
        yield f'The law applies in {district["name"]} since {district["start"]}, by {district["act"]}: {district["source"]}'
    if district in started or len(started) == len(districts):
        return

    early_starts = early_starts_on(key, unit, day)
    for early in early_starts:
        scope = f' «{early["scope"]}»' if "scope" in early else ""
        yield f'The article applied in the whole country since {early["start"]}{scope}, by {early["act"]}: {early["source"]}'
    if any("scope" not in early for early in early_starts):
        return

    if district is None:
        yield (
            f"On this date the law applied in {len(started)} of {len(districts)} judicial districts. "
            "Give one with --district."
        )
        return
    yield (
        f'On this date the law did not yet apply in {district["name"]}. '
        f'It applies there since {district["start"]}, by {district["act"]}: {district["source"]}'
    )
    for matter in matters_on(key, district, day):
        yield f'It already applied «{matter["scope"]}» since {matter["start"]}, by {matter["act"]}: {matter["source"]}'


def rows(key):
    for district in calendar(key)["districts"]:
        yield district["start"], district["name"], district["act"], district["source"], district.get("note", "")


def check(key, units):
    """Check the calendar of the law. Returns the number of districts."""
    if not has_calendar(key):
        return 0
    record = calendar(key)
    names = [district["name"] for district in record["districts"]]
    if len(set(names)) != len(names):
        raise ValueError(f"repeated districts in the calendar of {key}")

    for entry in (*record["districts"], *record["subjects"], *record["early_starts"]):
        require_https(entry["source"])
    for matter in record["subjects"]:
        if unknown := set(matter["start"]) - set(names):
            raise ValueError(f"unknown districts in the calendar of {key}: {sorted(unknown)}")
    for early in record["early_starts"]:
        if unknown := set(early["units"]) - set(units):
            raise ValueError(f"unknown articles in the calendar of {key}: {sorted(unknown)}")
    return len(names)
