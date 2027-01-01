"""Update the bill registers of an open period from the portal of Congress."""

import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from urllib.request import Request, urlopen

from laws import bills
from laws.corpus import ROOT, to_json

PER_PAGE = 100
CATALOG = ROOT / "catalogo/proyectos.json"


def open_periods():
    """The periods of the portal. Those with a `vista` belong to the historical archive, which is closed."""
    return [key for key in bills.periods_with_register() if "vista" not in bills.period(key)]


def request(period, chamber, page):
    query = {
        "perParId": period,
        "codTipoParl": chamber,
        "pageSize": PER_PAGE,
        "page": page,
        "rowStart": (page - 1) * PER_PAGE,
    }
    order = Request(
        bills.catalog()["fuente"],
        data=json.dumps(query).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(order, timeout=40) as response:
        content = json.load(response)
    if content["code"] != 200:
        raise ValueError(f"SPLEY rejected the page {page}: {content['message']}")
    return content["data"]


def download(period, chamber):
    first = request(period, chamber, 1)
    total = first["rowsTotal"]
    last = (total + PER_PAGE - 1) // PER_PAGE
    rows = list(first["proyectos"])

    with ThreadPoolExecutor(max_workers=3) as group:
        for page in group.map(lambda n: request(period, chamber, n), range(2, last + 1)):
            if page["rowsTotal"] != total:
                raise ValueError("the total of SPLEY changed during the download")
            rows += page["proyectos"]

    if len(rows) != total or len({row["proyectoLey"] for row in rows}) != total:
        raise ValueError("the download has repeated or missing rows")
    if any(row["perParId"] != period or row["codTipoParl"] != chamber for row in rows):
        raise ValueError("the download includes rows of another period or another chamber")
    return [normalize(row) for row in sorted(rows, key=lambda row: row["pleyNum"])]


def normalize(row):
    return {
        "proyecto": row["proyectoLey"],
        "presentacion": datetime.fromisoformat(row["fecPresentacion"]).date().isoformat(),
        "estado": row["desEstado"],
        "titulo": " ".join(row["titulo"].split()),
    }


def write(path, rows):
    temporary = path.with_suffix(".csv.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, bills.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def unclassified(rows):
    known = {state for states in bills.catalog()["disposiciones"].values() for state in states}
    return sorted({row["estado"] for row in rows} - known)


def update(period, chamber, register):
    path = ROOT / register["archivo"]
    rows = download(int(period), chamber)
    earlier = list(bills.read_register(path)) if path.is_file() else []
    changes = list(bills.compare(earlier, rows))

    write(path, rows)
    register |= {"captura": date.today().isoformat(), "registros": len(rows)}
    return changes, unclassified(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("period", choices=open_periods(), help="first year of the parliamentary period")
    period = parser.parse_args().period

    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    to_classify = []
    for chamber, register in catalog["periodos"][period]["camaras"].items():
        changes, states = update(period, chamber, register)
        for change in changes:
            print("\t".join(change))
        to_classify += states
        print(f"{bills.CHAMBERS[chamber]}: {register['registros']} bills, {len(changes)} changes", file=sys.stderr)
    CATALOG.write_text(to_json(catalog), encoding="utf-8")

    if to_classify:
        sys.exit(f"Classify these states in catalogo/proyectos.json: {to_classify}")


if __name__ == "__main__":
    main()
