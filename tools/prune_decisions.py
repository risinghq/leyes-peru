"""Remove from contraste.json the decisions that are no longer needed.

They are left over when the reader improves and the difference disappears, or
when a rule decides it. The command prints each one that it removes: if the
difference changed its text, it must be decided again.
"""

import argparse

from laws import comparison, law_folder
from laws.corpus import ROOT, to_json


def is_needed(decision, pending):
    return any(unit == decision["unidad"] and text.startswith(decision["empieza"]) for unit, text in pending)


def pending_differences(key):
    """The differences that wait for a registered decision."""
    different = comparison.differences(key)
    by_rule = comparison.decided_by_rule(key, different)
    return [difference for place, difference in enumerate(different) if place not in by_rule]


def prune(key):
    """Save the decisions that are needed and return the others."""
    decisions = law_folder.entries(key, "contraste")
    if not decisions:
        return []
    pending = pending_differences(key)
    useful = [decision for decision in decisions if is_needed(decision, pending)]
    leftover = [decision for decision in decisions if decision not in useful]
    if not leftover:
        return []

    file = ROOT / law_folder.path(key, "contraste")
    if useful:
        file.write_text(to_json(useful), encoding="utf-8")
    else:
        file.unlink()
    return leftover


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="+", metavar="KEY")

    for key in parser.parse_args().keys:
        for decision in prune(key):
            print(f"{key}: {decision['unidad']}, {decision['clase']}, «{decision['empieza']}»")


if __name__ == "__main__":
    main()
