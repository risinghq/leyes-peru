"""Update the inventory of laws of the Diario Oficial."""

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path
from urllib.request import urlopen

from laws import inventory
from laws.corpus import ROOT, to_json


def download():
    with urlopen(inventory.catalog()["source"], timeout=180) as response:
        return json.load(response)


def normalize(row):
    return {
        "id": str(row["IdNorma"]),
        "title": " ".join(row["Titulo"].split()),
        "law": " ".join(row["NroNorma"].split()),
        "subject": " ".join(row["Materia"].split()),
    }


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, inventory.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, help="read the response of the Diario Oficial from a file")
    capture = parser.parse_args().capture

    received = json.loads(capture.read_text(encoding="utf-8")) if capture else download()
    rows = sorted(map(normalize, received), key=lambda row: int(row["id"]))
    if not rows:
        raise ValueError("the Diario Oficial returned an empty inventory")
    catalog = inventory.catalog()
    path = ROOT / catalog["file"]
    changes = list(inventory.compare(inventory.rows() if path.is_file() else [], rows))

    write(path, rows)
    updated = catalog | {"capture": date.today().isoformat(), "record_count": len(rows)}
    (ROOT / "catalog/inventory.json").write_text(to_json(updated), encoding="utf-8")
    for change in changes:
        print("\t".join(change))
    print(f"Laws: {len(rows)}. Changes: {len(changes)}.", file=sys.stderr)


if __name__ == "__main__":
    main()
