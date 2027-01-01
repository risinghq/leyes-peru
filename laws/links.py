"""The bill that the historical archive of Congress publishes as the origin of each law."""

import csv
from functools import cache

from laws import bills
from laws.corpus import ROOT, require_https

FILE = "proyectos/leyes-1995-2021.csv"
FIELDS = ("periodo", "expediente", "proyecto", "ley")


@cache
def by_law():
    laws = {}
    with (ROOT / FILE).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f"invalid header of links: {FILE}")
        for row in reader:
            laws.setdefault(f"ley-{row['ley']}", []).append(row)
    return laws


def views():
    """The view of digital bill files of each period of the historical archive."""
    return {key: data["expedientes"] for key, data in bills.periods().items() if "expedientes" in data}


def pages(law):
    return [f"{views()[row['periodo']]}/{row['expediente']}" for row in by_law().get(law, ())]


def verify(law, registered):
    """Require that the record of a law include the bill that Congress attributes to it."""
    own = {(bills.period_of(bill), bills.number(bill)) for bill in registered}
    for row in by_law().get(law, ()):
        if (row["periodo"], int(row["proyecto"])) not in own:
            raise ValueError(f"bill {row['proyecto']} of period {row['periodo']} missing from the record of {law}")


def check():
    for view in views().values():
        require_https(view)
    return len(by_law())
