"""Create in catalogo/normas the record of a law whose capture is already in the archive."""

import argparse
from datetime import date

from laws import acts, compilation, law_folder, publications, sources

MAXIMUM_OF_A_LINE = 60


def boundary(lines, number):
    """The beginning of the line and its occurrence, which is how the catalogue points to it."""
    text = " ".join(lines[number - 1][1].split())
    if len(text) > MAXIMUM_OF_A_LINE:
        text = text[:MAXIMUM_OF_A_LINE].rsplit(" ", 1)[0]
    if not text:
        raise ValueError(f"the line {number} is empty")

    for occurrence in range(1, len(lines) + 1):
        if compilation.locate(lines, text, occurrence) == number - 1:
            return text, occurrence


def article_count(law):
    articles = {unit.id for unit in law.units if unit.kind == "articulo"}
    last = 0
    while str(last + 1) in articles:
        last += 1
    return last


def draft(args):
    lines = sources.lines(args.capture)
    start, occurrence = boundary(lines, args.first)
    end, occurrence_of_end = boundary(lines, args.closing)
    capture = {"id": args.capture, "inicio": start, "ocurrencia": occurrence, "fin": end}
    if occurrence_of_end > 1:
        capture["ocurrencia_fin"] = occurrence_of_end

    publication = date.fromisoformat(sources.source(args.capture)["publicacion"])
    first_day = args.start.isoformat() if args.start else acts.ordinary_start(publications.own_act(args.key), publication)
    record = {"titulo": args.title, "estado": "en revisión", "desde": first_day, "articulos": 0, "capturas": [capture]}
    record["articulos"] = article_count(compilation.compose(args.key, record))
    return record


def read_options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", help="ends in ley-N, dl-N, dleg-N or ds-N-YEAR-SECTOR")
    parser.add_argument("capture", help="identifier of SPIJ")
    parser.add_argument("first", type=int, help="line of the capture where the text begins")
    parser.add_argument("closing", type=int, help="line that follows the text, such as «Comuníquese»")
    parser.add_argument("--title", required=True)
    parser.add_argument("--start", type=date.fromisoformat, help="if the law sets its own first day in force")
    return parser.parse_args()


def main():
    args = read_options()
    if args.key in compilation.instruments():
        raise SystemExit(f"already in the catalogue: {args.key}")

    record = draft(args)
    law_folder.save_record(args.key, record)
    print(f"{args.key}\t{record['desde']}\t{record['articulos']} articles")


if __name__ == "__main__":
    main()
