"""The index by subject of SPIJ, and what the archive has of its laws."""

import csv
import re
from collections import Counter
from datetime import date
from itertools import groupby

from laws import compilation, inventory
from laws.corpus import ROOT, plain, read_json, require_https

FIELDS = ("identificador", "norma", "titulo", "materias")
DISCARD_FIELDS = ("identificador", "estado", "nota")
DISCARDS = ("derogada", "enlace errado")
STATES = ("con texto", "solo como acto", "ausente", *DISCARDS)

LAW = re.compile(
    r"\b(decreto legislativo|d\. ?leg(?:islativo)?\.?|decreto ley|d\. ?ley|d\. ?l\.?|ley),? ?"
    r"(?:n ?[°ºª.o]{0,2})? ?(\d[\d.]*)"
)
OTHER_ACT = re.compile(r"(?:decreto|resolucion|circular|directiva|ordenanza|acuerdo|d\.|r\.)(?:(?! que )\D){0,90}\d")
ARTICLES = re.compile(r"[,.]? *(?:arts?\b|art[ií]culos?\b|cap[ií]tulo\b|disp\b).*$", re.IGNORECASE)
# «D. L. N° 21941» is a decree-law and «D. L. N° 1070» a legislative decree: only the number tells them apart.
LAST_LEGISLATIVE_DECREE = 9999
LAW_IN_KEY = re.compile(r"-(ley|dl|dleg)-(\d+)\b")


def catalog():
    return read_json("catalogo/indice-spij.json")


def read_table(file, fields):
    with (ROOT / file).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != fields:
            raise ValueError(f"invalid header in {file}")
        return list(reader)


def rows():
    return read_table(catalog()["archivo"], FIELDS)


def discards():
    """The laws that were read and are not archived: the repealed ones and those that the index links wrongly."""
    return read_table(catalog()["descartes"], DISCARD_FIELDS)


def is_number_of_act(text):
    bare = plain(text)
    return bool(LAW.match(bare) or OTHER_ACT.match(bare))


def mentions(links):
    """Each mention of a law: the index spreads its title and its number over consecutive links."""
    for identifier, group in groupby(links, key=lambda link: link[0]):
        texts = [" ".join(text.split()) for _, text in group if text.strip()]
        numbers = [ARTICLES.sub("", text) for text in texts if is_number_of_act(text)]
        titles = [text for text in texts if not is_number_of_act(text)]
        yield identifier, numbers[:1], titles[:1]


def gather(by_subject):
    """One row for each law, with the number and the title that its subjects repeat most."""
    laws = {}
    for subject, links in by_subject.items():
        for identifier, number, title in mentions(links):
            if identifier in by_subject:
                continue
            numbers, titles, subjects = laws.setdefault(identifier, (Counter(), Counter(), {}))
            numbers.update(number)
            titles.update(title)
            subjects[subject] = None

    for identifier in sorted(laws, key=lambda key: int(key[1:])):
        numbers, titles, subjects = laws[identifier]
        law, title = (max(tally, key=tally.get, default="") for tally in (numbers, titles))
        yield dict(zip(FIELDS, (identifier, law, title, " ".join(subjects))))


def law_id(name, number):
    """Laws and decree-laws share one numbering. Legislative decrees have their own."""
    figure = int(number.replace(".", ""))
    is_law = "ley" in name or figure > LAST_LEGISLATIVE_DECREE
    return ("ley" if is_law else "decreto legislativo", figure)


def laws_in_key(key):
    return {law_id(*pair) for pair in LAW_IN_KEY.findall(key)}


def cited_laws(text):
    return {law_id(*pair) for pair in LAW.findall(plain(text))}


def law_of(row):
    found = LAW.match(plain(row["norma"]))
    return law_id(*found.groups()) if found else None


def laws_with_text():
    """Those that an archived law or its row in the inventory names: this way a single ordered text covers its law."""
    archived = inventory.covered()
    laws = {key: record for key, record in compilation.instruments().items() if "reglamento" not in key}

    names = [f"{row['titulo']} {row['norma']}" for row in inventory.rows() if row["id"] in archived]
    names += [record["titulo"] for record in laws.values()]
    return set().union(*map(laws_in_key, laws), *map(cited_laws, names))


def laws_as_act():
    return set().union(*(cited_laws(key.replace("-", " ")) for key in compilation.acts()))


def states():
    captures = {capture["id"] for record in compilation.instruments().values() for capture in record["capturas"]}
    with_text, as_act = laws_with_text(), laws_as_act()
    discarded = {discard["identificador"]: discard["estado"] for discard in discards()}

    for row in rows():
        key = law_of(row)
        if not key:
            continue
        if row["identificador"] in captures or key in with_text:
            yield row, "con texto"
        elif row["identificador"] in discarded:
            yield row, discarded[row["identificador"]]
        else:
            yield row, "solo como acto" if key in as_act else "ausente"


def outside_the_lists(registered):
    """A law without text in SPIJ is archived from its publication: the number in its key links it to the index."""
    identifiers = {row["identificador"] for row in registered}
    laws = {law_of(row) for row in registered}
    return [
        key
        for key, record in compilation.instruments().items()
        if "inventario" not in record
        and identifiers.isdisjoint(capture["id"] for capture in record["capturas"])
        and laws.isdisjoint(laws_in_key(key))
    ]


def check_discards(identifiers):
    seen = set()
    for discard in discards():
        identifier = discard["identificador"]
        if identifier not in identifiers or identifier in seen:
            raise ValueError(f"discard repeated or foreign to the SPIJ index: {identifier}")
        if discard["estado"] not in DISCARDS or not discard["nota"]:
            raise ValueError(f"discard without a state or without a note: {identifier}")
        seen.add(identifier)


def check():
    require_https(catalog()["fuente"])
    date.fromisoformat(catalog()["captura"])
    registered = rows()
    if len({row["identificador"] for row in registered}) != len(registered):
        raise ValueError("the SPIJ index repeats an identifier")
    if len(registered) != catalog()["registros"]:
        raise ValueError("the SPIJ index does not have the rows that it declares")
    if foreign := {subject for row in registered for subject in row["materias"].split()} - catalog()["materias"].keys():
        raise ValueError(f"subjects without a name in the SPIJ index: {sorted(foreign)}")

    identifiers = {row["identificador"] for row in registered}
    check_discards(identifiers)
    if loose := outside_the_lists(registered):
        raise ValueError(f"instruments without a row in the inventory or in the SPIJ index: {loose}")
    return len(registered)
