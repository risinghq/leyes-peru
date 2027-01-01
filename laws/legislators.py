from laws.corpus import read_json
from laws.votes import identity

FILE = "catalogo/congresistas.json"
# The Congress elected in 2016 was dissolved in 2019. The one of 2020 completed its term with other members.
TERMS = (
    ("2001-2006", "2001-07-27"),
    ("2006-2011", "2006-07-27"),
    ("2011-2016", "2011-07-27"),
    ("2016-2019", "2016-07-27"),
    ("2020-2021", "2020-03-16"),
    ("2021-2026", "2021-07-27"),
    ("2026-2031", "2026-07-27"),
)
FIRST_DATE = TERMS[0][1]


def catalog():
    return read_json(FILE)


def term_of(day):
    for term, start in reversed(TERMS):
        if start <= day:
            return term
    raise ValueError(f"date earlier than the first list of legislators: {day}")


def list_name(day, chamber=None):
    """The name of the list in the catalog: since 2026 there is one for each chamber, such as `2026-2031-S`."""
    return f"{term_of(day)}-{chamber}" if chamber else term_of(day)


def members(step):
    """The members who could vote in the step and the other ways in which the sheets write their names."""
    return catalog()[list_name(step["fecha"], step.get("camara"))]


def check():
    for term, names in catalog().items():
        if term.removesuffix("-S").removesuffix("-D") not in dict(TERMS):
            raise ValueError(f"term without a start date: {term}")
        spellings = [identity(spelling) for name, others in names.items() for spelling in (name, *others)]
        if len(set(spellings)) != len(spellings):
            raise ValueError(f"legislator repeated in the list of {term}")
    return sum(map(len, catalog().values()))
