"""Text of a law in the HTML of El Peruano, with one paragraph per line."""

import re
from html.parser import HTMLParser

SEPARATORS = {"p", "div", "br", "tr", "li", "table", "h1", "h2", "h3"}
WITHOUT_TEXT = {"style", "script"}
INVISIBLE = re.compile(r"[\u200b\ufeff]")


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pieces = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        self.hidden += tag in WITHOUT_TEXT
        self.separate(tag)

    def handle_endtag(self, tag):
        self.hidden -= tag in WITHOUT_TEXT
        self.separate(tag)

    def handle_data(self, data):
        if not self.hidden:
            self.pieces.append(re.sub(r"\s+", " ", INVISIBLE.sub("", data)))

    def separate(self, tag):
        if tag in SEPARATORS:
            self.pieces.append("\n")


def extract(html):
    reader = Text()
    reader.feed(html)
    reader.close()

    lines = (line.strip() for line in "".join(reader.pieces).split("\n"))
    return "\n".join(filter(None, lines)) + "\n"
