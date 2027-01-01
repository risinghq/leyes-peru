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
    return law_folder.entries(key, "suspensions")


def notices(key, unit, day):
    for period in periods(key):
        if unit not in period["units"] or not period["start"] <= day < period.get("end", NO_END):
            continue
        scope = period.get("parts", {}).get(unit, "Artículo")
        effect = "expired" if period.get("expiry") else "suspended"
        yield (
            f'{scope}: {effect} since {period["start"]} by {period["act"]}: '
            f'«{period["clause"]}». The {effect} text is shown. {period["source"]}'
        )
        if "end" in period:
            ending = period["ending"]
            yield f'This holds until {period["end"]}, by {ending["act"]}: «{ending["clause"]}». {ending["source"]}'
        if "note" in period:
            yield period["note"]


def check(key, units):
    """Check that each period falls on a text and that each annotated suspension has its period."""
    with_text = {unit.id: unit for unit in units if unit.paragraphs}
    for period in periods(key):
        require_https(period["source"])
        if "end" in period:
            require_https(period["ending"]["source"])
        elif not period.keys() & {"expiry", "indefinite"}:
            raise ValueError(f"suspension of {key} without an end date: {period['act']}")
        if period["start"] >= period.get("end", NO_END):
            raise ValueError(f"suspension of {key} that ends before it starts: {period['act']}")
        if foreign := set(period.get("parts", {})) - set(period["units"]):
            raise ValueError(f"suspended part of an article that {period['act']} does not suspend: {sorted(foreign)}")
        for unit in period["units"]:
            if unit not in with_text:
                raise ValueError(f"suspension of an article that does not exist in {key}: {unit}")

    registered = {(unit, period["act"]) for period in periods(key) for unit in period["units"]}
    for unit in with_text.values():
        for note in unit.notes:
            if grammar.SUSPENSION.search(note.text) and (unit.id, note.act) not in registered:
                raise ValueError(f"suspension not recorded in {law_folder.path(key, 'suspensions')}: {unit.id}, {note.line}")
