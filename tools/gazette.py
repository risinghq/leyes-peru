"""The Diario Oficial El Peruano: the editions of a day and the text of each act.

Its own search engine keeps the whole booklet of almost every day since May 1997, with a text layer.
Congress keeps the same booklet, which serves for the days that the search engine lacks.
"""

import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from http.client import HTTPException
from statistics import median
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SEARCH_ENGINE = "https://busquedas.elperuano.pe"
CONGRESS = "https://www.leyes.congreso.gob.pe/Documentos"
FOLDERS_OF_CONGRESS = ("2016_2021/Boletin_de_Normas_Legales", "2021_2026/Boletin_de_Normas_Legales")
# Legal acts, extraordinary edition and supplement. The search engine also keeps judicial notices and bulletins.
EDITIONS = ("NL", "EX", "SE")
ATTEMPTS = 5
# Seconds added to the wait before each new attempt.
PAUSE = 2
ONE_YEAR = timedelta(days=366)
DATA = re.compile(r'streamController\.enqueue\("((?:[^"\\]|\\.)*)"\)')

XHTML = "{http://www.w3.org/1999/xhtml}"
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
# Measures of the page, in points.
LOWEST_HEADER = 100
HEIGHT_OF_A_HEADER = 15
LOWEST_MASTHEAD = 300
BETWEEN_BLOCKS = 40
MARGIN_OF_A_BLOCK = 14

PRINTED_PAGE = re.compile(r"\b(\d{5,6})$")
REACH_OF_THE_CONTENTS = 500
MINIMUM_CONTENTS_ENTRIES = 3

KINDS = {
    "ley": "LEY",
    "decreto-ley": "DECRETO LEY",
    "decreto-legislativo": "DECRETO LEGISLATIVO",
    "decreto-de-urgencia": "DECRETO DE URGENCIA",
    "decreto-supremo": "DECRETO SUPREMO",
    "resolucion-sbs": r"RESOLUCI[ÓO]N S\.?\s?B\.?\s?S\.?",
}
# The forms that the "°" of "N°" takes. The editions of 1998 have an optical reading that confuses it with quotes.
DEGREE = "ºª°oÇ”’*"
CORRECTION = "fe-de-erratas-"
LINES_OF_A_TITLE = 12

# Every announcement ends with its number. Until 2006 it has no hyphen, and a page of the contents or a figure
# of a table looks the same. Each edition uses only one of the two forms: the one that appears most.
ANNOUNCEMENT = re.compile(r"(?:^|\s)(\d{4,7}\s?-\s?\d{1,3})\W{0,2}$")
OLD_ANNOUNCEMENT = re.compile(r"^\W{0,2}\d{4,6}\W{0,2}$")
# The year of a date that continues in the next line also has four digits.
ENDS_INSIDE_A_DATE = re.compile(r"\bde$")
# An advertisement across the page can split an act, and then its end is a later announcement.
ENDS_TO_TRY = 3

WEEKDAY = "(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo)"
HEADER_DATE = re.compile(rf"^Lima, {WEEKDAY} \d{{1,2}} de \w+ de \d{{4}}$", re.IGNORECASE)
DATE_WITHOUT_TITLE = re.compile(
    rf"^(?:\d{{5,6}} )?{WEEKDAY} \d{{1,2}} de \w+ de \d{{4}}(?: \d{{5,6}})?$", re.IGNORECASE
)
LIMA_AND_DAY = rf"Lima, ?{WEEKDAY} \d{{1,2}} de \w+\.? de \d{{4}}"
PAGE_LABEL = re.compile(rf"P[áa][gs]\. ?\d{{6}}|{LIMA_AND_DAY}", re.IGNORECASE)
MASTHEAD_DATE = re.compile(rf"^{LIMA_AND_DAY} AÑO [XVI]+", re.IGNORECASE)
SIGNATURE = re.compile(r"^[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ.\s-]{8,}$")
LINES_OF_SIGNATURES = 6


# The search engine


def download(address):
    """The search engine rejects bursts, cuts some responses in half and returns others empty."""
    for attempt in range(ATTEMPTS):
        time.sleep(attempt * PAUSE)
        try:
            with urlopen(address, timeout=120) as response:
                if content := response.read():
                    return content
        except (OSError, HTTPException):
            continue
    raise ValueError(f"could not download {address}")


def resolve(data, place, resolved):
    """The page carries its data in a single list, where each value points to others by their place.

    Many values are pointed to more than once. `resolved` keeps each one, since copying them exhausts the memory.
    """
    if place < 0:
        return None
    if place not in resolved:
        value = data[place]
        if isinstance(value, dict):
            value = {data[int(key[1:])]: resolve(data, other, resolved) for key, other in value.items()}
        elif isinstance(value, list):
            value = [resolve(data, other, resolved) for other in value]
        resolved[place] = value
    return resolved[place]


def read_results(page):
    data = json.loads(json.loads(f'"{DATA.search(page)[1]}"'))
    return resolve(data, 0, {})["loaderData"]["routes/_index"]["results"]["hits"]


def search(day, until=None, **filters):
    """What the search engine keeps of a day, or of all those from `day` to `until`."""
    query = urlencode({"start": 0, "fechaIni": day, "fechaFin": until or day} | filters)
    return read_results(download(f"{SEARCH_ENGINE}/?{query}").decode("utf-8"))


def number(act):
    """The number that finds an act: `035-2010` for `decreto-de-urgencia-035-2010`."""
    corrected = act.removeprefix(CORRECTION)
    kind = next(kind for kind in KINDS if corrected.startswith(f"{kind}-"))
    return corrected.removeprefix(f"{kind}-")


def announcements(act, day):
    """The address of the PDF of each announcement of the day that names the act, by its number: `2438846-1`.

    The booklet leaves out the special supplements. The announcement does have their pages.
    """
    found = search(day.replace("-", ""), query=number(act))
    return {hit["op"]: SEARCH_ENGINE + hit["urlPDF"] for hit in found if hit.get("op")}


def days_of_the_act(act, found):
    """The days of the announcements that are the act and do not just name it: `2020-06-18`."""
    kind = next(title for prefix, title in KINDS.items() if act.startswith(f"{prefix}-"))
    days = {
        hit["fechaPublicacion"]
        for hit in found
        if re.fullmatch(kind, hit.get("tipoDispositivo") or "")
        and (hit.get("numeroDispositivo") or "").upper().split()[-1:] == [number(act).upper()]
    }
    return sorted(f"{day[:4]}-{day[4:6]}-{day[6:]}" for day in days)


def other_days(act, day):
    """When an act came out that is not in the day its capture gives: SPIJ mistakes the month or year of some."""
    expected = date.fromisoformat(day)
    since, until = (f"{expected + margin:%Y%m%d}" for margin in (-ONE_YEAR, ONE_YEAR))
    return days_of_the_act(act, search(since, until, query=number(act)))


def editions(day):
    """The address of each booklet of legal acts of the day, by its code: `NL20121211`."""
    compact_day = day.replace("-", "")
    addresses = [SEARCH_ENGINE + hit["urlPDF"] for hit in search(compact_day, ci="full")]
    by_code = {address.rsplit("/", 1)[1].removesuffix(".pdf").upper(): address for address in addresses}

    found = {code: by_code[code] for code in sorted(by_code) if code.startswith(EDITIONS)}
    return found if any(code.startswith("NL") for code in found) else found | bulletin_of_congress(compact_day)


def bulletin_of_congress(day):
    """The ordinary booklet of the day in Congress, which keeps some years in a separate folder."""
    code = f"NL{day}"
    for folder in FOLDERS_OF_CONGRESS:
        for address in (f"{CONGRESS}/{folder}/{day[:4]}/{code}.pdf", f"{CONGRESS}/{folder}/{code}.pdf"):
            if exists(address):
                return {code: address}
    return {}


def exists(address):
    """The server of Congress answers 503 when it is busy. That does not say if the booklet is there."""
    for attempt in range(ATTEMPTS):
        time.sleep(attempt * PAUSE)
        try:
            with urlopen(Request(address, method="HEAD"), timeout=60) as response:
                return response.headers.get_content_type() == "application/pdf"
        except HTTPError as error:
            if error.code == 404:
                return False
        except (OSError, HTTPException):
            continue
    raise ValueError(f"could not ask for {address}")


# The page


def pages(pdf):
    """The width of each page and its words: left, top, right, bottom and text."""
    xml = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    for page in ET.fromstring(CONTROL.sub("", xml)).iter(f"{XHTML}page"):
        words = [
            (*(float(word.get(side)) for side in ("xMin", "yMin", "xMax", "yMax")), word.text or "")
            for word in page.iter(f"{XHTML}word")
        ]
        yield float(page.get("width")), words


def height(word):
    return (word[1] + word[3]) / 2


def lines_with_height(words):
    """The lines from top to bottom, with their height. Two words share a line if more than half of them overlaps."""
    rows = []
    for word in sorted(words, key=lambda word: (height(word), word[0])):
        if rows and height(word) - rows[-1][0] < (word[3] - word[1]) / 2:
            rows[-1][1].append(word)
        else:
            rows.append((height(word), [word]))
    return [(max(map(height, row)), " ".join(word[4] for word in sorted(row))) for _, row in rows]


def text_lines(words):
    return [line for _, line in lines_with_height(words)]


def end_of_header(words):
    """The height where the header ends.

    Around 2013 the title «NORMAS LEGALES» is a drawing and only the date remains. In 1998 and 1999 the sheets
    have several sizes: the header is the first line, at any height, and on the front page it ends at the date.
    """
    high = [word for word in words if word[1] < LOWEST_HEADER]
    titles = [height(word) for word in high if word[4] == "LEGALES"]
    dates = [top for top, line in lines_with_height(high) if DATE_WITHOUT_TITLE.match(line)]

    edge = min((word[1] for word in words), default=0) + HEIGHT_OF_A_HEADER
    first = lines_with_height([word for word in words if word[1] < edge])
    labels = [top for top, line in first if PAGE_LABEL.search(line)]

    emblem = lines_with_height([word for word in words if word[1] < LOWEST_MASTHEAD])
    mastheads = [top for top, line in emblem if MASTHEAD_DATE.match(line)]
    return max(titles + dates + labels + mastheads, default=0) + 2


def gutter(width, words):
    """The centre of the strip without text between both columns, which is not in the same place on every page."""
    centre = int(width / 2)
    crossings = {x: sum(word[0] < x < word[2] for word in words) for x in range(centre - 25, centre + 26)}
    clear = [x for x, crossing in crossings.items() if crossing == min(crossings.values())]
    return sum(clear) / len(clear)


def full_width_blocks(crossing):
    """The strips of the page taken by a title, a table or an advertisement that ignores the columns."""
    strips = []
    for word in sorted(crossing, key=lambda word: word[1]):
        if strips and word[1] - strips[-1][1] < BETWEEN_BLOCKS:
            strips[-1][1] = max(strips[-1][1], word[3])
        else:
            strips.append([word[1], word[3]])
    return [(top - MARGIN_OF_A_BLOCK, bottom + MARGIN_OF_A_BLOCK) for top, bottom in strips]


def contents_entries(column, page_numbers):
    """The lines that end in the number of another page of the day, like those of the table of contents."""
    return [
        place
        for place, line in enumerate(column)
        if page_numbers
        and (found := PRINTED_PAGE.search(line))
        and abs(int(found[1]) - median(page_numbers)) < REACH_OF_THE_CONTENTS
    ]


def without_contents(columns, page_numbers):
    """Remove the contents of the day from each column. A table can split them and leave one entry in a stretch."""
    entries = [contents_entries(column, page_numbers) for column in columns]
    if sum(map(len, entries)) < MINIMUM_CONTENTS_ENTRIES:
        return columns
    return [column[places[-1] + 1:] if places else column for column, places in zip(columns, entries)]


def read_page(width, words):
    """The lines of the page: the left column and then the right one, by stretches if something interrupts them."""
    middle = gutter(width, words)
    header = end_of_header(words)
    page_numbers = [int(w[4]) for w in words if height(w) <= header + 4 and re.fullmatch(r"\d{5,6}", w[4])]
    body = [word for word in words if height(word) > header]

    columns, since = [], 0
    strips = full_width_blocks([w for w in body if w[0] < middle - 2 and w[2] > middle + 2])
    for top, bottom in [*strips, (float("inf"), float("inf"))]:
        stretch = [word for word in body if since <= height(word) < top]
        columns.append(text_lines([word for word in stretch if word[0] < middle]))
        columns.append(text_lines([word for word in stretch if word[0] >= middle]))
        columns.append(text_lines([word for word in body if max(since, top) <= height(word) < bottom]))
        since = max(since, bottom)
    return [line for column in without_contents(columns, page_numbers) for line in column]


def read(pdf):
    """The text of the edition: one printed line per line and a form feed between pages."""
    return "\f".join("\n".join(read_page(width, words)) for width, words in pages(pdf) if words)


# The act


def heading(act):
    kind = next(kind for kind in sorted(KINDS, key=len, reverse=True) if act.startswith(f"{kind}-"))
    digits = act.removeprefix(f"{kind}-")
    if digits.isdigit() and len(digits) > 3:
        digits = rf"{digits[:-3]}\.?{digits[-3:]}"
    return re.compile(rf"^\W*{KINDS[kind]}\s*(?:N\s?[{DEGREE}.]{{0,3}})?\s*{digits}(?:/[A-Z]+)?\W*$", re.IGNORECASE)


def beginnings(act, lines):
    """The lines where the act begins. Its heading can be split in two: the kind and the number below it."""
    corrected = act.removeprefix(CORRECTION)
    pattern = heading(corrected)
    for place, line in enumerate(lines):
        if not pattern.match(line) and not pattern.match(" ".join(lines[place:place + 2])):
            continue
        if corrected == act:
            yield place
            continue
        near = range(max(0, place - 3), min(len(lines), place + LINES_OF_A_TITLE))
        if title := [other for other in near if re.search(r"fe de erratas", lines[other], re.IGNORECASE)]:
            yield min(place, title[0])


def endings(lines, start, signed=True):
    """The following lines with the number of an announcement, which closes what the gazette prints of each act.

    A correction has no signature, so the number of its old announcement is recognised without one.
    """
    with_hyphen = [place for place, line in enumerate(lines) if ANNOUNCEMENT.search(line)]
    numbers = [
        place
        for place, line in enumerate(lines)
        if OLD_ANNOUNCEMENT.match(line) and not ENDS_INSIDE_A_DATE.search(lines[place - 1])
    ]
    without_hyphen = [place for place in numbers if follows_a_signature(lines, place)]

    if len(without_hyphen) > len(with_hyphen):
        closings = without_hyphen if signed else numbers
    else:
        closings = with_hyphen
    return [place for place in closings if place > start]


def follows_a_signature(lines, place):
    return any(SIGNATURE.match(line) for line in lines[max(0, place - LINES_OF_SIGNATURES):place])


def cuttings(act, edition):
    """The stretches of the edition that can be the act: their lines and their pages."""
    numbered = [
        (page_number, line.strip())
        for page_number, page in enumerate(edition.split("\f"), 1)
        for line in page.split("\n")
        if line.strip() and not HEADER_DATE.match(line.strip())
    ]
    lines = [line for _, line in numbered]
    for start in beginnings(act, lines):
        for end in endings(lines, start, signed=not act.startswith(CORRECTION))[:ENDS_TO_TRY]:
            last = ANNOUNCEMENT.sub("", lines[end]).strip()
            own = [*lines[start:end], *([last] if last and not OLD_ANNOUNCEMENT.match(last) else [])]
            yield "\n".join(own) + "\n", (numbered[start][0], numbered[end][0])
