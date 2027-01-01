"""The national inventory of laws, and which of them the archive has."""

import csv
from datetime import date

from laws import compilation
from laws.corpus import ROOT, read_json, require_https

FIELDS = ("id", "titulo", "norma", "materia")
STATES = ("verificado", "en revisión", "pendiente")


def catalog():
    return read_json("catalogo/inventario.json")


def rows():
    with (ROOT / catalog()["archivo"]).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("invalid header of the inventory")
        return list(reader)


def covered():
    """The instruments of each row: the official gazette gathers several in a single edition."""
    by_row = {}
    for key, record in compilation.instruments().items():
        if "inventario" in record:
            by_row.setdefault(record["inventario"], {})[key] = record["estado"]
    return by_row


def states():
    ingested = covered()
    for row in rows():
        own = ingested.get(row["id"], {})
        state = max(own.values(), key=STATES.index, default="pendiente")
        yield row, state, ", ".join(own)


def compare(earlier_rows, new_rows):
    old = {row["id"]: row for row in earlier_rows}
    recent = {row["id"]: row for row in new_rows}
    missing = sorted(old.keys() - recent.keys(), key=int)
    if missing:
        raise ValueError(f"the capture omits laws already registered: {missing[:5]}")

    for key in sorted(recent, key=int):
        if key not in old:
            yield key, "new", "", recent[key]["titulo"]
        else:
            for field in FIELDS[1:]:
                if old[key][field] != recent[key][field]:
                    yield key, field, old[key][field], recent[key][field]


def check():
    require_https(catalog()["fuente"])
    date.fromisoformat(catalog()["captura"])
    registered = rows()
    keys = {row["id"] for row in registered}
    if len(keys) != len(registered) or len(registered) != catalog()["registros"]:
        raise ValueError("the national inventory has repeated or missing rows")
    if any(not row["id"].isdigit() or not row["titulo"] or not row["materia"] for row in registered):
        raise ValueError("incomplete row in the inventory")
    if covered().keys() - keys:
        raise ValueError(f"instruments missing from the inventory: {sorted(covered().keys() - keys)}")
    return len(registered)
