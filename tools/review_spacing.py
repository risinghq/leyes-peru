"""Find the words joined or split and the final marks that the capture lost.

The comparison looks at letters and does not see these errors. Here each suspicious place is compared with the
printing. The proposed corrections go to the file of `--save`, and someone has to read them before adding them.
"""

import argparse
import re
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import chain, pairwise
from operator import itemgetter
from pathlib import Path

from laws import comparison, compilation, grammar, law_folder, sources, units
from laws.corpus import to_json

WORD = re.compile(r"[^\W_]+")
LINE_BREAK_HYPHEN = re.compile(r"(?<=\w)-[ \t]*\n\s*(?=[a-záéíóúñ])")
ROMAN = re.compile(r"[ivxlc]+")
PRINTED_MARK = re.compile(r"[)\"”%]*\s?([.;:,])")
WITHOUT_MARK = re.compile(r"[\w)%]$")
# The quotes of a text that another law cites and the calls of SPIJ, which follow the final mark.
CLOSING = re.compile(r"[\s\"”»]*(?:\(\*+\)[\s\"”»]*)*$")
SEPARATORS = frozenset((" ", "-"))
ONE_LETTER = frozenset("aeouyivx")

MINIMUM_OF_A_COMMON_WORD = 20
MAXIMUM_OF_A_RARE_WORD = 20
LETTERS_OF_CONTEXT = 14
# Enough for the end of a paragraph to appear only once in the printing.
LETTERS_OF_THE_ENDING = 28


class Printing:
    """An official text without spaces, with the place where each word begins."""

    def __init__(self, text):
        self.text = LINE_BREAK_HYPHEN.sub("", text)
        words = list(WORD.finditer(self.text))
        self.letters = "".join(word[0].lower() for word in words)
        self.places = [place for word in words for place in range(*word.span())]
        self.beginnings = set()
        letter_count = 0
        for word in words:
            self.beginnings.add(letter_count)
            letter_count += len(word[0])

    def occurrences(self, wanted):
        place = self.letters.find(wanted)
        while place >= 0:
            yield place
            place = self.letters.find(wanted, place + 1)

    def cuts(self, before, word, after):
        """Where the printing separates that word and with what, in each place where it appears with its context."""
        for place in self.occurrences(before + word + after):
            start = place + len(before)
            yield {cut: self.separator(start + cut) for cut in range(1, len(word)) if start + cut in self.beginnings}

    def separator(self, start):
        return " ".join(self.text[self.places[start - 1] + 1:self.places[start]].split()) or " "

    def final_mark(self, ending):
        """The mark that follows those letters, if they appear only once."""
        found = list(self.occurrences(ending))
        if len(found) != 1:
            return None
        last = self.places[found[0] + len(ending) - 1]
        mark = PRINTED_MARK.match(self.text, last + 1)
        return mark and mark[1]


def lines_of(key):
    """The lines that the archive reads, with the corrections already registered."""
    read = compilation.lines_of(key, compilation.instrument(key))
    return [(number, grammar.compact(line)) for number, line in read]


def count(key):
    words = [WORD.findall(line.lower()) for _, line in lines_of(key)]
    return Counter(chain.from_iterable(words)), Counter(chain.from_iterable(map(pairwise, words)))


def printings(key):
    """Each printing of the law with the address that proves it."""
    reference = compilation.instrument(key)["comparison"]
    if "compilation" in reference:
        addresses = [comparison.compiled_law(reference["compilation"])["source"]["url"]]
    else:
        addresses = [sources.source(source)["url"] for source in reference.get("publications") or [reference["source"]]]
    return [(Printing(text), address) for text, address in zip(comparison.printings(key), addresses, strict=True)]


def is_common(part, tally):
    if len(part) == 1 and part.isalpha():
        return part in ONE_LETTER
    return part.isdigit() or bool(ROMAN.fullmatch(part)) or tally[part] >= MINIMUM_OF_A_COMMON_WORD


def split(word, cuts):
    return [word[start:end] for start, end in pairwise([0, *cuts, len(word)])]


def unique_fragment(line, start, end):
    """Widen the fragment, word by word, until the line has it only once."""
    while line.count(line[start:end]) > 1 and start > 0:
        start = line.rfind(" ", 0, start - 1) + 1
    return start


def are_usually_apart(parts, tally, pairs):
    """The extraction of the printing also splits words: a cut is valid if the parts are words written apart."""
    joined = tally["".join(parts)]
    if joined > MAXIMUM_OF_A_RARE_WORD and pairs[tuple(parts)] < MINIMUM_OF_A_COMMON_WORD * joined:
        return False
    return all(is_common(part, tally) for part in parts)


def suspicious(own, tally, pairs):
    """The words of the law that are rare, or that join two that are almost always apart."""
    def joins_two(word):
        return any(are_usually_apart([word[:cut], word[cut:]], tally, pairs) for cut in range(1, len(word)))

    return {
        word for word in own
        if len(word) > 1 and not word.isdigit() and (tally[word] <= MAXIMUM_OF_A_RARE_WORD or joins_two(word))
    }


def joined_words(line, texts, tally, pairs, doubtful):
    words = list(WORD.finditer(line))
    running = "".join(word[0].lower() for word in words)
    place = 0

    for word in words:
        wanted, start = word[0].lower(), place
        place += len(wanted)
        if wanted not in doubtful:
            continue

        before = running[max(0, start - LETTERS_OF_CONTEXT):start]
        after = running[place:place + LETTERS_OF_CONTEXT]

        for text, address in texts:
            cuts = next((cuts for cuts in text.cuts(before, wanted, after) if cuts), None)
            if cuts and SEPARATORS.issuperset(cuts.values()) and are_usually_apart(split(wanted, cuts), tally, pairs):
                separated = zip(split(word[0], cuts), [*cuts.values(), ""])
                yield word.start(), word.end(), "".join(chain.from_iterable(separated)), address
                break


def split_words(line, texts, tally, pairs):
    words = list(WORD.finditer(line))
    running = "".join(word[0].lower() for word in words)
    place = 0

    for one, other in pairwise(words):
        start = place
        place += len(one[0])

        pair = (one[0].lower(), other[0].lower())
        joined = "".join(pair)
        if line[one.end():other.start()] != " " or tally[joined] < MINIMUM_OF_A_COMMON_WORD:
            continue
        if pairs[pair] * MINIMUM_OF_A_COMMON_WORD > tally[joined] and pairs[pair] > 2:
            continue

        end = start + len(joined)
        before = running[max(0, start - LETTERS_OF_CONTEXT):start]
        after = running[end:end + LETTERS_OF_CONTEXT]

        for text, address in texts:
            if any(not cuts for cuts in text.cuts(before, joined, after)):
                yield one.start(), other.end(), one[0] + other[0], address
                break


def lost_ending(line, texts, endings):
    """The mark that the printing puts at the end of the line and the capture does not."""
    body = CLOSING.sub("", line)
    running = letters(body)
    ending = running[-LETTERS_OF_THE_ENDING:]
    if not WITHOUT_MARK.search(body) or not any(map(running.endswith, endings.get(ending, ()))):
        return
    for text, address in texts:
        if mark := text.final_mark(ending):
            start = body.rfind(" ", 0, len(body) - 1) + 1
            yield start, len(body), body[start:] + mark, address
            return


def letters(text):
    return "".join(WORD.findall(text.lower()))


def text_of_the_law(key):
    """The words of every version and the paragraphs without a final mark, by their last letters.

    They rule out the notes of SPIJ and the titles, which are also lines of the capture.
    """
    texts = [
        (unit.kind, version["text"] or "")
        for unit in compilation.reading(key).units
        for version in units.versions(unit)
    ]
    paragraphs = {paragraph.strip() for kind, text in texts if kind != "division" for paragraph in text.split("\n")}
    endings = defaultdict(set)
    for paragraph in paragraphs:
        running = letters(paragraph)
        if WITHOUT_MARK.search(paragraph) and "|" not in paragraph and len(running) >= LETTERS_OF_THE_ENDING:
            endings[running[-LETTERS_OF_THE_ENDING:]].add(running)
    return set(WORD.findall(" ".join(text for _, text in texts).lower())), endings


def locator(key, read):
    """Tell in which unit of the law each line is."""
    order = {number: place for place, (number, _) in reversed(list(enumerate(read)))}
    starts = sorted(
        (order[unit.line], compilation.title(unit)) for unit in compilation.reading(key).units if unit.line in order
    )
    return lambda number: starts[max(0, bisect_right(starts, order[number], key=itemgetter(0)) - 1)][1]


def propose(tally, pairs, key):
    if not comparison.has_reference(key):
        return key, []
    texts = printings(key)
    own, endings = text_of_the_law(key)
    doubtful = suspicious(own, tally, pairs)
    read = lines_of(key)
    locate = locator(key, read)

    proposals = []
    for number, line in read:
        found = chain(
            joined_words(line, texts, tally, pairs, doubtful),
            split_words(line, texts, tally, pairs),
            lost_ending(line, texts, endings),
        )
        # From right to left, so that no correction changes the fragment that the next one looks for.
        for start, end, reading, address in sorted(found, reverse=True):
            since = unique_fragment(line, start, end)
            proposals.append({
                "line": number,
                "says": line[since:end],
                "read_as": line[since:start] + reading,
                "source": address,
                "location": f"{locate(number)}. Errata de la captura.",
            })
    return key, proposals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="*", metavar="KEY", help="laws to review; all of them if it is left out")
    parser.add_argument("--save", type=Path, metavar="FILE", help="file for the proposed corrections")
    args = parser.parse_args()

    tally, pairs = Counter(), Counter()
    with ProcessPoolExecutor() as group:
        for words, neighbours in group.map(count, law_folder.records(), chunksize=8):
            tally.update(words)
            pairs.update(neighbours)

    joinable = Counter({pair: times for pair, times in pairs.items() if tally["".join(pair)] >= MINIMUM_OF_A_COMMON_WORD})
    with ProcessPoolExecutor() as group:
        found = dict(group.map(partial(propose, tally, joinable), args.keys or law_folder.records(), chunksize=4))

    for key, proposals in found.items():
        for proposal in proposals:
            print(key, proposal["line"], proposal["says"], proposal["read_as"], sep="\t")
    if args.save:
        args.save.write_text(to_json({key: own for key, own in found.items() if own}), encoding="utf-8")


if __name__ == "__main__":
    main()
