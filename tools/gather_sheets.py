"""Download the vote sheets that the dockets of Congress date on the day of each approval without a count.

The source of a step is often not its sheet: the follow-up page of a bill says that it was approved, not by how many
votes, and the portal lists letters before the sheet. The docket of the law holds the sheet, with its date. This tool
joins both by the date.

Usage: python -m tools.gather_sheets CAPTURES [--portal DOCKETS] [--year 2007]

The sheets stay in CAPTURES/sheets/DOCUMENT.pdf, where `tools.recognize_sheets` reads them. CAPTURES/candidates.json
says which sheets can be the vote of each approval, for `tools.read_tallies`. What is already there is not asked again,
so repeat the command when the server fails. DOCKETS is the folder where `tools.capture_dockets` saved the dockets of
2021 and later. The earlier ones are asked to the historical archive.
"""

import argparse
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path

from laws import bill_files, links, vote_sheets
from laws.corpus import to_json
from tools import digital_docket, import_dockets
from tools.capture_historical_docket import AT_ONCE, page, request

CANDIDATES = "candidates.json"
FAILURES = (OSError, ValueError, HTTPException)
# A docket also lists the sheets of attendance alone, which hold no vote.
ATTENDANCE = re.compile(r"asistencia(?!.*votaci)", re.IGNORECASE)


def waiting(year):
    """The days of each law with an approval that nobody has counted or explained."""
    found = {}
    for law, record in bill_files.catalog().items():
        for step in record.get("steps", ()):
            if bill_files.is_pending(step) and (year is None or step["date"].startswith(year)):
                found.setdefault(law, set()).add(step["date"])
    return found


def read_page(url, path):
    if not path.exists():
        path.write_text(page(url), encoding="utf-8")
    return path.read_text(encoding="utf-8")


def historical_sheets(law, folder):
    """The date and address of each vote sheet in the historical archive, in the order of the docket."""
    for position, url in enumerate(links.pages(law)):
        rows = digital_docket.lines(read_page(url, folder / f"{law}-{position}.html"), url)
        for document in digital_docket.read(rows)[1]:
            if digital_docket.is_vote(document) and not ATTENDANCE.match(document["title"]):
                yield document["date"], document["url"]


def portal_documents(law, folder):
    """The address of each public document of the portal, with the date of its step and its own.

    The portal does not say which one is the sheet.
    """
    for bill in sorted(bill_files.bills_of(bill_files.bill_file(law))):
        path = folder / f'{bill.replace("/", "-")}.json'
        if not path.exists():
            continue
        for tracked in json.loads(path.read_text(encoding="utf-8"))["seguimientos"]:
            for document in tracked["archivos"] or ():
                if document["publico"]:
                    yield import_dockets.day_of(tracked["fecha"]), import_dockets.link(document)
                    yield document["fecha"], import_dockets.link(document)


def sheets_of(law, days, dockets, portal):
    """The addresses that can hold the vote of each day."""
    found = {f"{law} {day}": [] for day in days}
    for date, url in (*historical_sheets(law, dockets), *(portal_documents(law, portal) if portal else ())):
        if date in days:
            found[f"{law} {date}"].append(url)
    return {key: list(dict.fromkeys(urls)) for key, urls in found.items()}


def download(url, folder):
    path = folder / f"{vote_sheets.document(url)}.pdf"
    if path.exists():
        return

    content = request(url)
    # A download cut short still starts like a PDF. Only a complete one has its end mark.
    if not content.startswith(b"%PDF") or b"%%EOF" not in content[-2048:]:
        raise ValueError("the response is not a complete PDF")
    path.write_bytes(content)


def run_all(action, items):
    """The result of each item, and a line on the error output for each one that failed."""
    done = {}
    with ThreadPoolExecutor(AT_ONCE) as group:
        tasks = {item: group.submit(action, item) for item in items}
        for item, task in tasks.items():
            try:
                done[item] = task.result()
            except FAILURES as error:
                print(f"{item}: {error}", file=sys.stderr)
    return done


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("captures", type=Path)
    parser.add_argument("--portal", type=Path, help="folder with the dockets of the portal")
    parser.add_argument("--year", help="only the approvals of this year")
    args = parser.parse_args()

    dockets, sheets = args.captures / "dockets", args.captures / "sheets"
    for folder in (dockets, sheets):
        folder.mkdir(parents=True, exist_ok=True)

    days = waiting(args.year)
    by_law = run_all(lambda law: sheets_of(law, days[law], dockets, args.portal), days)
    found = {key: urls for keys in by_law.values() for key, urls in keys.items()}

    index = args.captures / CANDIDATES
    earlier = json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
    index.write_text(to_json(dict(sorted((earlier | found).items()))), encoding="utf-8")

    urls = list(dict.fromkeys(url for candidates in found.values() for url in candidates))
    saved = run_all(lambda url: download(url, sheets), urls)

    by_size = Counter(min(len(candidates), 3) for candidates in found.values())
    print(f"Laws read: {len(by_law)} of {len(days)}. Sheets saved: {len(saved)} of {len(urls)}.")
    print(f"Days without a sheet: {by_size[0]}, with one: {by_size[1]}, with two: {by_size[2]}, with more: {by_size[3]}.")
    if len(by_law) < len(days) or len(saved) < len(urls):
        sys.exit("Error: some documents are missing. Repeat the command to request only those.")


if __name__ == "__main__":
    main()
