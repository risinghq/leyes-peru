"""Commencement of a law that started on different dates in each judicial district.

The versions of an article say what its text was. The calendar says where that
text applied on a date.
"""

from laws import law_folder
from laws.corpus import require_https


def has_calendar(key):
    return law_folder.read(key, "calendario") is not None


def calendar(key):
    if not has_calendar(key):
        raise ValueError(f"the law has no calendar by judicial district: {key}")
    return law_folder.read(key, "calendario")


def find_district(key, name):
    districts = calendar(key)["distritos"]
    for district in districts:
        names = [district["nombre"], *district.get("otros_nombres", ())]
        if name.casefold() in (known.casefold() for known in names):
            return district
    known = ", ".join(sorted(district["nombre"] for district in districts))
    raise ValueError(f"unknown judicial district: {name}. They are: {known}")


def early_starts_on(key, unit, day):
    """The laws that already applied the unit in the whole country on that date."""
    return [
        early for early in calendar(key)["adelantos"]
        if unit in early["unidades"] and early["desde"] <= day < early.get("hasta", "9999")
    ]


def matters_on(key, district, day):
    for matter in calendar(key)["materias"]:
        start = matter["desde"].get(district["nombre"], matter["demas"])
        if start <= day:
            yield matter | {"desde": start}


def notices(key, unit, day, name=None):
    if name is None and not has_calendar(key):
        return
    district = name and find_district(key, name)
    districts = calendar(key)["distritos"]
    started = [record for record in districts if record["desde"] <= day]

    if district in started:
        yield f'The law applies in {district["nombre"]} since {district["desde"]}, by {district["acto"]}: {district["fuente"]}'
    if district in started or len(started) == len(districts):
        return

    early_starts = early_starts_on(key, unit, day)
    for early in early_starts:
        scope = f' «{early["alcance"]}»' if "alcance" in early else ""
        yield f'The article applied in the whole country since {early["desde"]}{scope}, by {early["acto"]}: {early["fuente"]}'
    if any("alcance" not in early for early in early_starts):
        return

    if district is None:
        yield (
            f"On this date the law applied in {len(started)} of {len(districts)} judicial districts. "
            "Give one with --district."
        )
        return
    yield (
        f'On this date the law did not yet apply in {district["nombre"]}. '
        f'It applies there since {district["desde"]}, by {district["acto"]}: {district["fuente"]}'
    )
    for matter in matters_on(key, district, day):
        yield f'It already applied «{matter["alcance"]}» since {matter["desde"]}, by {matter["acto"]}: {matter["fuente"]}'


def rows(key):
    for district in calendar(key)["distritos"]:
        yield district["desde"], district["nombre"], district["acto"], district["fuente"], district.get("nota", "")


def check(key, units):
    """Check the calendar of the law. Returns the number of districts."""
    if not has_calendar(key):
        return 0
    record = calendar(key)
    names = [district["nombre"] for district in record["distritos"]]
    if len(set(names)) != len(names):
        raise ValueError(f"repeated districts in the calendar of {key}")

    for entry in (*record["distritos"], *record["materias"], *record["adelantos"]):
        require_https(entry["fuente"])
    for matter in record["materias"]:
        if unknown := set(matter["desde"]) - set(names):
            raise ValueError(f"unknown districts in the calendar of {key}: {sorted(unknown)}")
    for early in record["adelantos"]:
        if unknown := set(early["unidades"]) - set(units):
            raise ValueError(f"unknown articles in the calendar of {key}: {sorted(unknown)}")
    return len(names)
