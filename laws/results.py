"""What the whole archive needs from each law: its measures, its acts and its derived files.

Each law is read and compared separately, in several processes. The result is
kept outside Git and holds while nothing that the law reads changes.
"""

import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from functools import cache

from laws import comparison, compilation, law_checks, law_folder, law_texts, sources, units
from laws.corpus import ROOT, to_json

CACHE = ROOT / ".cache/laws"


@dataclass(frozen=True)
class Result:
    measures: dict
    # The publication of each act that changes the law and the units that it changes.
    acts: dict
    derived: dict
    # The first rule that the law breaks.
    failure: str | None


def measure(key):
    law = compilation.reading(key)
    numbers = {str(number) for number in range(1, compilation.instrument(key)["articulos"] + 1)}
    measures = {
        "articles": len({unit.id for unit in law.units if unit.kind == "articulo"}),
        "numbered": len(numbers & {unit.id for unit in law.units}),
        "units": len(law.units),
        "versions": sum(len(units.versions(unit)) for unit in law.units),
        "review": law_checks.review_count(key),
    }
    if comparison.has_reference(key):
        equal, different = comparison.agreement(key)
        measures["comparison"] = {
            "equal": equal,
            "different": len(different),
            "missing": len(comparison.missing(key)),
            "undecided": comparison.undecided(key),
        }
    return measures


def amending_acts(key):
    acts = {}
    for change in compilation.reading(key).changes:
        act = acts.setdefault(change.act.id, {"publication": change.act.publication.isoformat(), "units": []})
        if change.unit not in act["units"]:
            act["units"].append(change.unit)
    return acts


def first_failure(key):
    try:
        law_checks.check_law(key)
    except ValueError as error:
        return str(error)
    return None


def compute(key):
    return Result(measure(key), amending_acts(key), law_checks.derived(key), first_failure(key))


def strings(data):
    if isinstance(data, str):
        yield data
    elif isinstance(data, dict):
        for name, value in data.items():
            yield name
            yield from strings(value)
    elif isinstance(data, list):
        for value in data:
            yield from strings(value)


def citations(key):
    """Everything that the folder of the law names, and what the records of the acts that it cites name."""
    own = {string for part in law_folder.PARTS for string in strings(law_folder.read(key, part))}
    acts = compilation.acts()
    return own.union(*(strings(acts[string]) for string in own & acts.keys()))


def files_read(key):
    """The files of the law and those that it cites: captures, publications, compilations and other laws."""
    read = set((ROOT / law_folder.LAWS / key).iterdir())
    for string in citations(key):
        capture = string.partition(":")[0]
        if capture in sources.index():
            text = ROOT / sources.source(capture)["archivo"]
            read |= {text, text.with_suffix(".json")}
        if string in comparison.compiled_laws():
            read.add(ROOT / comparison.COMPILATIONS / f"{string}.txt")
        if string in law_folder.records():
            read.update((ROOT / law_folder.LAWS / string).iterdir())
    return read


def digest_of(files):
    lines = (f"{path.relative_to(ROOT)} {sources.digest(path.read_bytes())}" for path in sorted(files))
    return sources.digest("\n".join(lines).encode("utf-8"))


@cache
def common_digest():
    """The program and the acts, which the reader consults for any law."""
    files = [*(ROOT / "laws").glob("*.py"), *(ROOT / "catalogo/actos").glob("*.json")]
    return f"{sys.version} {digest_of(files)}"


def digest(key):
    return hashlib.sha256(f"{common_digest()} {digest_of(files_read(key))}".encode()).hexdigest()


def cached(key, current):
    path = CACHE / f"{key}.json"
    if not path.is_file():
        return None
    record = json.loads(path.read_text(encoding="utf-8"))
    return Result(**record["result"]) if record["digest"] == current else None


def save(key, current, result):
    """Replace the file in one step, because another command can be reading it."""
    CACHE.mkdir(parents=True, exist_ok=True)
    temporary = CACHE / f"{key}.{os.getpid()}.tmp"
    temporary.write_text(to_json({"digest": current, "result": asdict(result)}), encoding="utf-8")
    temporary.replace(CACHE / f"{key}.json")


def compute_all(keys):
    if len(keys) < 2:
        yield from map(compute, keys)
        return
    with ProcessPoolExecutor(min(len(keys), os.cpu_count())) as processes:
        yield from processes.map(compute, keys)


@cache
def results():
    digests = {key: digest(key) for key in law_texts.codes()}
    found = {key: cached(key, current) for key, current in digests.items()}

    outdated = [key for key, result in found.items() if result is None]
    for key, result in zip(outdated, compute_all(outdated)):
        save(key, digests[key], result)
        found[key] = result
    return found


def forget():
    results.cache_clear()
    common_digest.cache_clear()


def is_current(name, content):
    path = ROOT / name
    return path.is_file() and path.read_text(encoding="utf-8") == content


def build():
    derived = {name: text for result in results().values() for name, text in result.derived.items()}
    changed = [name for name, content in derived.items() if not is_current(name, content)]
    for name in changed:
        (ROOT / name).write_text(derived[name], encoding="utf-8")
    return len(derived), len(changed)


def check():
    """Check each law and return its number of articles."""
    for key, result in results().items():
        if result.failure:
            raise ValueError(result.failure)
        for name, content in result.derived.items():
            if not is_current(name, content):
                raise ValueError(f"{name} is not reproduced from the capture: run «build»")
        yield key, result.measures["articles"]
