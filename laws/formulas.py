"""The formulas around a law in the gazette: its heading, the promulgation and the signatures."""

import re

DETAIL = "Fórmula de promulgación y firmas."

CLOSING = re.compile(
    r"(comuniquese (al (señor )?presidente|a la (señora )?presidenta) (constitucional )?de la republica para su promulgacion"
    r"|por ?tanto (\w )?mando (que )?se publique y cumpla"
    r"|por tanto (no )?habiendo sido (reconsiderada la ley por el congreso|promulgada)"
    r"|publiquese comuniquese y cumplase dada en el palacio del congreso"
    r"|comuniquese al poder ejecutivo para su promulgacion"
    r"|dad[oa] en la casa de gobierno( en lima)? a( los)?)\b"
)
# Up to the title of the law. A legislative decree first states the delegation from Congress.
# Optical recognition sometimes reads the 1 of the label as an l.
HEADING = re.compile(
    r"(?P<antes>.*?)\bpor cuanto\b.*\bha dado (la ley siguiente|el siguiente decreto (legislativo|ley)|el decreto (legislativo|ley) siguiente)\b"
    r"(?P<titulo>.*?)(?P<rotulo> articulo (1|l|unico))?"
)
FINAL_LABEL = re.compile(r" articulo (1|l|unico)$")
PROMULGATOR = re.compile(r"\bpresident[ea]\b")
# What Congress cites when it promulgates a law that the president objected to or did not sign.
BASIS_OF_PROMULGATION = re.compile(r"\barticulos? 108 de la constitucion politica( del (peru|estado))?( y 80 del reglamento del congreso)?\b")
# The one that follows the signatures of Congress, with its own signatures.
SECOND_FORMULA = re.compile(r"\bpor tanto\b")
HAS_GIVEN = re.compile(r"\bha dado (la ley siguiente|el siguiente decreto (legislativo|ley)|el decreto (legislativo|ley) siguiente)\b")
# The gazette sometimes prints «ha dado la Ley siguiente» twice, for the president and for Congress.
WORDS_BETWEEN_TWO_FORMULAS = 12
# A shorter piece of the preamble can also be a sentence that the law lost.
WORDS_OF_A_PIECE = 8
WORDS_OF_THE_CLOSING = 120
WORDS_OF_TWO_CLOSINGS = 170
# All the ministers sign a decree law, and sometimes the president and a few of them sign again.
WORDS_OF_A_CABINET = 400
# A minister by portfolio or, under the military governments, by rank.
SIGNATORY = re.compile(
    r"\bministr[oa] (de|del|en)\b"
    r"|\b(general|teniente|mayor|contralmirante|vicealmirante|vice almirante|almirante|coronel) (de (division|brigada)|general|fap|ap|ep|a p|e p)\b"
)
SIGNATORIES_OF_A_CABINET = 5
WORDS_OF_THE_TITLE = 50

# What the signatures never name. If it appears, something to read follows the formula.
TEXT_OF_THE_LAW = re.compile(r"\b(anexos?|glosario|definicion(es)?|articulos?|disposicion(es)?|formularios?|cuadros?|tablas?|incisos?|numeral(es)?)\b")


def fits(text, maximum):
    return len(text.split()) <= maximum and not TEXT_OF_THE_LAW.search(text)


def without_spaces(text):
    """The extraction of a PDF joins and splits words."""
    return text.replace(" ", "")


def is_from_title(stretch, title):
    """An unbroken piece of the title, which the gazette sometimes splits between two columns."""
    return without_spaces(FINAL_LABEL.sub("", stretch)) in without_spaces(title)


def preamble_of(publication):
    """What the publication prints before the law: who promulgates it and, in a legislative decree, why it is issued."""
    formula = HAS_GIVEN.search(publication)
    if not formula:
        return ""
    second = HAS_GIVEN.search(publication, formula.end())
    if second and len(publication[formula.end() : second.start()].split()) <= WORDS_BETWEEN_TWO_FORMULAS:
        return publication[: second.end()]
    return publication[: formula.end()]


def is_from_preamble(stretch, title, preamble):
    """An unbroken piece of the preamble, which the gazette splits between columns. The title follows the last piece."""
    found = list(HAS_GIVEN.finditer(stretch))
    cut = found[-1].end() if found else len(stretch)
    piece, rest = stretch[:cut], stretch[cut:]
    if not found and len(piece.split()) < WORDS_OF_A_PIECE:
        return False
    if f" {piece} " not in f" {preamble} ":
        return False
    return not rest or is_from_title(rest, title)


def is_heading(heading, title):
    before, printed = heading["antes"], heading["titulo"]
    if not PROMULGATOR.search(before) or len(before.split()) > WORDS_OF_THE_TITLE:
        return False
    return without_spaces(printed) in without_spaces(title) or fits(printed, WORDS_OF_THE_TITLE)


def maximum_closing_words(stretch):
    if len(SIGNATORY.findall(stretch)) >= SIGNATORIES_OF_A_CABINET:
        return WORDS_OF_A_CABINET
    return WORDS_OF_TWO_CLOSINGS if SECOND_FORMULA.search(stretch) else WORDS_OF_THE_CLOSING


def is_closing(stretch):
    return fits(BASIS_OF_PROMULGATION.sub("", stretch), maximum_closing_words(stretch))


def is_formula(stretch, title, preamble=""):
    """Recognize a stretch of the law with that title and that preamble. All arrive as words without accents.

    One longer than the formula and its signatures can have text of the law
    after it, and a person decides it.
    """
    if is_from_title(stretch, title) or is_from_preamble(stretch, title, preamble):
        return True
    heading = HEADING.fullmatch(stretch)
    if heading and is_heading(heading, title):
        return True
    return bool(CLOSING.match(stretch)) and is_closing(stretch)
