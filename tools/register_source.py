"""Archive the source of a new law with its digest."""

import argparse
import re
from datetime import date
from pathlib import Path

from laws import comparison, sources
from laws.corpus import ROOT
from tools import html_text
from tools.capture_spij import PORTAL

GAZETTE = "https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma="
# The folder and the name of who printed the text.
PUBLISHERS = {
    "elperuano": ("elperuano", "Diario Oficial El Peruano"),
    "elperuano-en-congreso": ("elperuano", "Diario Oficial El Peruano, publicado por el Congreso de la República"),
    "mtc": ("elperuano", "Ministerio de Transportes y Comunicaciones, texto actualizado"),
    "minem": ("elperuano", "Ministerio de Energía y Minas, texto actualizado y anotado"),
    "produce": ("elperuano", "Ministerio de la Producción"),
    "congreso": ("congreso", "Congreso de la República, Archivo Digital de la Legislación del Perú"),
    "elperuano-en-faolex": ("elperuano", "Diario Oficial El Peruano, copia servida por FAOLEX"),
    "elperuano-en-justia": ("elperuano", "Diario Oficial El Peruano, copia servida por Justia"),
    "congreso-en-justia": (
        "congreso",
        "Congreso de la República, Archivo Digital de la Legislación del Perú, copia servida por Justia",
    ),
    "tc": ("tc", "Tribunal Constitucional"),
    "sweet-maxwell": ("sweet-maxwell", "Sweet & Maxwell, Londres"),
    "promocion-inversiones": (
        "promocion-inversiones",
        "Compilación «Promoción de Inversiones», sin editor a la vista, copia servida por FAOLEX",
    ),
}
# Publishers that are not official: their text serves for comparison and cannot support an amendment.
PRIVATE = {"sweet-maxwell", "promocion-inversiones"}
PUBLICATION = re.compile(r"\AFecha de Publicación: (\d{1,2}) de (\w+) de (\d{4})\n")
MONTHS = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def publication_date(text):
    found = PUBLICATION.match(text)
    if not found:
        raise ValueError("the capture does not begin with its publication date")
    day, month, year = found.groups()
    month = "septiembre" if month.lower() == "setiembre" else month.lower()
    return date(int(year), MONTHS.index(month) + 1, int(day)).isoformat()


def archive(location, content, record):
    if (ROOT / location).exists():
        raise ValueError(f"{location} already exists: a new capture enters with «python -m laws ingest»")
    sources.save(location, content, record)


def register_capture(args):
    key = args.file.stem
    content = args.file.read_bytes()
    archive(f"sources/spij/{key}.txt", content, {
        "title": args.title,
        "publisher": "SPIJ, Ministerio de Justicia y Derechos Humanos",
        "url": PORTAL + key,
        "official": True,
        "publication": publication_date(content.decode("utf-8")),
        "capture": args.captured.isoformat(),
    })


def register_publication(args):
    text = args.file.read_text(encoding="utf-8")
    if args.file.suffix == ".html":
        text = html_text.extract(text)
    folder, publisher = PUBLISHERS[args.publisher]
    record = {
        "title": args.title,
        "publisher": publisher,
        "url": args.url,
        "official": args.publisher not in PRIVATE,
        "publication": args.date.isoformat(),
        "capture": args.captured.isoformat(),
    }
    if args.method:
        record["method"] = args.method
    archive(f"sources/{folder}/{args.file.stem}.txt", text.encode(), record)


def register_edition(args):
    pages = " ".join(map(str, args.pages)) + (" --no-footer" if args.no_footer else "")
    archive(f"{comparison.COMPILATIONS}/{args.file.stem}.txt", args.file.read_bytes(), {
        "title": args.title,
        "instrument": args.law,
        "source": {
            "publisher": "Diario Oficial El Peruano / Editora Perú",
            "url": GAZETTE + args.inventory,
            "format": "application/pdf",
            "cover_date": args.date.isoformat(),
            "text_cutoff_date": args.date.isoformat(),
            "pdf_sha256": sources.digest(args.pdf.read_bytes()),
        },
        "text_method": (
            f"Poppler column crops in page order using tools.extract_compilation --pages {pages}. Retains amendment notes."
        ),
    })


def add_kind(commands, name, register, summary):
    parser = commands.add_parser(name, help=summary, description=summary)
    parser.add_argument("file", type=Path)
    parser.add_argument("--title", required=True)
    parser.set_defaults(register=register)
    return parser


def read_options():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    today = date.today()

    capture = add_kind(commands, "capture", register_capture, "A capture of SPIJ, in a file named after its identifier.")
    capture.add_argument("--captured", type=date.fromisoformat, default=today, help="day of the capture")

    publication = add_kind(
        commands, "publication", register_publication,
        "A law as El Peruano published it, in a .html of its portal or a .txt.",
    )
    publication.add_argument("--url", required=True)
    publication.add_argument("--date", type=date.fromisoformat, required=True, help="day of the publication")
    publication.add_argument("--captured", type=date.fromisoformat, default=today, help="day of the capture")
    publication.add_argument("--publisher", choices=PUBLISHERS, default="elperuano", help="who printed the text and who serves it")
    publication.add_argument("--method", help="how the text was read, if the source is an image")

    edition = add_kind(commands, "edition", register_edition, "An edition of El Peruano, in a file named after the law.")
    edition.add_argument("--pdf", type=Path, required=True)
    edition.add_argument("--law", required=True, help="the official number, such as «Ley N.° 27972»")
    edition.add_argument("--inventory", required=True, help="the row of the national inventory")
    edition.add_argument("--date", type=date.fromisoformat, required=True, help="date of the cover")
    edition.add_argument("--pages", type=int, nargs=2, required=True, metavar=("FIRST", "LAST"))
    edition.add_argument("--no-footer", action="store_true")
    return parser.parse_args()


def main():
    args = read_options()
    args.register(args)


if __name__ == "__main__":
    main()
