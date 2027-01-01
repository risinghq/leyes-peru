"""The lines of a single ordered text (TUO) that say which older article each text comes from.

The decree that ordered the law prints «(Art. 20, inc. a), Dec. Leg. Nº 708)» under
each article, or «(Texto según el artículo 20 del Decreto Legislativo Nº 861)».
That line describes the ordering. It is not a paragraph of the law.
"""

import re

from laws import grammar as g

UNIT_OF_ORIGIN = r"(?:Arts?\.|Artí\.|Artículos?|Definiciones,|Tit\.\s*Prel\.|(?:\w+\s+){1,2}Disposición)"
LAW_OF_ORIGIN = r"(?:Dec\.\s*Leg\.|Decreto\s+Legislativo|Ley)"
WORDING_OF_ORIGIN = r"Textos?\s+(?:según|incorporados?|adicionados?|agregados?)\b"
ORIGIN = re.compile(rf"^\((?:{UNIT_OF_ORIGIN}|{WORDING_OF_ORIGIN}).*?{LAW_OF_ORIGIN}\s+[N\d]")


def remove(lines):
    """The «(*)» after the origin belongs to the previous paragraph."""
    kept = []
    for number, line in lines:
        text = g.compact(line)
        if not ORIGIN.match(text):
            kept.append((number, line))
            continue

        _, marks = g.split_marks(g.without_correction_notice(text).strip())
        if marks:
            pass_marks(kept, marks)
    return kept


def pass_marks(lines, marks):
    position = next(i for i in range(len(lines) - 1, -1, -1) if g.compact(lines[i][1]))
    number, line = lines[position]
    lines[position] = number, f"{line.rstrip()} {' '.join(marks)}"
