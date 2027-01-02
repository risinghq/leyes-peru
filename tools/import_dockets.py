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


def day_of(moment):
    """The day in Lima of a moment that the portal gives in another time zone."""
    return datetime.fromisoformat(moment).astimezone(LIMA_TIME).date().isoformat()


def read_detail(tracked):
    committees = (tracked["desComisiones"] or "").split(";")
    parts = [*committees, *(tracked["detalle"] or "").splitlines()]
    return " · ".join(" ".join(part.split()) for part in parts if part.strip())


def read_step(tracked, readings):
    """A step of the portal. If the count of one of its vote sheets was already read, it keeps that reading."""
    step = {
        "date": day_of(tracked["fecha"]),
        "state": tracked["desEstado"].strip().upper(),
        "detail": read_detail(tracked),
    }
    if tracked.get("codTipoParl", "C") != "C":
        step["chamber"] = tracked["codTipoParl"]
    sheets = [link(document) for document in tracked["archivos"] or [] if document["publico"]]
    if not sheets or not bill_files.APPROVAL.search(step["state"]):
        return step
    return step | next((readings[sheet] for sheet in sheets if sheet in readings), {"source": sheets[0]})


def read_docket(data, readings):
    steps = [read_step(tracked, readings) for tracked in data["seguimientos"]]
    publications = [step["detail"] for step in steps if step["state"] == bill_files.PUBLISHED]
    docket = {
        "bill": data["general"]["proyectoLey"],
        "joined_bills": sorted(joined["proyectoLey"] for joined in data["acumulados"] or []),
        "steps": steps,
    }
    return docket, {found[1] for detail in publications if (found := LAW.match(detail))}


def sheet_readings(files):
    """What was read in each vote sheet: its counts, the detail that cites them and why it lacks a count or names."""
    fields = ("detail", "source", "without_list", "without_tally", "tally", "final_tally")
    return {
        step["source"]: {field: step[field] for field in fields if field in step}
        for record in files.values()
        for step in record.get("steps", ())
        if "source" in step and ("tally" in step or "without_tally" in step)
    }


def join_chambers(revision, origin):
    """Since 2026 one chamber approves and the other revises, each with its docket: the law has the steps of both."""
    return origin | {
        "review": revision["bill"],
        "steps": revision["steps"] + origin["steps"],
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
                raise ValueError(f"{origin} is not captured, the bill that {docket['bill']} revises")
            docket = join_chambers(docket, read[origin][0])
        for law in laws:
            if f"ley-{law}" in linkable:
                by_law.setdefault(f"ley-{law}", []).append(docket)
    return by_law


def choose(found):
    return max(found, key=lambda docket: (len(docket["steps"]), docket["bill"]))


def join(previous, found):
    main_docket = previous or choose(found)
    read_again = next((docket for docket in found if docket["bill"] == main_docket["bill"]), main_docket)
    linked = {bill for docket in (main_docket, *found) for bill in (docket["bill"], *docket["joined_bills"])}
    return main_docket | {
        "joined_bills": sorted(linked - {main_docket["bill"]}),
        "steps": read_again["steps"],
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
