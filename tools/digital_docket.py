"""Reading of the digital dockets of the historical archive of Congress (www2)."""

import re
from html import unescape
from urllib.parse import urljoin

LINK = re.compile(r"\[(https?:\S+)\]\s*([^\[]*)")
DATE = re.compile(r"(\d\d)/(\d\d)/(\d\d)")
NUMBER = re.compile(r"\d{3,5}")
SERVER = re.compile(r"^http://(?:w2kleg01\.congreso\.net|www2\.congreso\.gob\.pe)/")
UNENCRYPTED = re.compile(r"^http://(?=www\.leyes\.congreso\.gob\.pe/)")

VOTE = re.compile(r"asistencia|votaci|reconsideraci|decreto de votaci|cuesti", re.IGNORECASE)
DEBATE = re.compile(r"(transcripci|diario de los debates).*(pleno|comisión permanente)", re.IGNORECASE)


def lines(page, url):
    """The text of the page, with each link in brackets before its title."""
    page = re.sub(r"(?is)<(script|style)\b.*?</\1\s*>?", " ", page)
    page = re.sub(r"(?i)<a\b[^>]*?href=[\"']?([^\"' >]+)[^>]*>", lambda m: f" [{urljoin(url, unescape(m[1]))}] ", page)
    page = re.sub(r"(?i)</?(tr|p|br|div|table)\b[^>]*>", "\n", page)
    text = unescape(re.sub(r"<[^>]*>", " ", page))
    return [clean for line in text.splitlines() if (clean := " ".join(line.split()))]


def iso(day, month, year):
    return f"{'19' if int(year) > 50 else '20'}{year}-{month}-{day}"


def links(line, previous):
    for url, title in LINK.findall(line):
        title = title.strip()
        # One layout puts the title in the line before its link "Ver Documento".
        if title in ("", "Ver Documento"):
            title = "" if previous.startswith("[") else previous
        if title:
            yield title, UNENCRYPTED.sub("https://", SERVER.sub("https://www2.congreso.gob.pe/", url))


def join_number(line):
    """Join the bill number that the page splits among several tags: `05 [link] 9 82` is 05982."""
    first = LINK.search(line)
    pieces = re.sub(r"\[\S+\]", " ", line).split()
    is_split = first and len(pieces) > 1 and NUMBER.fullmatch("".join(pieces))
    return f"[{first[1]}] {''.join(pieces)}" if is_split else line


def read(rows):
    """The bills, by number, and the other documents that the docket lists."""
    bills, documents = {}, []
    day, number, previous, in_bills = None, None, "", False

    for line in rows:
        if in_bills:
            line = join_number(line)

        # A list without the title "Proyectos de Ley" starts at its heading "Número de / Proyecto".
        if re.fullmatch(r"Proyectos? de [Ll]ey|Proyecto", line):
            in_bills = True
        elif re.match(r"Document(ación|os) Anex", line):
            in_bills = False
        elif found := DATE.fullmatch(line):
            day = iso(*found.groups())
        elif in_bills and NUMBER.fullmatch(line):
            number = int(line)
            bills.setdefault(number, None)
        else:
            for title, url in links(line, previous):
                # Another layout links the number of the bill itself.
                if in_bills and NUMBER.fullmatch(title):
                    bills[int(title)] = {"date": day, "url": url}
                elif in_bills and number and not bills[number]:
                    bills[number] = {"date": day, "url": url}
                else:
                    documents.append({"date": day, "title": title, "url": url})
        previous = line
    return bills, documents


def is_vote(document):
    return bool(VOTE.match(document["title"]))


def is_debate(document):
    return bool(DEBATE.search(document["title"]))
