"""Compare a new capture with the archived one, classify its changes and save it."""

from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from laws import comparison, compilation, constitution, corpus, law_folder, results, sources, units
from laws.compilation import CONSTITUTION

ROUTINE = ("new version", "new unit")
VERSION_CHANGES = {
    "texto": "registered text that changes",
    "sumilla": "registered title that changes",
    "actos": "registered act that changes",
}


@dataclass(frozen=True)
class Examination:
    key: str
    recent: units.Law
    routine: list
    ambiguous: list
    lines: int


def instrument_of(capture):
    for key, record in compilation.instruments().items():
        if capture in {part["id"] for part in record["capturas"]}:
            return key
    raise ValueError(f"no instrument uses the capture {capture}")


def versions(law):
    return {unit.id: {v["desde"]: v for v in units.versions(unit)} for unit in law.units}


def compare_versions(old, new):
    last = max(old)
    for start in sorted(old.keys() | new.keys()):
        if start not in new:
            yield start, "missing version"
        elif start not in old:
            yield start, "new version" if start > last else "version inserted in the past"
        else:
            for field, kind in VERSION_CHANGES.items():
                if old[start][field] != new[start][field]:
                    yield start, kind


def compare_units(earlier, recent):
    old, new = versions(earlier), versions(recent)
    known = {paragraph.act for unit in earlier.units for paragraph in unit.paragraphs}
    for unit in old.keys() - new.keys():
        yield unit, "", "missing unit"

    for unit in recent.units:
        own = new[unit.id]
        if unit.id not in old:
            is_added = all(paragraph.act not in known for paragraph in unit.paragraphs)
            yield unit.id, min(own, default=""), "new unit" if is_added else "unit inserted in the past"
        elif old[unit.id]:
            for start, kind in compare_versions(old[unit.id], own):
                yield unit.id, start, kind
        elif own:
            yield unit.id, min(own), "text where there was none"


def compare_places(earlier, recent):
    old, new = (
        {unit.id: (compilation.title(unit), unit.kind, unit.path, unit.section) for unit in law.units}
        for law in (earlier, recent)
    )
    common = old.keys() & new.keys()
    for unit in common:
        if old[unit] != new[unit]:
            yield unit, "", "title or place that changes"

    orders = ([unit for unit in law if unit in common] for law in (old, new))
    displaced = next((before for before, now in zip(*orders) if before != now), None)
    if displaced is not None:
        yield displaced, "", "order of the units that changes"


def annotations(law):
    return {(change.unit, change.verb, change.act.id, change.act.publication.isoformat()) for change in law.changes}


def routine_acts(changes, new):
    for unit, start, kind in changes:
        if kind not in ROUTINE:
            continue
        for day, version in new[unit].items():
            if kind == "new unit" or day == start:
                for act in version["actos"]:
                    yield unit, act


def explained_annotations(law, routine):
    with_version = {
        (change.line, change.act.id) for change in law.changes if (change.unit, change.act.id) in routine
    }
    return {(change.unit, change.act.id) for change in law.changes if (change.line, change.act.id) in with_version}


def compare_annotations(earlier, recent, routine):
    old, new = annotations(earlier), annotations(recent)
    explained = explained_annotations(recent, routine)
    for unit, _, act, publication in old - new:
        yield unit, "", f"registered annotation that disappears: {act}, {publication}"
    for unit, _, act, publication in new - old:
        if (unit, act) not in explained:
            yield unit, "", f"annotation without a new version: {act}, {publication}"


def compare_issues(earlier, recent):
    old, new = (
        {(issue.unit, issue.reason, issue.annotation): issue for issue in law.issues}
        for law in (earlier, recent)
    )
    for key in new.keys() - old.keys():
        yield new[key].unit, "", f"annotation {new[key].state} at {new[key].line}: {new[key].reason}"
    for key in old.keys() - new.keys():
        yield old[key].unit, "", f"annotation {old[key].state} that disappears: {old[key].reason}"


def compare(earlier, recent):
    by_unit = list(compare_units(earlier, recent))
    routine = set(routine_acts(by_unit, versions(recent)))

    yield from by_unit
    yield from compare_places(earlier, recent)
    yield from compare_annotations(earlier, recent, routine)
    yield from compare_issues(earlier, recent)


def different_lines(capture, content):
    archived, received = (Counter(text.splitlines()) for text in (sources.text(capture), content))
    return max((archived - received).total(), (received - archived).total())


def examine(capture, content):
    key = instrument_of(capture)
    recent = compilation.read(key, texts={capture: content})
    changes = sorted(set(compare(compilation.reading(key), recent)))

    routine = [change for change in changes if change[2] in ROUTINE]
    ambiguous = [change for change in changes if change[2] not in ROUTINE]
    return Examination(key, recent, routine, ambiguous, different_lines(capture, content))


def require_resolved(key, law):
    record = compilation.instrument(key)
    if record["estado"] == "verificado" and law.to_review:
        raise ValueError(
            f"{record['titulo']} is marked as verified text and accepts no unresolved annotations: "
            f"register the decision on {law.to_review[0].unit} in {law_folder.path(key, 'resoluciones')}"
        )


def require_registered_acts(law):
    unknown = {p.act for unit in law.units for p in unit.paragraphs} - compilation.acts().keys()
    if unknown:
        raise ValueError(f"register first in catalogo/actos: {', '.join(sorted(unknown))}")


def ingest(capture, file, apply=False, reviewed=False):
    content = Path(file).read_text(encoding="utf-8")
    examination = examine(capture, content)
    if not apply:
        return examination, None

    if examination.ambiguous and not reviewed:
        raise ValueError(f"{len(examination.ambiguous)} changes need review: examine them and repeat with --reviewed")
    require_resolved(examination.key, examination.recent)
    if examination.key == CONSTITUTION:
        require_registered_acts(examination.recent)
    return examination, save(capture, content)


def save(capture, content):
    record = dict(sources.source(capture))
    file = record.pop("archivo")
    if sources.digest(content.encode("utf-8")) == record["sha256"]:
        return 0

    sources.save(file, content.encode("utf-8"), record | {"captura": date.today().isoformat()})
    forget_readings()
    return constitution.build()[1] + results.build()[1]


def forget_readings():
    corpus.forget()
    results.forget()
    for cached in (sources.index, compilation.reading, comparison.agreement, comparison.missing):
        cached.cache_clear()
