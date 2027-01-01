"""Read with tesseract the vote sheets in PDF and leave the words that it finds for `tools.read_sheets`.

Usage: python -m tools.recognize_sheets --pending
       python -m tools.recognize_sheets PDFS READINGS [--dpi 400]

--pending prints "DOCUMENT URL" for each sheet that is not read yet. Download each URL as PDFS/DOCUMENT.pdf from a
network that Congress answers. The reading of each page stays in READINGS/DOCUMENT-PAGE.tsv. Pages already read are
not repeated: use another READINGS folder to read with another --dpi.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from laws import vote_sheets


def pending():
    sources = (step["fuente"].partition("#")[0] for _, step in vote_sheets.steps_without_list())
    return {vote_sheets.document(source): source for source in sources if source.lower().endswith((".pdf", "/pdf"))}


def pages(pdf):
    description = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout
    return range(1, int(re.search(r"^Pages:\s+(\d+)", description, re.MULTILINE)[1]) + 1)


def recognize(pdf, page, readings, dpi):
    reading = readings / f"{pdf.stem}-{page}.tsv"
    if reading.exists():
        return

    with tempfile.TemporaryDirectory() as temporary:
        sheet = Path(temporary) / "sheet"
        one_page = ["-f", str(page), "-l", str(page), "-singlefile"]
        subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", *one_page, pdf, sheet], check=True)
        # Each tesseract uses a single thread, because the pages are already read in parallel.
        subprocess.run(
            ["tesseract", sheet.with_suffix(".png"), sheet, "-l", "spa", "--psm", "6", "tsv"],
            env=os.environ | {"OMP_THREAD_LIMIT": "1"},
            stderr=subprocess.DEVNULL,
            check=True,
        )

        # The reading gets its name only when it is complete, so an interruption does not leave half of one.
        partial = reading.with_suffix(".partial")
        shutil.copyfile(sheet.with_suffix(".tsv"), partial)
        partial.replace(reading)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pdfs", type=Path, nargs="?")
    parser.add_argument("readings", type=Path, nargs="?")
    parser.add_argument("--pending", action="store_true")
    parser.add_argument("--dpi", type=int, default=300, help="points per inch of the image of each page")
    args = parser.parse_args()

    if args.pending:
        for document, source in pending().items():
            print(document, source)
        return
    if args.readings is None:
        parser.error("give PDFS and READINGS, or --pending")

    args.readings.mkdir(parents=True, exist_ok=True)
    sheets = [(pdf, page) for pdf in sorted(args.pdfs.glob("*.pdf")) for page in pages(pdf)]
    with ThreadPoolExecutor(os.cpu_count()) as readers:
        list(readers.map(lambda sheet: recognize(*sheet, args.readings, args.dpi), sheets))
    print(f"{len(sheets)} pages read", file=sys.stderr)


if __name__ == "__main__":
    main()
