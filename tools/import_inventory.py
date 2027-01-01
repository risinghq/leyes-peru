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
    with urlopen(inventory.catalog()["fuente"], timeout=180) as response:
        return json.load(response)


def normalize(row):
    return {
        "id": str(row["IdNorma"]),
        "titulo": " ".join(row["Titulo"].split()),
        "norma": " ".join(row["NroNorma"].split()),
        "materia": " ".join(row["Materia"].split()),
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
    path = ROOT / catalog["archivo"]
    changes = list(inventory.compare(inventory.rows() if path.is_file() else [], rows))

    write(path, rows)
    updated = catalog | {"captura": date.today().isoformat(), "registros": len(rows)}
    (ROOT / "catalogo/inventario.json").write_text(to_json(updated), encoding="utf-8")
    for change in changes:
        print("\t".join(change))
    print(f"Laws: {len(rows)}. Changes: {len(changes)}.", file=sys.stderr)


if __name__ == "__main__":
    main()
