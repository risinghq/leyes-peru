"""The titles that a capture closes with a full stop. The reader takes whatever ends in a full stop for text."""

from laws import grammar

# With this share of titled articles, a short line that closes with a full stop is one more title.
TITLED = 0.75
MAXIMUM_TITLE = 300
CUTS = (grammar.ARTICLE, grammar.DISPOSITION, grammar.DIVISION, grammar.ANNOTATION)


def remove_stops(lines, record):
    """The reader tells the title of an article from its text by the full stop, so the titles lose theirs."""
    if "titles_with_stop" in record:
        lines = list(remove_stop_above_article(lines, record["titles_with_stop"]["except"]))
    return list(remove_stop_in_line(lines, record.get("titles_on_their_line")))


def remove_stop_above_article(lines, exceptions):
    """With its full stop, a title printed above its article looks like the end of the previous article."""
    lines = [(number, text) for number, text in lines if grammar.compact(text)]
    check(exceptions, {number for number, _ in lines})

    for (number, text), (_, following) in zip(lines, [*lines[1:], ("", "")]):
        title = grammar.compact(text).removesuffix(".").rstrip()
        heads = grammar.ARTICLE.match(following) or grammar.DISPOSITION.match(following)
        is_title = heads and number not in exceptions and grammar.is_title(title)
        yield number, title if is_title else text


def remove_stop_in_line(lines, declared):
    """With its full stop, a title printed in the line of the article looks like its first paragraph."""
    titled, with_stop = read_headings(lines)
    titles = choose(declared, titled, with_stop)

    for number, text in lines:
        yield number, grammar.compact(text).removesuffix(".").rstrip() if number in titles else text


def read_headings(lines):
    """The share of articles that the reader already sees titled, and the lines that only their full stop keeps from being a title."""
    lines = [(number, compact) for number, text in lines if (compact := grammar.compact(text))]
    articles = titled = 0
    with_stop = set()

    for (number, text), (_, following) in zip(lines, [*lines[1:], ("", "")]):
        heading = grammar.ARTICLE.match(text)
        if not heading:
            continue
        articles += 1
        rest = text[heading.end():].strip()
        if not rest or not following or any(cut.match(following) for cut in CUTS):
            continue
        if grammar.is_title(rest, maximum=MAXIMUM_TITLE):
            titled += 1
        elif rest.endswith(".") and ".- " not in rest and grammar.is_title(rest[:-1].rstrip(), maximum=MAXIMUM_TITLE):
            with_stop.add(number)
    return titled / articles if articles else 0, with_stop


def choose(declared, titled, with_stop):
    if declared is None:
        return with_stop if titled >= TITLED else set()
    [(mode, lines)] = declared.items()
    check(lines, with_stop)
    return {"only": set(lines), "except": with_stop - set(lines)}[mode]


def check(declared, present):
    if unknown := set(declared) - present:
        raise ValueError(f"lines of titles that the capture does not have: {sorted(unknown)}")
