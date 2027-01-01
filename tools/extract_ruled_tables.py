#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["pdfplumber==0.11.11"]
# ///
"""Ruled tables of a PDF: each row in one line, with its cells separated by « | ».

An empty cell stays between two bars. A row that continues on another page comes out split in two lines.
"""

import argparse
import re
from pathlib import Path

import pdfplumber

# The font of the gazette separates the letters «fi» and «fl» from the rest of the word.
LIGATURE = re.compile(r"(?<=f[il]) (?=[a-záéíóúñ])")
LINE_BREAK_HYPHEN = re.compile(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])")


def clean(cell):
    text = " ".join((cell or "").split())
    return LINE_BREAK_HYPHEN.sub("", LIGATURE.sub("", text))


def rows(path, first, last):
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages[first - 1:last]:
            for table in page.extract_tables():
                for cells in table:
                    yield " | ".join(map(clean, cells)).strip()
            page.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--pages", type=int, nargs=2, required=True, metavar=("FIRST", "LAST"))
    args = parser.parse_args()
    print("\n".join(rows(args.pdf, *args.pages)))


if __name__ == "__main__":
    main()
