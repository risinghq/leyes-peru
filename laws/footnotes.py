"""Numbered footnotes of a single ordered text (TUO).

A TUO numbers its own notes: it prints the call «(11)» before the paragraph and,
further down, the note «(11) Párrafo modificado por…». The note tells of a change
that the text of the TUO already includes, so it does not open a new version.
"""

import re

from laws import acts as a
from laws import grammar as g

CALL = re.compile(r"^\(\d{1,3}\)\s*(?=\S)")


def remove(lines, base, commencements):
    """Remove the calls and the notes about changes earlier than the base date.

    A note about a later act is not from the TUO. SPIJ added it, so it stays.
    """
    for number, line in lines:
        text = g.compact(line)
        call = CALL.match(text)
        if call is None:
            yield number, line
            continue

        rest = text[call.end():]
        act = a.read_act(rest, commencements)
        if act is None:
            yield number, rest
        elif act.publication.isoformat() >= base:
            yield number, line
