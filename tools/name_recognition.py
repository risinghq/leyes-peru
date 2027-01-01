"""Find which legislator each name read in a list of votes belongs to."""

import re
from difflib import SequenceMatcher
from itertools import groupby

from laws.votes import identity

MINIMUM_SIMILARITY = 0.75
MINIMUM_SIMILARITY_IN_ITS_PLACE = 0.4
INITIAL = re.compile(r", \w?\W*$")


def recognize(read, members):
    """Which legislator each name read belongs to, from the most to the least similar and without repeating any."""
    spellings = {identity(spelling): name for name, others in members.items() for spelling in (name, *others)}
    recognized = {}
    for position, printed in enumerate(read):
        name = spellings.get(identity(printed))
        if name and name not in recognized.values():
            recognized[position] = name

    pairs = sorted(
        (
            (similarity(printed, spelling), position, name)
            for position, printed in enumerate(read)
            if position not in recognized
            for name, others in members.items()
            for spelling in (name, *others)
        ),
        reverse=True,
    )
    for score, position, name in pairs:
        if score < MINIMUM_SIMILARITY:
            break
        if position not in recognized and name not in recognized.values():
            recognized[position] = name

    names = [recognized.get(position) for position in range(len(read))]
    return complete_by_order(read, names, sorted(members, key=identity))


def complete_by_order(read, names, order):
    """The sheet is alphabetical: a very blurred name can only be one of those missing between its two neighbours."""
    complete, previous = [], -1
    for is_unnamed, group in groupby(enumerate(names), key=lambda pair: pair[1] is None):
        positions = [position for position, _ in group]
        if not is_unnamed:
            complete += [names[position] for position in positions]
            previous = order.index(complete[-1])
            continue

        following = positions[-1] + 1
        until = order.index(names[following]) if following < len(names) else len(order)
        missing = [name for name in order[previous + 1 : until] if name not in names]
        complete += place([read[position] for position in positions], missing)
    return complete


def place(read, missing):
    """The most similar assignment in order, or none if some name resembles nobody."""
    # best[n] is the best assignment of the first n names read to the members seen so far.
    best = [(0, [])] + [None] * len(read)
    for name in missing:
        for count in range(len(read), 0, -1):
            score = direct_similarity(read[count - 1], name) if best[count - 1] else 0
            if score >= MINIMUM_SIMILARITY_IN_ITS_PLACE:
                total, chosen = best[count - 1]
                options = [best[count], (total + score, [*chosen, name])]
                best[count] = max(filter(None, options))
    return best[-1][1] if best[-1] else [None] * len(read)


def direct_similarity(printed, name):
    return SequenceMatcher(None, identity(printed), identity(name), autojunk=False).ratio()


def similarity(printed, name):
    if INITIAL.search(printed) and not INITIAL.search(name):
        name = name[: name.find(",") + 3] + "."
    one, other = identity(printed), identity(name)
    comparison = SequenceMatcher(None, one, other, autojunk=False)
    is_possible = comparison.real_quick_ratio() >= MINIMUM_SIMILARITY <= comparison.quick_ratio()
    return comparison.ratio() if is_possible else 0
