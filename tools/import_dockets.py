"""Link laws with the dockets captured from the portal of Congress."""

import argparse
import json
import re
import sys
from base64 import b64encode
from datetime import datetime, timedelta, timezone
from pathlib import Path

from laws import bill_files
from laws.corpus import save_records

DOCUMENT = "https://api.congreso.gob.pe/spley-portal-service/archivo/{}/pdf"
LAW = re.compile(r"^(?:LEY\s+N[^\d]{0,6})?(\d{5})\b(?!.*ERRATAS)")
LIMA_TIME = timezone(timedelta(hours=-5))


def link(document):
    return DOCUMENT.format(b64encode(str(document["proyectoArchivoId"]).encode()).decode())


def read_detail(tracked):
    committees = (tracked["desComisiones"] or "").split(";")
    parts = [*committees, *(tracked["detalle"] or "").splitlines()]
    return " · ".join(" ".join(part.split()) for part in parts if part.strip())


def read_step(tracked, readings):
    """A step of the portal. If the count of one of its vote sheets was already read, it keeps that reading."""
    step = {
        "fecha": datetime.fromisoformat(tracked["fecha"]).astimezone(LIMA_TIME).date().isoformat(),
        "estado": tracked["desEstado"].strip().upper(),
        "detalle": read_detail(tracked),
    }
    if tracked.get("codTipoParl", "C") != "C":
        step["camara"] = tracked["codTipoParl"]
    sheets = [link(document) for document in tracked["archivos"] or [] if document["publico"]]
    if not sheets or not bill_files.APPROVAL.search(step["estado"]):
        return step
    return step | next((readings[sheet] for sheet in sheets if sheet in readings), {"fuente": sheets[0]})


def read_docket(data, readings):
    steps = [read_step(tracked, readings) for tracked in data["seguimientos"]]
    publications = [step["detalle"] for step in steps if step["estado"] == bill_files.PUBLISHED]
    docket = {
        "proyecto": data["general"]["proyectoLey"],
        "acumulados": sorted(joined["proyectoLey"] for joined in data["acumulados"] or []),
        "seguimientos": steps,
    }
    return docket, {found[1] for detail in publications if (found := LAW.match(detail))}


def sheet_readings(files):
    """What was read in each vote sheet: its counts, the detail that cites them and why it gives no names."""
    fields = ("detalle", "fuente", "sin_lista", "votos", "votos_finales")
    return {
        step["fuente"]: {field: step[field] for field in fields if field in step}
        for record in files.values()
        for step in record.get("seguimientos", ())
        if "votos" in step
    }


def join_chambers(revision, origin):
    """Since 2026 one chamber approves and the other revises, each with its docket: the law has the steps of both."""
    return origin | {
        "revision": revision["proyecto"],
        "seguimientos": revision["seguimientos"] + origin["seguimientos"],
    }


def gather(directory, linkable, readings):
    captures = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(directory.glob("*.json"))]
    read = {data["general"]["proyectoLey"]: read_docket(data, readings) for data in captures}

    by_law = {}
    for data in captures:
        docket, laws = read[data["general"]["proyectoLey"]]
        if laws and data["general"].get("remitidaSentido") == "POR":
            origin = data["general"]["remitidaProyectoLey"]
            if origin not in read:
                raise ValueError(f"{origin} is not captured, the bill that {docket['proyecto']} revises")
            docket = join_chambers(docket, read[origin][0])
        for law in laws:
            if f"ley-{law}" in linkable:
                by_law.setdefault(f"ley-{law}", []).append(docket)
    return by_law


def choose(found):
    return max(found, key=lambda docket: (len(docket["seguimientos"]), docket["proyecto"]))


def join(previous, found):
    main_docket = previous or choose(found)
    read_again = next((docket for docket in found if docket["proyecto"] == main_docket["proyecto"]), main_docket)
    linked = {bill for docket in (main_docket, *found) for bill in (docket["proyecto"], *docket["acumulados"])}
    return main_docket | {
        "acumulados": sorted(linked - {main_docket["proyecto"]}),
        "seguimientos": read_again["seguimientos"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="folder with the data of each docket")
    directory = parser.parse_args().directory

    earlier = bill_files.catalog()
    try:
        found = gather(directory, bill_files.amending_laws(), sheet_readings(earlier))
    except ValueError as error:
        sys.exit(f"Error: {error}")
    updated = {law: join(earlier.get(law), candidates) for law, candidates in found.items()}
    changed = save_records(bill_files.DIRECTORY, updated)
    print(f"Linked laws: {len(earlier | updated)}. Changes: {changed}.", file=sys.stderr)


if __name__ == "__main__":
    main()
