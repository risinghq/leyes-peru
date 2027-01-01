import csv
from collections import Counter
from datetime import date
from functools import cache

from laws.corpus import ROOT, plain, records, require_https

FIELDS = {
    "date", "body", "session", "stage", "text", "result", "source",
    "tallies", "roll_call", "statements", "gap", "chamber",
}
METHODS = {"texto del Diario", "llamado oral transcrito en el Diario", "OCR", "lectura visual"}
RESULTS = {"approved", "rejected", "short-of-the-required-votes"}
ROUNDS = {"first-vote", "second-vote", "vote-before-referendum"}
STAGES = ROUNDS | {"preliminary-motion", "reconsideration", "referral-to-referendum", "procedural-agreement"}
DIRECTIONS = ("in_favor", "against", "abstain")
LABELS = {"in_favor": "in favour", "against": "against", "abstain": "abstaining"}
# Until 1992 the number is that of the larger chamber, the Chamber of Deputies.
LEGAL_NUMBER = (("1992-12-30", 180), ("1995-07-26", 80), ("2011-07-26", 120), ("2026-07-26", 130))
BICAMERAL = LEGAL_NUMBER[-1][0]
CHAMBER_MEMBERS = {"D": 130, "S": 60}


@cache
def catalog():
    return records("votes")


def vote(key):
    if key not in catalog():
        raise ValueError(f"vote outside the coverage: {key}")
    return catalog()[key]


def name_list(key):
    path = ROOT / "votes" / f"{key}.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["name", "vote"]:
            raise ValueError(f"invalid header of the list of names: {path.name}")
        return [(row["name"].strip(), row["vote"]) for row in reader]


def identity(name):
    return " ".join(plain(name).replace(",", " ").split())


def words(name):
    return set(identity(name).split())


def statements(record):
    for direction in DIRECTIONS:
        for name in record.get("statements", {}).get(direction, ()):
            yield name, direction


def votes_of(legislator):
    wanted = words(legislator)
    for key, record in catalog().items():
        cast = [(*entry, "list") for entry in name_list(key)] if "roll_call" in record else []
        cast += [(*entry, "statement") for entry in statements(record)]
        for name, direction, origin in cast:
            if wanted <= words(name):
                yield key, record, name, direction, origin


def member(key, name, members):
    if identity(name) in members:
        return identity(name)

    matching = [candidate for candidate in members if words(name) <= words(candidate)]
    if len(matching) > 1:
        raise ValueError(f"statement that matches several members of the list: {key}, {name}")
    return matching[0] if matching else identity(name)


def final_votes(key):
    cast = {identity(name): direction for name, direction in name_list(key)}
    members = tuple(cast)
    for name, direction in statements(vote(key)):
        cast[member(key, name, members)] = direction
    return Counter(cast.values())


def ruling_count(record):
    return next((count for count in record.get("tallies", ()) if count.get("prevails")), None)


def in_favour(key):
    record = vote(key)
    if ruling_count(record):
        return ruling_count(record)["in_favor"]
    if "roll_call" in record:
        return final_votes(key)["in_favor"]
    return max((count["in_favor"] for count in record.get("tallies", ())), default=None)


def chambers_on(day):
    """The chambers that must approve a reform voted on DAY. A Congress of one chamber is not named."""
    return tuple(CHAMBER_MEMBERS) if day >= BICAMERAL else (None,)


def legal_number(key, day, chamber=None):
    if chamber:
        return CHAMBER_MEMBERS[chamber]
    for limit, total in LEGAL_NUMBER:
        if day < limit:
            return total
    raise ValueError(f"legal number of members not recorded for the vote {key}, of {day}")


def required_votes(key, record):
    if record["stage"] not in ROUNDS:
        return None
    members = legal_number(key, record["date"], record.get("chamber"))
    if record["stage"] == "vote-before-referendum":
        return members // 2 + 1
    return members * 2 // 3 + 1


def check_form(key, record):
    if record.keys() - FIELDS:
        raise ValueError(f"unknown fields in the vote {key}: {sorted(record.keys() - FIELDS)}")
    date.fromisoformat(record["date"])
    if record["date"] not in key:
        raise ValueError(f"the date does not match the identifier: {key}")
    if record.get("chamber") not in chambers_on(record["date"]):
        raise ValueError(f"chamber missing or wrong for the date in the vote {key}: {record.get('chamber')}")
    if record["stage"] not in STAGES or record["result"] not in RESULTS:
        raise ValueError(f"unknown stage or result: {key}")
    if "roll_call" not in record and not record.get("gap"):
        raise ValueError(f"vote without a list of names and without a declared gap: {key}")


def check_sources(record):
    require_https(record["source"])
    for count in record.get("tallies", ()):
        require_https(count["source"])
    for part in ("roll_call", "statements"):
        if part in record:
            require_https(record[part]["source"])


def check_list(key, record):
    nominal = record["roll_call"]
    rows = name_list(key)
    if nominal.get("method") not in METHODS:
        raise ValueError(f"unknown reading method: {key}")
    if any(direction not in DIRECTIONS or not name for name, direction in rows):
        raise ValueError(f"empty name or unknown vote: {key}")

    explained = "difference" in nominal
    if len({identity(name) for name, _ in rows}) != len(rows) and not explained:
        raise ValueError(f"repeated names: {key}")
    if Counter(direction for _, direction in rows) != Counter(nominal["tally"]):
        raise ValueError(f"the count of the names does not match: {key}")
    if not matches_a_count(record) and not explained:
        raise ValueError(f"the list matches no announced count and does not explain the difference: {key}")
    return len(rows)


def matches_a_count(record):
    own = [record["roll_call"]["tally"].get(direction, 0) for direction in DIRECTIONS]
    return any(
        [count.get(direction, 0) for direction in DIRECTIONS] == own for count in record.get("tallies", ())
    )


def check_ruling_count(key, record):
    marked = [count["prevails"] for count in record.get("tallies", ()) if "prevails" in count]
    if not marked:
        return
    if marked != [True]:
        raise ValueError(f"only one count can rule, marked with true: {key}")
    if "difference" not in record.get("roll_call", {}):
        raise ValueError(f"a count rules only if the list of names explains its difference: {key}")

    ruling, gathered = ruling_count(record), final_votes(key)
    totals = [ruling.get(direction, -1) for direction in DIRECTIONS]
    if sum(totals) <= gathered.total() or any(
        total < gathered[direction] for direction, total in zip(DIRECTIONS, totals)
    ):
        raise ValueError(f"the ruling count does not complete the list of names and its statements: {key}")


def check_threshold(key, record):
    required, gathered = required_votes(key, record), in_favour(key)
    if required is None or gathered is None:
        return
    if (record["result"] == "approved") != (gathered >= required):
        raise ValueError(f"result incompatible with the votes: {key}, {gathered} of {required} required")


def check(ordinary_laws=frozenset()):
    individual = 0
    for key, record in catalog().items():
        check_form(key, record)
        check_sources(record)
        if "roll_call" in record:
            individual += check_list(key, record)
        check_ruling_count(key, record)
        if key not in ordinary_laws:
            check_threshold(key, record)
    lists = {path.stem for path in (ROOT / "votes").glob("*.csv")}
    expected = {key for key, record in catalog().items() if "roll_call" in record}
    if lists != expected:
        raise ValueError(f"lists of names without a record: {sorted(lists ^ expected)}")
    return len(catalog()), len(lists), individual
