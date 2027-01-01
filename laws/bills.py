import csv
import re
from collections import Counter
from datetime import date
from functools import cache

from laws.corpus import ROOT, plain, read_json, records, require_https

FIELDS = ("proyecto", "presentacion", "estado", "titulo")
INDEX_FIELDS = (*FIELDS, "autores", "fecha_impresa", "pagina")
IDENTIFIER = re.compile(r"(\d{5})(?:/(\d{4})|-(\d{4})-\d{4})-[A-Z]+")
# The old registers print the number alone, or with an incomplete suffix.
PRINTED = re.compile(r"(\d{5})(?:[/-].*)?")
# The indexes of 1980 to 1992 number by chamber, with copies, prefixes, numbers of official
# letters (64/81-CD-SEN) and bills without a number (SN).
IN_INDEX = re.compile(r"(?:SN|[A-Z]+/\d+|\d+(?:-[A-Z])?/\d\d-[A-Za-z.-]+|\d{5}(?:-\d+|[A-Z])?)/(\d{4})-[SD]")
PORTAL = "https://wb2server.congreso.gob.pe/spley-portal/#"
CHAMBERS = {"C": "Congreso", "S": "Senado", "D": "Cámara de Diputados"}
ROUTES = {"C": "congreso", "S": "senado", "D": "diputados"}
# Since 2026 each chamber numbers its own bills. Those of the full Congress and the earlier ones have other suffixes.
SUFFIXES = {"S": "S", "CD": "D"}


def catalog():
    return read_json("catalogo/proyectos.json")


def periods():
    return catalog()["periodos"]


def period(key):
    if key not in periods():
        raise ValueError(f"period outside the coverage: {key}")
    return periods()[key]


def is_index(chamber):
    """An index of the Archive lists only the files that it keeps and does not give their outcome."""
    return "indice" in chamber


def periods_with_register():
    """The periods whose register can confirm the number of a bill."""
    return [key for key, data in periods().items() if not any(map(is_index, data["camaras"].values()))]


def read_register(path, fields=FIELDS):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != fields:
            raise ValueError(f"invalid header of the register: {path.name}")
        yield from reader


def rows(key):
    for code, chamber in period(key)["camaras"].items():
        fields = INDEX_FIELDS if is_index(chamber) else FIELDS
        for row in read_register(ROOT / chamber["archivo"], fields):
            yield code, row


def outcome(state):
    for kind, states in catalog()["disposiciones"].items():
        if state in states:
            return kind
    raise ValueError(f"state of a bill without a class: {state}")


def number(bill):
    found = IDENTIFIER.fullmatch(bill)
    if found is None:
        raise ValueError(f"invalid number of a bill: {bill}")
    return int(found[1])


def year_of(bill):
    found = IDENTIFIER.fullmatch(bill)
    if not found:
        raise ValueError(f"invalid identifier of a bill: {bill}")
    return int(found[2] or found[3])


def printed_number(bill):
    return int(PRINTED.fullmatch(bill)[1])


def chamber_of(bill):
    return SUFFIXES.get(bill.rpartition("-")[2], "C")


def portal_link(key, chamber, number):
    return f"{PORTAL}/{ROUTES[chamber]}/expediente/{key}/{number}"


def link(key, bill):
    if "pagina" in period(key):
        return f"{period(key)['pagina']}{printed_number(bill):05d}"
    return portal_link(key, chamber_of(bill), number(bill))


def row_link(key, code, row):
    chamber = period(key)["camaras"][code]
    if is_index(chamber):
        return f"{chamber['indice']}#page={row['pagina']}"
    return link(key, row["proyecto"])


def search(query="", state=None, kind=None, key=None):
    if kind is not None and kind not in catalog()["disposiciones"]:
        raise ValueError(f"unknown outcome: {kind}. Options: {', '.join(catalog()['disposiciones'])}")

    needle = plain(query)
    for chosen in [key] if key else periods():
        for code, row in rows(chosen):
            if state and row["estado"].casefold() != state.casefold():
                continue
            if kind and outcome(row["estado"]) != kind:
                continue
            if needle in plain(f'{row["proyecto"]} {row["titulo"]}'):
                yield chosen, code, row


@cache
def by_number(key, chamber="C"):
    return {
        printed_number(row["proyecto"]): row
        for code, row in rows(key)
        if code == chamber and not from_another_period(row["proyecto"], key)
    }


def from_another_period(printed, key):
    """The register of 2006 prints 44 bills of 2011 in place of its own."""
    return bool(IDENTIFIER.fullmatch(printed)) and period_of(printed) != key


def period_of(bill):
    """The period of the Congress that numbered the bill, or None if it has no register."""
    # The Constituent Congress kept its own numbers until July 1995, when another period began.
    if bill.endswith("-CCD"):
        return None
    return period_of_year(year_of(bill))


def period_of_year(year):
    return max((key for key in periods_with_register() if int(key) <= year), default=None)


def possible_years(filed):
    # The year of the number is the first of the legislative year, which begins between late July and August.
    day = date.fromisoformat(filed)
    if (7, 20) <= (day.month, day.day) <= (8, 15):
        return {day.year - 1, day.year}
    return {day.year if day.month >= 8 else day.year - 1}


def verify(bill):
    """Reject a number that the register of its Congress does not have or contradicts."""
    key = period_of(bill)
    if key is not None and bill not in period(key).get("leidos", {}):
        compare_with_register(bill, key)


def compare_with_register(bill, key):
    row = by_number(key, chamber_of(bill)).get(number(bill))
    if row is None:
        raise ValueError(f"bill missing from the register {key}: {bill}")
    printed = row["proyecto"]
    if IDENTIFIER.fullmatch(printed):
        if printed != bill:
            raise ValueError(f"bill different from the register {key}: {bill}, printed {printed}")
    elif year_of(bill) not in possible_years(row["presentacion"]):
        raise ValueError(f"year of the bill contrary to its filing on {row['presentacion']}: {bill}")


def bill_records():
    return records("proyectos")


def bill_record(key):
    if key not in bill_records():
        raise ValueError(f"bill file outside the coverage: {key}")
    return bill_records()[key]


def count(key):
    totals = {code: Counter() for code in period(key)["camaras"]}
    for code, row in rows(key):
        totals[code][outcome(row["estado"])] += 1
    return totals


def compare(earlier_rows, new_rows):
    old = {row["proyecto"]: row for row in earlier_rows}
    recent = {row["proyecto"]: row for row in new_rows}
    missing = sorted(old.keys() - recent.keys())
    if missing:
        raise ValueError(f"the capture omits bills already registered: {missing[:5]}")

    for key, row in recent.items():
        earlier = old.get(key)
        if earlier is None:
            yield key, "new", "", row["estado"]
            continue
        for field in FIELDS[1:]:
            if earlier[field] != row[field]:
                yield key, field, earlier[field], row[field]


def check_numbers_read(key):
    """Require that each number read in the bill itself be missing from the register or contradict it."""
    for bill, source in period(key).get("leidos", {}).items():
        require_https(source)
        try:
            compare_with_register(bill, key)
        except ValueError:
            continue
        raise ValueError(f"number read in the bill that the register {key} already confirms: {bill}")


def check_registers():
    require_https(catalog()["fuente"])
    for key, capture in periods().items():
        check_numbers_read(key)
        for code, chamber in capture["camaras"].items():
            date.fromisoformat(chamber["captura"])
            if is_index(chamber):
                require_https(chamber["indice"])
                total = check_index(ROOT / chamber["archivo"], key)
            else:
                total = check_register(ROOT / chamber["archivo"], historical="vista" in capture)
            if total != chamber["registros"]:
                raise ValueError(f"number of bills different from the published total for {key}, {CHAMBERS[code]}")
            yield key, CHAMBERS[code], total


def check_register(path, historical):
    seen = set()
    for row in read_register(path):
        bill = row["proyecto"]
        date.fromisoformat(row["presentacion"])
        outcome(row["estado"])
        form = PRINTED if historical else IDENTIFIER
        lacks_title = not row["titulo"] and not historical
        if not form.fullmatch(bill) or bill in seen or lacks_title:
            raise ValueError(f"incomplete or repeated entry of a bill: {bill}")
        seen.add(bill)
    return len(seen)


def check_index(path, key):
    """Count the rows of an index, which repeats numbers and leaves empty cells."""
    total = 0
    for row in read_register(path, INDEX_FIELDS):
        outcome(row["estado"])
        if row["presentacion"]:
            date.fromisoformat(row["presentacion"])
        for bill in row["proyecto"].split(","):
            form = IN_INDEX.fullmatch(bill)
            if form is None or form[1] != key:
                raise ValueError(f"invalid number in the index {path.name}: {bill}")
        total += 1
    return total


def check_records(votes):
    for key, file in bill_records().items():
        require_https(file["fuente"])
        for vote in file.get("votaciones", ()):
            if vote not in votes:
                raise ValueError(f"vote without a record in the bill {key}: {vote}")
        filed, resolved = file["presentacion"], file["resultado_fecha"]
        if None in (filed, resolved) and not file.get("brechas"):
            raise ValueError(f"bill without a date and without a declared gap: {key}")
        if filed and resolved and date.fromisoformat(resolved) < date.fromisoformat(filed):
            raise ValueError(f"outcome earlier than the filing of the bill: {key}")
    return len(bill_records())
