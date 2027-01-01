"""Articles whose application a law suspended for a time.

A suspension neither changes the text nor repeals it, so the versions of the
article do not show it. This records which law ordered it, since when and until
when.
"""

from laws import grammar, law_folder
from laws.corpus import require_https

# A temporary text that no law extended, or a suspension to which the law set no end.
NO_END = "9999-12-31"


def periods(key):
    return law_folder.entries(key, "suspensiones")


def notices(key, unit, day):
    for period in periods(key):
        if unit not in period["unidades"] or not period["desde"] <= day < period.get("hasta", NO_END):
            continue
        scope = period.get("partes", {}).get(unit, "Artículo")
        effect = "expired" if period.get("vencimiento") else "suspended"
        yield (
            f'{scope}: {effect} since {period["desde"]} by {period["acto"]}: '
            f'«{period["clausula"]}». The {effect} text is shown. {period["fuente"]}'
        )
        if "hasta" in period:
            ending = period["cese"]
            yield f'This holds until {period["hasta"]}, by {ending["acto"]}: «{ending["clausula"]}». {ending["fuente"]}'
        if "nota" in period:
            yield period["nota"]


def check(key, units):
    """Check that each period falls on a text and that each annotated suspension has its period."""
    with_text = {unit.id: unit for unit in units if unit.paragraphs}
    for period in periods(key):
        require_https(period["fuente"])
        if "hasta" in period:
            require_https(period["cese"]["fuente"])
        elif not period.keys() & {"vencimiento", "indefinida"}:
            raise ValueError(f"suspension of {key} without an end date: {period['acto']}")
        if period["desde"] >= period.get("hasta", NO_END):
            raise ValueError(f"suspension of {key} that ends before it starts: {period['acto']}")
        if foreign := set(period.get("partes", {})) - set(period["unidades"]):
            raise ValueError(f"suspended part of an article that {period['acto']} does not suspend: {sorted(foreign)}")
        for unit in period["unidades"]:
            if unit not in with_text:
                raise ValueError(f"suspension of an article that does not exist in {key}: {unit}")

    registered = {(unit, period["acto"]) for period in periods(key) for unit in period["unidades"]}
    for unit in with_text.values():
        for note in unit.notes:
            if grammar.SUSPENSION.search(note.text) and (unit.id, note.act) not in registered:
                raise ValueError(f"suspension not recorded in {law_folder.path(key, 'suspensiones')}: {unit.id}, {note.line}")
