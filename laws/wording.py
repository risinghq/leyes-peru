"""The words of a text, without what two printings of the same text write differently."""

import re

from laws import grammar

WORD = re.compile(r"\w+")
LIGATURES = str.maketrans({"ﬁ": "fi", "ﬂ": "fl"})
LINE_BREAK = re.compile(r"(\w)-\n\s*(?:>\s*)?(\w)")
ABBREVIATED_NUMBER = re.compile(r"\bN[oO]\.?\s*(?=\d)")
ORDINAL_WITH_LETTER = re.compile(r"(?<=\d)[oO]\b")
# Only before a number or a letter: a PDF sometimes splits «Art ículo» in two.
ABBREVIATED_ARTICLE = re.compile(r"\b(art)(s?)\b\.?(?=\s*\d)", re.IGNORECASE)
ABBREVIATED_ITEM = re.compile(r"\b(inc)(s?)\b\.?(?=\s*[\"“«]?\w{1,2}\b[\"”»]?\))", re.IGNORECASE)
# The text layer of many printings takes the capital I for an l. No Spanish word begins with «ln» or «lrr».
L_FOR_I = re.compile(r"\bl(?=n|rr)")


def words(text):
    """The words to compare, without accents or the way of printing numbers: «No. 5» is «Nº 5», and «28o.» is «28º».

    «Art. 5» also equals «Artículo 5», and «inc. b)» equals «inciso b)».
    """
    joined = LINE_BREAK.sub(r"\1\2", text.translate(LIGATURES))
    joined = ABBREVIATED_ITEM.sub(r"\1iso\2", ABBREVIATED_ARTICLE.sub(r"\1iculo\2", joined))
    joined = ORDINAL_WITH_LETTER.sub("", ABBREVIATED_NUMBER.sub("N ", L_FOR_I.sub("I", joined)))
    return WORD.findall(joined.replace("º", "").translate(grammar.WITHOUT_ACCENTS).lower())


def contains(source, paragraph):
    return f" {' '.join(words(paragraph))} " in f" {' '.join(words(source))} "
