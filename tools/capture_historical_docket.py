"""Capture a docket of the historical archive of Congress: its votes and the draft of its record."""

import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException, IncompleteRead
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import urlopen

from laws import bill_files, bills, links
from laws.corpus import to_json
from tools import bill_tracking, digital_docket

# The server stops answering with more requests at once.
AT_ONCE = 5
ATTEMPTS = 4
LAW = re.compile(r"\bLey\D{1,8}(\d{5})\b")
PROGRAMS = ("pdftoppm", "pdftotext")
PAGES_OF_A_VOTE = "8"


def request(url):
    """The content of a page. It repeats the request when the server, which fails at times, cuts it."""
    for remaining in reversed(range(ATTEMPTS)):
        try:
            with urlopen(quote(url, safe="/:?&=$%"), timeout=120) as response:
                return response.read()
        except (HTTPError, IncompleteRead) as error:
            is_passing = isinstance(error, IncompleteRead) or error.code >= 500
            if not is_passing or not remaining:
                raise


def page(url):
    raw = request(url)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def period_of(url):
    for key, data in bills.periods().items():
        if url.lower().startswith(data.get("dockets", "-").lower() + "/"):
            return key
    raise ValueError(f"docket outside the historical archive of Congress: {url}")


def locate(law):
    pages = links.pages(law)
    if not pages:
        raise ValueError(f"the historical archive does not give the docket of {law}. Give its page with --docket")
    if len(pages) > 1:
        raise ValueError(f"{law} has several dockets. Choose one with --docket: {' '.join(pages)}")
    return pages[0]


def follow(number, key):
    """The follow-up sheet of a bill, with its address, or None if the register does not have it."""
    url = bill_tracking.locate(bills.period(key)["historical_view"], number, request)
    if url is None:
        return None
    sheet = bill_tracking.read(digital_docket.lines(page(url), url))
    # Some sheets of 2006 are of a bill of 2011 with the same number.
    if sheet["year"] and bills.period_of_year(sheet["year"]) != key:
        return None
    return {"url": url, **sheet}


def period_that_filed(number, key, filed):
    """The period of a bill of the docket: a law can join bills of an earlier Congress, which keep their number."""

    def files_it(period):
        row = bills.by_number(period).get(number)
        return row is not None and row["filed"] == filed

    # Many dockets give another date for their own bills, so only an exact match moves a bill to another period.
    return next(filter(files_it, [key, *bills.periods_with_register()]), key)


def identifier(number, key, filed):
    """The official number, or one with "??" that `tools.add_bill_files` rejects until someone reads it."""
    key = period_that_filed(number, key, filed)
    as_read = {bills.number(bill): bill for bill in bills.period(key).get("read_bills", {})}
    row = bills.by_number(key).get(number)
    if number in as_read:
        return as_read[number]
    if row and bills.IDENTIFIER.fullmatch(row["bill"]):
        return row["bill"]

    sheet = follow(number, key) or {}
    filing = row["filed"] if row else filed
    years = bills.possible_years(filing) if filing else set()
    year = sheet.get("year") or (years.pop() if len(years) == 1 else "????")
    return f"{number:05d}/{year}-{sheet.get('suffix') or '??'}"


def with_grouped(numbers, documents, url):
    """The bills of the docket and those that its sheet groups.

    A docket sometimes leaves out bills of the law, even the one that names it.
    """
    key = period_of(url)
    sheet = follow(main_bill(numbers, documents, url), key) or {"grouped": ()}
    return numbers | {number: identifier(number, key, None) for number in sheet["grouped"] if number not in numbers}


def approvals(bill, number, key):
    sheet = follow(number, key) or {"approvals": ()}
    # Some sheets repeat a line.
    printed = dict.fromkeys((step["date"], step["state"], step["printed"]) for step in sheet["approvals"])
    return [
        {
            "date": date,
            "state": state,
            "detail": f"La ficha de seguimiento del Proyecto {bill} imprime «{words}».",
            "source": sheet["url"],
        }
        for date, state, words in printed
    ]


def is_of_another_period(bill, key):
    return bool(bills.IDENTIFIER.fullmatch(bill)) and bills.period_of(bill) != key


def main_bill(numbers, documents, url):
    """The bill that names the vote sheets or, if none does, the one that names the docket or the first of it."""
    own = [number for number, bill in numbers.items() if not is_of_another_period(bill, period_of(url))]
    files = " ".join(document["url"].rsplit("/", 1)[-1] for document in documents if digital_docket.is_vote(document))
    in_sheets = [number for number in own if re.search(rf"(?<!\d){number:05d}[-_]?\d{{6}}", files)]
    in_address = [number for number in own if url.endswith(f"/{number:05d}")]
    return next(iter([*in_sheets, *in_address, *own, *numbers]))


def check_law(law, publications):
    """Require that the docket publish this law and no other."""
    number = law.removeprefix("ley-")
    printed = {found[1] for document in publications if (found := LAW.search(document["title"]))}
    # Some title cites wrongly the law that its own link names.
    is_linked = any(number in document["url"].rsplit("/", 1)[-1] for document in publications)
    if printed and number not in printed and not is_linked:
        raise ValueError(f"the docket publishes another law: {', '.join(sorted(printed))}")


def draft(law, url, found, documents):
    key = period_of(url)
    if not found:
        raise ValueError(f"docket without bills: {url}")
    publications = [document for document in documents if document["title"].startswith("Publicación")]
    check_law(law, publications)

    numbers = {number: identifier(number, key, data and data["date"]) for number, data in found.items()}
    numbers = with_grouped(numbers, documents, url)
    head = main_bill(numbers, documents, url)
    publication = {
        "date": bill_files.amending_laws()[law],
        "state": bill_files.PUBLISHED,
        "detail": f"Ley {law.removeprefix('ley-')}",
    }
    if publications:
        publication["source"] = publications[0]["url"]
    return {
        "bill": numbers[head],
        "joined_bills": sorted(bill for number, bill in numbers.items() if number != head),
        "source": url,
        "steps": [*approvals(numbers[head], head, key), publication],
    }


def save(document, folder):
    """Download a document and leave it readable: images for a vote sheet, text for a debate."""
    url = document["url"]
    # Two documents of a law can share their name. The code before $FILE tells them apart.
    code = url.split("/$FILE")[0].rsplit("/", 1)[-1][:8]
    pdf = folder / f"{code}-{re.sub(r'[^\w.-]', '_', url.rsplit('/', 1)[-1])}"
    if not pdf.exists():
        content = request(url)
        if not content.startswith(b"%PDF"):
            raise ValueError("the response is not a PDF")
        pdf.write_bytes(content)

    if digital_docket.is_vote(document):
        order = ["pdftoppm", "-r", "100", "-gray", "-l", PAGES_OF_A_VOTE, "-png", pdf, pdf.with_suffix("")]
    else:
        order = ["pdftotext", "-layout", pdf, pdf.with_suffix(".txt")]
    subprocess.run(order, check=True)
    return pdf


def save_all(documents, folder):
    failed = 0
    with ThreadPoolExecutor(AT_ONCE) as group:
        pending = [(document, group.submit(save, document, folder)) for document in documents]
        for document, task in pending:
            try:
                result = task.result().name
            except (OSError, ValueError, HTTPException, subprocess.CalledProcessError) as error:
                result = f"FAILED: {error}"
                failed += 1
            print(document["date"], document["title"], document["url"], result, sep="\t")
    return failed


def read_options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="folder that `tools.add_bill_files` reads afterwards")
    parser.add_argument("laws", nargs="+", metavar="law", help="such as ley-26832")
    parser.add_argument("--docket", metavar="URL", help="page of the digital docket, if the archive does not give it")
    parser.add_argument("--draft-only", action="store_true", help="leave the votes and the debates for later")
    args = parser.parse_args()

    if unknown := [law for law in args.laws if law not in bill_files.amending_laws()]:
        sys.exit(f"Error: laws that change no archived text: {' '.join(unknown)}")
    if args.docket and len(args.laws) > 1:
        sys.exit("Error: --docket takes a single law")
    if not args.draft_only and (missing := [program for program in PROGRAMS if not shutil.which(program)]):
        sys.exit(f"Error: install poppler-utils, which has {' and '.join(missing)}")
    return args


def save_draft(law, directory, docket):
    """Save the draft of a law, unless it exists, and give the documents of its docket."""
    url = docket or locate(law)
    found, documents = digital_docket.read(digital_docket.lines(page(url), url))
    path = directory / f"{law}.json"
    if path.exists():
        print(f"{path} already exists and does not change.", file=sys.stderr)
        return documents

    # A docket already linked keeps what was read: it only lacks steps or votes.
    linked = bill_files.catalog().get(law, {})
    record = linked if "bill" in linked else draft(law, url, found, documents)
    path.write_text(to_json(record), encoding="utf-8")
    return documents


def capture(law, args):
    """Capture a docket, and give the problem found or None."""
    try:
        documents = save_draft(law, args.directory, args.docket)
    except (OSError, ValueError, HTTPException) as error:
        return f"{law}: {error}"
    if args.draft_only:
        return None

    folder = args.directory / law
    folder.mkdir(exist_ok=True)
    useful = {d["url"]: d for d in documents if digital_docket.is_vote(d) or digital_docket.is_debate(d)}
    if failed := save_all(useful.values(), folder):
        return f"{law}: {failed} documents are missing. Repeat the command to request only those."
    return None


def main():
    args = read_options()
    args.directory.mkdir(parents=True, exist_ok=True)

    problems = [problem for law in args.laws if (problem := capture(law, args))]
    if problems:
        sys.exit("\n".join(["Error:", *problems]))


if __name__ == "__main__":
    main()
