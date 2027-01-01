"""The Constitution of 1993, derived to one folder per article with a file for each version."""

import re
from datetime import date

from laws import compilation, units
from laws.compilation import CONSTITUTION
from laws.corpus import ROOT, read_json, require_https, to_json

VERSIONS = "versions/constitucion/1993"
CURRENT = "texts/constitucion/1993"
FOLDERS = {
    "article": "articles",
    "disposition": "dispositions",
    "division": "divisions",
    "section": "sections",
}
UNIT = re.compile(r"[0-9a-z]+(?:-[0-9a-zA-Z]+)*")


def text_of(heading, body):
    return f"# {heading}\n\n{body}\n"


def repealed_text(heading, entry):
    return text_of(heading, f'Derogado desde {entry["start"]} por [{entry["acts"][-1]}]({entry["source"]}).')


def entries(law, unit, base):
    result = []
    for position, version in enumerate(units.versions(unit)):
        entry = {"start": version["start"], "acts": version["acts"]}
        if not version["text"]:
            entry["state"] = "repealed"
        elif position == 0 and version["start"] > base:
            entry["state"] = "added"
        evidence = compilation.evidence(law, unit, version)
        entry |= compilation.provenance(version["acts"][-1], CONSTITUTION, evidence) | {"evidence": evidence}
        result.append((entry, version["text"]))
    return result


def derive():
    law = compilation.reading(CONSTITUTION)
    if law.issues:
        raise ValueError(f"the Constitution keeps unresolved annotations: {law.issues[0]}")

    base = compilation.instrument(CONSTITUTION)["start"]
    files = {}
    for unit in law.units:
        heading = compilation.title(unit)
        own = entries(law, unit, base)
        folder = f"{VERSIONS}/{unit.id}"
        index = {"title": heading, "kind": unit.kind, "versions": [entry for entry, _ in own]}
        files[f"{folder}/index.json"] = to_json(index)
        for entry, body in own:
            if body:
                files[f'{folder}/{entry["start"]}.md'] = text_of(heading, body)
        files[f"{CURRENT}/{FOLDERS[unit.kind]}/{unit.id}.md"] = project(heading, *own[-1])
    files[f"{VERSIONS}/order.json"] = to_json([unit.id for unit in law.units])
    return files


def project(heading, entry, body):
    return text_of(heading, body) if body else repealed_text(heading, entry)


def archived():
    return {
        str(path.relative_to(ROOT))
        for folder in (VERSIONS, CURRENT)
        for path in (ROOT / folder).rglob("*")
        if path.is_file()
    }


def build():
    files = derive()
    for leftover in archived() - files.keys():
        (ROOT / leftover).unlink()
    changed = 0
    for name, content in files.items():
        path = ROOT / name
        if path.is_file() and path.read_text(encoding="utf-8") == content:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        changed += 1
    return len(files), changed


def check():
    files = derive()
    if archived() != files.keys():
        raise ValueError(f"files foreign to the compilation: {sorted(archived() ^ files.keys())[:5]}")
    for name, content in files.items():
        if (ROOT / name).read_text(encoding="utf-8") != content:
            raise ValueError(f"the file is not reproduced from the capture: {name}")
    for unit in order():
        check_versions(unit)
    return len(order()), sum(len(history(unit)["versions"]) for unit in order())


def check_versions(unit):
    dates = []
    for entry in history(unit)["versions"]:
        require_https(entry["source"])
        dates.append(date.fromisoformat(entry["start"]))
        for key in entry["acts"]:
            if entry["start"] <= compilation.acts()[key]["publication"]:
                raise ValueError(f"start not later than the publication: {unit} since {entry['start']}")
    if not dates or dates != sorted(set(dates)):
        raise ValueError(f"dates empty, repeated or out of order: {unit}")


def order():
    return read_json(f"{VERSIONS}/order.json")


def history(unit):
    if not UNIT.fullmatch(unit):
        raise ValueError(f"invalid identifier of an article: {unit}")
    if not (ROOT / VERSIONS / unit / "index.json").is_file():
        raise ValueError(f"article outside the coverage: {unit}")
    return read_json(f"{VERSIONS}/{unit}/index.json")


def text_on(unit, day):
    record = history(unit)
    entry = compilation.version_on(record["versions"], day)
    if entry is None:
        return None, None
    if entry.get("state") == "repealed":
        return entry, repealed_text(record["title"], entry)
    path = ROOT / VERSIONS / unit / f'{entry["start"]}.md'
    return entry, path.read_text(encoding="utf-8")


def texts_in_force(day):
    for unit in order():
        entry, text = text_on(unit, day)
        if entry is not None and entry.get("state") != "repealed":
            yield unit, text


def units_of_act(act):
    for unit in order():
        for entry in history(unit)["versions"]:
            if act in entry["acts"]:
                yield unit, entry
