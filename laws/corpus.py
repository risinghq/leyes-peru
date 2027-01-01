import json
from functools import cache
from pathlib import Path

from laws.grammar import WITHOUT_ACCENTS

ROOT = Path(__file__).resolve().parents[1]
# SPIJ types these dailies itself and repeats its own errors, so they do not prove what its captures say.
SPIJ_DAILY = "https://spij.minjus.gob.pe/Normas/textos/"


@cache
def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


@cache
def records(directory):
    return {path.stem: read_json(path.relative_to(ROOT)) for path in sorted((ROOT / directory).glob("*.json"))}


def save_records(directory, new):
    """Write the records that change, each in its own file, and return how many there are."""
    previous = records(directory)
    changed = {key: record for key, record in new.items() if previous.get(key) != record}
    for key, record in changed.items():
        (ROOT / directory / f"{key}.json").write_text(to_json(record), encoding="utf-8")
    forget()
    return len(changed)


def forget():
    read_json.cache_clear()
    records.cache_clear()


def require_https(url):
    if not url.startswith("https://"):
        raise ValueError(f"source without an HTTPS URL: {url}")
    if url.startswith(SPIJ_DAILY):
        raise ValueError(f"the daily that SPIJ serves is not a publication: {url}")
    return url


def to_json(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def plain(text):
    """The text without accents or capitals, to compare words written in different ways."""
    return text.translate(WITHOUT_ACCENTS).casefold()


def matches(query, texts):
    needle = plain(query)
    for key, body in texts:
        for line in body.splitlines():
            if needle in plain(line):
                yield key, line
