"""Update the index of legislation by subject of SPIJ."""

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

from laws import index
from laws.corpus import ROOT, to_json
from tools import browser
from tools.capture_spij import PORTAL

LINKS = (
    "JSON.stringify([...document.querySelectorAll('a[href*=detallenorma]')]"
    ".map(link => [link.getAttribute('href').replace(/\\/$/, '').split('/').pop(), link.textContent]))"
)


def visible_links():
    return json.loads(json.loads(browser.run("eval", LINKS)))


def capture(subject, file):
    if not file.is_file():
        links = browser.capture(PORTAL + subject, lambda reading: reading, visible_links)
        file.write_text(to_json(links), encoding="utf-8")
    return json.loads(file.read_text(encoding="utf-8"))


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, index.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path, help="directory with one file per subject; it does not read again those there")
    captures = parser.parse_args().captures
    captures.mkdir(parents=True, exist_ok=True)

    catalog = index.catalog()
    by_subject = {key: capture(key, captures / f"{key}.json") for key in catalog["materias"]}
    rows = list(index.gather(by_subject))

    write(ROOT / catalog["archivo"], rows)
    updated = catalog | {"captura": date.today().isoformat(), "registros": len(rows)}
    (ROOT / "catalogo/indice-spij.json").write_text(to_json(updated), encoding="utf-8")
    print(f"Subjects: {len(by_subject)}. Laws: {len(rows)}.", file=sys.stderr)


if __name__ == "__main__":
    main()
