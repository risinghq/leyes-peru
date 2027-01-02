"""Write the name lists that the minutes and the Diario de los Debates print as running text, since 2001."""

import argparse
import re
from pathlib import Path

from laws import bill_files, legislators, vote_sheets
from laws.votes import DIRECTIONS, identity
from tools import vote_lists
from tools.name_recognition import recognize

# The text of some Diarios loses the spaces between words.
LIST_HEADING = re.compile(
    r"congresistas?\s*que\s*(?:(?:han\s*)?(vot\w+?)\s*(a\s*favor|en\s*contra)|se\s*(?:han\s*)?abst\w+)\s*:", re.IGNORECASE
)
JOINED_WORDS = re.compile(r"(?<=[a-záéíóúñ,])(?=[A-ZÁÉÍÓÚÑ])")
# Some lists have no full stop, and only the heading of the next one ends them.
END_OF_LIST = re.compile(r"[.”\"]|Señor")
# The Comisión Permanente lists its full members first and then their substitutes.
KIND_OF_MEMBER = re.compile(r",?\s*\(miembros?\s[^)]*\)\s*;?(?:\s+y\b)?")
RENGIFO = re.compile(r"(?:(Marciano|Wilmer) Rengifo Ruiz|Rengifo Ruiz \((Marciano|Wilmer)\))")
PAGE_HEADER = re.compile(r"^.*(LEGISLATURA ORDINARIA|Diario de los Debates).*$", re.MULTILINE)
# The Diario inserts text of the other column between the lists of one vote.
LETTERS_BETWEEN_LISTS = 2500
LETTERS_OF_THE_TITLE = 160


def tidy(text):
    text = PAGE_HEADER.sub(" ", text)
    text = re.sub(r"\xad\s*|(?<=[a-zé])-\s*\n\s*(?=[a-z])", "", text)
    return re.sub(r"\s+", " ", JOINED_WORDS.sub(" ", text))


def direction_of(heading):
    phrase = (heading[2] or "abstencion").lower()
    return "in_favor" if "favor" in phrase else "against" if "contra" in phrase else "abstain"


def roll_calls(text, members):
    """Each roll call of the document: where it starts and the names that it prints under each direction."""
    found, previous_end = [], None
    for heading in LIST_HEADING.finditer(text):
        direction = direction_of(heading)
        end = END_OF_LIST.search(text, heading.end())
        until = end.start() if end else len(text)

        is_near = found and heading.start() - previous_end <= LETTERS_BETWEEN_LISTS
        if not is_near or direction in found[-1][1]:
            found.append((heading.start(), {}))
        found[-1][1][direction] = split_names(text[heading.end() : until], members)
        previous_end = until
    return found


def split_names(printed, members):
    known = {surnames(member) for member in members}
    printed = KIND_OF_MEMBER.sub(",", printed)
    names = [name.strip() for name in re.split(r",| y (?=[A-ZÁÉÍÓÚ])", printed) if name.strip()]
    return [with_initial(part) for name in names for part in split_joined(name, known)]


def split_joined(name, known):
    """The minutes miss some comma: «Villanueva Núñez Yanarico Huanca» are two legislators."""
    pieces = name.split()
    for cut in range(1, len(pieces)):
        parts = [" ".join(pieces[:cut]), " ".join(pieces[cut:])]
        if all(surnames(part) in known for part in parts):
            return parts
    return [name]


def with_initial(name):
    """The first name, before or after the surname, tells apart the two Rengifo Ruiz of 2001-2006."""
    if found := RENGIFO.fullmatch(name):
        return f"Rengifo Ruiz, {(found[1] or found[2])[0]}."
    return name


def matches(lists, votes):
    return all(len(lists.get(direction, ())) == votes.get(direction, 0) for direction in DIRECTIONS)


def surnames(name):
    return identity(name.partition(",")[0].partition("(")[0])


def identify(lists, members):
    votes, doubts = {}, []
    for direction, printed in lists.items():
        for read, name in zip(printed, recognize(printed, members)):
            namesakes = [member for member in members if surnames(member) == surnames(read)]
            # The lists of the Comisión Permanente are not alphabetical, so the order does not complete the names.
            name = namesakes[0] if len(namesakes) == 1 else name
            if name is None or name in votes or (len(namesakes) > 1 and "," not in read):
                doubts.append(read)
            else:
                votes[name] = direction
    return votes, doubts


def names_the_bill(title, record):
    bills = [record.get("bill") or "", *record.get("joined_bills", ())]
    numbers = {bill.partition("/")[0].lstrip("0") for bill in bills} - {""}
    return any(re.search(rf"\b{number}\b", title) for number in numbers)


def title_before(text, start):
    return text[max(0, start - LETTERS_OF_THE_TITLE) : start]


def choose(exact, text, record):
    """The roll call that adds up to the count and names a bill of the law: two votes of a session can have one count."""
    exact = [(start, lists) for start, lists in exact if names_the_bill(title_before(text, start), record)]
    return exact[0] if len(exact) == 1 else None


def show_candidates(found, text, record, votes):
    """What a person needs to settle a vote: the roll calls that add up, or that name a bill of the law."""
    for start, lists in found:
        title = title_before(text, start)
        if matches(lists, votes) or names_the_bill(title, record):
            print(f"  at {start} «{title}» {[len(lists.get(direction, ())) for direction in DIRECTIONS]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("texts", type=Path, help="folder with the text of each document, <document>.txt")
    parser.add_argument("--write", action="store_true", help="write the lists; without this they are only shown")
    parser.add_argument(
        "--accept", nargs="+", default=[], metavar="KEY@START", help="roll calls that a person checked and name no bill"
    )
    args = parser.parse_args()

    catalog = bill_files.catalog()
    for law, step in vote_sheets.steps_without_list():
        path = args.texts / f"{vote_sheets.document(step['source'])}.txt"
        if not path.is_file():
            continue

        text, members = tidy(path.read_text(encoding="utf-8")), legislators.members(step)
        found = roll_calls(text, members)
        exact = [(start, lists) for start, lists in found if matches(lists, step["tally"])]
        key = vote_sheets.key_of(step)
        print(f"{key} {law} {step['tally']}: {len(exact)} of {len(found)} roll calls add up to the count")
        chosen = next((call for call in exact if f"{key}@{call[0]}" in args.accept), None) or choose(exact, text, catalog[law])
        if not chosen:
            show_candidates(found, text, catalog[law], step["tally"])
            continue

        start, lists = chosen
        votes, doubts = identify(lists, members)
        print(f"  «{title_before(text, start)}» doubts: {doubts}")
        if args.write and not doubts:
            vote_lists.write(step, votes)


if __name__ == "__main__":
    main()
