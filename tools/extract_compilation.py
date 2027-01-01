"""Transcribe an edition of a code published by El Peruano, whose pages have two columns."""

import argparse
import re
import subprocess
from pathlib import Path

WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="[\d.]+">(.*?)</word>')
# Measures of the page, in points.
HEADER = 70
HIGHEST_FOOTER = 700
# Some editions print the title 12 points above the link «Inicio», and it crosses both columns with it.
TITLE_LINE = 13
END_OF_PAGE = 779
WIDTH = 489
CENTRE = range(225, 266)
# The first three words of each advertisement of the publisher.
ADVERTISEMENTS = (
    "USO DEL SISTEMA", "¿DESEAS MANTENER A", "Publicidad web para", "Normas Legales NLA",
    "• Información noticiosa", "Portal de Gestión",
)


def read_column(pdf, page, start, width, height):
    text = subprocess.run(
        [
            "pdftotext", "-f", str(page), "-l", str(page),
            "-x", str(start), "-W", str(width), "-y", str(HEADER), "-H", str(height),
            "-layout", "-nopgbrk", str(pdf), "-",
        ],
        check=True, capture_output=True, text=True,
    ).stdout
    return "\n".join(line.strip() for line in text.splitlines()).strip()


def read_words(pdf, page):
    xml = subprocess.run(
        ["pdftotext", "-bbox", "-f", str(page), "-l", str(page), str(pdf), "-"],
        check=True, capture_output=True, text=True,
    ).stdout
    return [(*map(float, measures), word) for *measures, word in WORD.findall(xml)]


def top_of_footer(words):
    """The height where the footer starts: the title of the code and the link «Inicio»."""
    links = [top for _, top, _, word in words if word == "Inicio" and top > HIGHEST_FOOTER]
    if not links:
        raise ValueError("the page does not have the link «Inicio» in its footer")
    return int(min(links)) - 1


def top_of_advertisement(words):
    """The height of the publisher's advertisement, which crosses both columns at the end of some laws."""
    heights = [
        top for place, (_, top, _, _) in enumerate(words)
        if " ".join(word for *_, word in words[place:place + 3]) in ADVERTISEMENTS
    ]
    return int(min(heights)) - 1 if heights else END_OF_PAGE


def gutter(words, footer):
    """The centre of the strip without words between both columns, or None if the page has a single one."""
    body = [(left, right) for left, top, right, _ in words if HEADER < top < footer]
    clear = [x for x in CENTRE if not any(left < x < right for left, right in body)]
    return clear[len(clear) // 2] if clear else None


def is_contents(words):
    """The contents of each law take a page of their own, at times between two pages of another law."""
    return "Tabla de Contenido" in " ".join(word for *_, word in words)


def read_page(pdf, page, words, has_footer):
    footer = min(top_of_advertisement(words), top_of_footer(words) if has_footer else END_OF_PAGE)
    middle = gutter(words, footer)
    if middle is None and (middle := gutter(words, footer - TITLE_LINE)):
        footer -= TITLE_LINE

    cuts = [(0, middle), (middle, WIDTH - middle)] if middle else [(0, WIDTH)]
    return [read_column(pdf, page, start, width, height=footer - HEADER) for start, width in cuts]


def transcribe(pdf, first, last, has_footer=True):
    columns = []
    for page in range(first, last + 1):
        words = read_words(pdf, page)
        if not is_contents(words):
            columns += read_page(pdf, page, words, has_footer)
    return "\n".join(columns) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--pages", type=int, nargs=2, required=True, metavar=("FIRST", "LAST"))
    parser.add_argument("--no-footer", action="store_true", help="the edition prints no footer on its pages")
    args = parser.parse_args()
    args.target.write_text(transcribe(args.pdf, *args.pages, has_footer=not args.no_footer), encoding="utf-8")


if __name__ == "__main__":
    main()
