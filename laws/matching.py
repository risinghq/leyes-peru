"""The Constitution against the laws that changed it, its printed editions and its original text."""

import re

from laws import bill_files, compilation, editions, sources, units
from laws.compilation import CONSTITUTION
from laws.corpus import read_json, require_https
from laws.wording import contains, words

ORIGINAL_ARTICLE = re.compile(r"^Artículo (\d+)\.-", re.MULTILINE)
NEXT_DIVISION = re.compile(r"^(?:T[IÍ]TULO|CAP[IÍ]TULO|DISPOSICIONES)\b", re.MULTILINE)
EDITIONS = {"2023-12-31": ("2023-12-31",), "2026-05": ("2026-04-11", "2026-04-12")}


def paragraphs_in_force(unit, day):
    version = compilation.version_on(units.versions(unit), day)
    return version["text"].split("\n\n") if version and version["text"] else []


def with_the_laws():
    acts = compilation.acts()
    for unit in compilation.reading(CONSTITUTION).units:
        for paragraph in unit.paragraphs:
            act = acts[paragraph.act]
            if paragraph.is_title or act.get("capture", "H682678") == "H682678":
                continue
            yield f"ley:{paragraph.act}", unit.id, contains(sources.text(act["capture"]), paragraph.text)


def with_the_editions():
    by_id = {unit.id: unit for unit in compilation.reading(CONSTITUTION).units}
    for edition, days in EDITIONS.items():
        for article, printed in editions.articles(editions.text(edition)).items():
            for day in days:
                for paragraph in paragraphs_in_force(by_id[article], day):
                    yield f"edicion:{edition}@{day}", article, contains(printed, paragraph)


def with_the_original_text():
    parts = ORIGINAL_ARTICLE.split(sources.text("pdba-per93"))
    original = {number: NEXT_DIVISION.split(body)[0] for number, body in zip(parts[1::2], parts[2::2])}
    for unit in compilation.reading(CONSTITUTION).units:
        if unit.id not in original or ("capitulo", "xiv") in unit.path:
            continue
        body = " ".join(paragraphs_in_force(unit, "1993-12-31"))
        yield "original:pdba-per93", unit.id, words(body) == words(original[unit.id])


def results():
    tally = {}
    different = {}
    for matching in (with_the_laws, with_the_editions, with_the_original_text):
        for key, unit, agrees in matching():
            equal, total = tally.get(key, (0, 0))
            tally[key] = (equal + agrees, total + 1)
            if not agrees:
                different.setdefault((key, unit), 0)
                different[key, unit] += 1
    return tally, different


def registered():
    return read_json("catalog/discrepancies.json")


def check():
    tally, different = results()
    known = {(entry["compared_with"], entry["unit"]) for entry in registered() if "compared_with" in entry}
    if known != different.keys():
        raise ValueError(f"discrepancies not registered or already resolved: {sorted(known ^ different.keys())[:5]}")
    check_metadata()
    return tally, len(different)


def metadata():
    return [entry for entry in registered() if "compared_with" not in entry]


def check_metadata():
    own = {unit.id for unit in compilation.reading(CONSTITUTION).units}
    known = own | compilation.acts().keys() | bill_files.catalog().keys()
    for entry in metadata():
        if entry["unit"] not in known or not entry["sources"]:
            raise ValueError(f"discrepancy without a law or without a source: {entry['unit']}")
        for source in entry["sources"]:
            require_https(source)
