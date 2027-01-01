"""Archive the publication of each act that gave text to a law, cut from the edition of El Peruano of its day.

It only looks for what is missing. A cutting is archived if it has the words that the act gave to the law.
Otherwise the command reports it. A correction, or an act of which the law keeps very little, is requested with
the day it came out: `--act fe-de-erratas-decreto-legislativo-1132 2012-12-11`. That cutting is archived without
measuring it, so someone has to read it.
"""

import argparse
import hashlib
import tempfile
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

from laws import publications, sources, wording
from laws.corpus import ROOT
from tools import gazette

# A reading is valid only for the code that made it: if the reader changes, the edition is read again.
READER = hashlib.sha256(Path(gazette.__file__).read_bytes()).hexdigest()[:12]
READINGS = ROOT / "captures/diario" / READER
DOWNLOADS_AT_ONCE = 3
# The rest can be errors of the capture: three are already a tenth of a short article. The comparison decides them.
REQUIRED_SHARE = 0.8
# A longer stretch always brings some stray coincidence.
TOLERANCE = 0.02
NAMES = {
    "ley": "Ley",
    "decreto-ley": "Decreto Ley",
    "decreto-legislativo": "Decreto Legislativo",
    "decreto-de-urgencia": "Decreto de Urgencia",
    "decreto-supremo": "Decreto Supremo",
    "resolucion-sbs": "Resolución SBS",
}


def title(act):
    if act.startswith(gazette.CORRECTION):
        corrected = title(act.removeprefix(gazette.CORRECTION))
        return f"Fe de erratas {'de la' if corrected.startswith(('Ley', 'Resolución')) else 'del'} {corrected}"
    kind = next(kind for kind in sorted(NAMES, key=len, reverse=True) if act.startswith(f"{kind}-"))
    return f"{NAMES[kind]} {act.removeprefix(f'{kind}-').upper()}"


def read_edition(code, address):
    """Download and read an edition only once. It keeps the text and not the PDF, hundreds of times larger."""
    reading = READINGS / f"{code}.txt"
    if not reading.exists():
        with tempfile.NamedTemporaryFile(suffix=".pdf") as pdf:
            pdf.write(gazette.download(address))
            pdf.flush()
            text = gazette.read(pdf.name)
        reading.write_text(text, encoding="utf-8")
    return reading.read_text(encoding="utf-8")


def editions(day):
    """The text of each edition of the day, by its address, and the reason when a server does not give them."""
    try:
        return {address: read_edition(code, address) for code, address in gazette.editions(day).items()}, None
    except ValueError as failure:
        return {}, str(failure)


def announcements(act, day):
    """The text of each announcement of the day that names the act, by its address."""
    return {address: read_edition(code, address) for code, address in gazette.announcements(act, day).items()}


def triples(text):
    words = wording.words(text)
    return set(zip(words, words[1:], words[2:]))


def share_found(cutting, paragraphs):
    """The share of the words of the paragraphs, three by three, that is in the cutting."""
    wanted = set().union(*map(triples, paragraphs))
    return len(wanted & triples(cutting)) / len(wanted) if wanted else 1.0


def best_cutting(act, paragraphs, of_the_day):
    """The shortest cutting among those that have almost as much as the one that has most."""
    found = [
        (share_found(cutting, paragraphs), cutting, sheets, address)
        for address, edition in of_the_day.items()
        for cutting, sheets in gazette.cuttings(act, edition)
    ]
    highest = max((share for share, *_ in found), default=0)
    return min((option for option in found if option[0] >= highest - TOLERANCE), key=lambda option: len(option[1]), default=None)


def archive(act, day, cutting, sheets, address):
    first, last = sheets
    place = f"página {first}" if first == last else f"páginas {first} a {last}"
    sources.save(f"sources/elperuano/{act}.txt", cutting.encode(), {
        "title": title(act),
        "publisher": "Diario Oficial El Peruano",
        "url": address,
        "official": True,
        "publication": day,
        "capture": date.today().isoformat(),
        "method": f"Capa de texto del PDF de El Peruano, {place}, leída por columnas y recortada a la norma.",
    })


def gather(act, day, paragraphs, of_the_day, failure):
    """Archive the act and return what happened, in one line. Without the editions, the announcements can have it."""
    found = best_cutting(act, paragraphs, of_the_day)
    if not found or found[0] < REQUIRED_SHARE:
        found = best_cutting(act, paragraphs, of_the_day | announcements(act, day))
    if not found:
        days = [] if act.startswith(gazette.CORRECTION) else gazette.other_days(act, day)
        hint = f". It came out on {', '.join(days)}" if days else ""
        reason = failure or "no edition or announcement of the day prints it"
        return f"{act} {day}: {reason}{hint}"

    share, cutting, sheets, address = found
    if share < REQUIRED_SHARE:
        return f"{act} {day}: the cutting only has {share:.0%} of its text, in {address}"
    archive(act, day, cutting, sheets, address)
    return f"{act} {day}: archived, it has {share:.0%}"


def missing(key):
    """The acts without an archived publication, with their day and the paragraphs that they gave."""
    days = publications.dates(key)
    prefixes = tuple(f"{kind}-" for kind in gazette.KINDS)
    return [
        (act, days.get(act), paragraphs)
        for act, paragraphs in publications.paragraphs_by_act(key).items()
        if not publications.archived(act) and act.startswith(prefixes)
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="*", metavar="KEY")
    parser.add_argument("--act", nargs=2, action="append", default=[], metavar=("ACT", "DATE"))
    args = parser.parse_args()

    wanted = {(act, day): [] for act, day in args.act}
    with ProcessPoolExecutor() as processes:
        for of_the_law in processes.map(missing, args.keys):
            for act, day, paragraphs in of_the_law:
                wanted.setdefault((act, day), []).extend(paragraphs)

    READINGS.mkdir(parents=True, exist_ok=True)
    days = sorted({day for _, day in wanted if day})
    with ProcessPoolExecutor(DOWNLOADS_AT_ONCE) as processes:
        by_day = dict(zip(days, processes.map(editions, days)))

    for (act, day), paragraphs in sorted(wanted.items(), key=str):
        print(gather(act, day, paragraphs, *by_day[day]) if day else f"{act}: the capture does not give its date")


if __name__ == "__main__":
    main()
