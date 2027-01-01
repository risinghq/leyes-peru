"""The folder of each law in `catalogo/normas`: its record and everything that was decided about it."""

import os
from functools import cache

from laws.corpus import ROOT, read_json, to_json

LAWS = "catalogo/normas"
RECORD = "ficha"
PARTS = {
    RECORD: "title, state, commencement and captures",
    "correcciones": "lines that the capture copied wrong",
    "resoluciones": "decisions about the annotations that the reader cannot apply",
    "enmiendas": "changes that the capture announces without their text, or later than it",
    "tablas": "annexed tables that the capture only links to, and their changes",
    "contraste": "decision about each difference from the publication",
    "suspensiones": "periods in which an article did not apply",
    "ultractividad": "repealed articles that still apply",
    "calendario": "start of the law in each judicial district",
}


def path(key, part):
    return f"{LAWS}/{key}/{part}.json"


@cache
def records():
    return {
        file.parent.name: read_json(file.relative_to(ROOT))
        for file in sorted((ROOT / LAWS).glob(f"*/{RECORD}.json"))
    }


def read(key, part):
    """The part of the law, or None: only a part that records something has a file."""
    file = path(key, part)
    return read_json(file) if (ROOT / file).is_file() else None


def entries(key, part):
    return read(key, part) or []


def save_record(key, record):
    """Replace the file in one step, because another command can be reading it."""
    file = ROOT / path(key, RECORD)
    file.parent.mkdir(exist_ok=True)

    provisional = file.with_suffix(f".{os.getpid()}.tmp")
    provisional.write_text(to_json(record), encoding="utf-8")
    provisional.replace(file)


def check():
    """A file with the wrong name would not be read, and its decisions would be missing without notice."""
    files = [file.relative_to(ROOT / LAWS) for file in sorted((ROOT / LAWS).rglob("*")) if file.is_file()]
    known = {f"{key}/{part}.json" for key in records() for part in PARTS}
    if unknown := [str(file) for file in files if file.as_posix() not in known]:
        raise ValueError(f"files without their record or with an unknown name in {LAWS}: {unknown}")

    for key, record in records().items():
        captures = {part["id"] for part in record["capturas"]}
        if foreign := {capture_of(correction) for correction in entries(key, "correcciones")} - captures:
            raise ValueError(f"corrections of {key} to a capture that is not its own: {sorted(foreign)}")
    return len(files) - len(records())


def capture_of(correction):
    """The correction points to its line or, if it holds for any line that begins the same, only to its capture."""
    return correction["linea"].partition(":")[0] if "linea" in correction else correction["captura"]
