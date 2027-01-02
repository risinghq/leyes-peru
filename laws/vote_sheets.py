"""The lists of names that the vote sheets of the laws that change the codes print."""

import csv
from collections import Counter
from hashlib import sha1

from laws import bill_files, legislators
from laws.corpus import ROOT
from laws.votes import DIRECTIONS, words

FOLDER = ROOT / "votes" / "laws"


def document(source):
    """Identify the PDF, which can gather several sheets."""
    return sha1(source.partition("#")[0].encode()).hexdigest()[:12]


def key_of(step):
    """The name of the file comes from the date and the source: the laws that cite the same sheet share its list."""
    return f'{step["date"]}-{sha1(step["source"].encode()).hexdigest()[:8]}'


def steps_with_count():
    for law, record in bill_files.catalog().items():
        for step in record.get("steps", ()):
            if "tally" in step:
                yield law, step


def needs_list(step):
    """Whether a count waits for its list: Congress publishes names since 2001 and nothing explains their absence."""
    return "tally" in step and step["date"] >= legislators.FIRST_DATE and "without_list" not in step and not has_list(step)


def steps_without_list():
    for law, step in steps_with_count():
        if needs_list(step):
            yield law, step


def path_of(step):
    return FOLDER / f"{key_of(step)}.csv"


def has_list(step):
    return "tally" in step and "source" in step and path_of(step).is_file()


def name_list(step):
    with path_of(step).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["name", "vote"]:
            raise ValueError(f"invalid header of the list of names: {path_of(step).name}")
        return [(row["name"], row["vote"]) for row in reader]


def votes_of(legislator):
    wanted = words(legislator)
    for law, step in steps_with_count():
        if has_list(step):
            for name, direction in name_list(step):
                if wanted <= words(name):
                    yield law, step, name, direction


def check_list(law, step):
    rows = name_list(step)
    names = [name for name, _ in rows]
    tally = Counter(direction for _, direction in rows)
    if "without_list" in step:
        raise ValueError(f"list of a count that is declared without a list in {law}, {step['date']}: {path_of(step).name}")
    if foreign := set(names) - legislators.members(step).keys():
        raise ValueError(f"names outside the list of legislators in {path_of(step).name}: {sorted(foreign)}")
    if len(set(names)) != len(names):
        raise ValueError(f"repeated names: {path_of(step).name}")
    if tally.keys() - set(DIRECTIONS) or any(tally[direction] != step["tally"].get(direction, 0) for direction in DIRECTIONS):
        raise ValueError(f"the list does not add up to the count of {law}, {step['date']}: {path_of(step).name}")
    return len(rows)


def check():
    cited = {}
    for law, step in steps_with_count():
        if has_list(step):
            cited[path_of(step).name] = check_list(law, step)
    if leftover := {file.name for file in FOLDER.glob("*.csv")} - cited.keys():
        raise ValueError(f"lists that no bill file cites: {sorted(leftover)}")
    if missing := [f"{law}, {step['date']}" for law, step in steps_without_list()]:
        raise ValueError(f"counts without a list of names or a reason: {missing}")
    return len(cited), sum(cited.values())
