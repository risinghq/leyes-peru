"""The national inventory of laws, and which of them the archive has."""

import csv
from datetime import date

from laws import compilation
from laws.corpus import ROOT, read_json, require_https

FIELDS = ("id", "title", "law", "subject")
STATES = ("verified", "in-review", "pending")


def catalog():
    return read_json("catalog/inventory.json")


def rows():
    with (ROOT / catalog()["file"]).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("invalid header of the inventory")
        return list(reader)


def covered():
    """The instruments of each row: the official gazette gathers several in a single edition."""
    by_row = {}
    for key, record in compilation.instruments().items():
        if "inventory_row" in record:
            by_row.setdefault(record["inventory_row"], {})[key] = record["state"]
    return by_row


def states():
    ingested = covered()
    for row in rows():
        own = ingested.get(row["id"], {})
        state = max(own.values(), key=STATES.index, default="pending")
        yield row, state, ", ".join(own)


def compare(earlier_rows, new_rows):
    old = {row["id"]: row for row in earlier_rows}
    recent = {row["id"]: row for row in new_rows}
    missing = sorted(old.keys() - recent.keys(), key=int)
    if missing:
        raise ValueError(f"the capture omits laws already registered: {missing[:5]}")

    for key in sorted(recent, key=int):
        if key not in old:
            yield key, "new", "", recent[key]["title"]
        else:
            for field in FIELDS[1:]:
                if old[key][field] != recent[key][field]:
                    yield key, field, old[key][field], recent[key][field]


def check():
    require_https(catalog()["source"])
    date.fromisoformat(catalog()["capture"])
    registered = rows()
    keys = {row["id"] for row in registered}
    if len(keys) != len(registered) or len(registered) != catalog()["record_count"]:
        raise ValueError("the national inventory has repeated or missing rows")
    if any(not row["id"].isdigit() or not row["title"] or not row["subject"] for row in registered):
        raise ValueError("incomplete row in the inventory")
    if covered().keys() - keys:
        raise ValueError(f"instruments missing from the inventory: {sorted(covered().keys() - keys)}")
    return len(registered)
