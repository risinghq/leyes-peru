"""The command line: `python -m laws`."""

import argparse
import sys
from datetime import date

from laws import (
    calendar,
    comparison,
    compilation,
    constitution,
    coverage,
    editions,
    history,
    index,
    ingestion,
    inventory,
    law_checks,
    reports,
    results,
    validation,
)
from laws.compilation import CONSTITUTION
from laws.corpus import matches, records, require_https


def iso_day(text):
    return date.fromisoformat(text).isoformat()


def today():
    return date.today().isoformat()


def rows(table):
    for row in table:
        yield "\t".join(str(field) for field in row)


def warn(notices):
    for notice in notices:
        print(f"Notice: {notice}", file=sys.stderr)


def require_edition_of_the_law(args):
    if args.law != CONSTITUTION:
        raise ValueError(f"the printed editions are of the Constitution: --edition does not accept --law {args.law}")


def show(args):
    if args.edition:
        require_edition_of_the_law(args)
        yield f"# Artículo {args.unit}\n\n{editions.article(args.edition, args.unit)}"
        return
    day = args.date or today()
    text = reports.show(args.law, args.unit, day)
    warn(reports.notices(args.law, args.unit, day, args.district))
    yield text.removesuffix("\n")


def search(args):
    if args.edition:
        require_edition_of_the_law(args)
        articles = editions.articles(editions.text(args.edition))
        return rows(matches(args.query, articles.items()))
    return rows(reports.search(args.law, args.query, args.date or today()))


def diff(args):
    warn(reports.notices(args.law, args.unit, args.end))
    return reports.difference(args.law, args.unit, args.start, args.end)


def edition(args):
    if args.identifier:
        yield editions.text(args.identifier).removesuffix("\n")
        return
    for key, record in records("ediciones").items():
        yield f'{key}\t{record["titulo"]}\t{require_https(record["fuente"])}'


def compiled(args):
    if args.identifier is None:
        yield from compilation_rows(args.search)
        return

    record = comparison.compiled_law(args.identifier)
    origin = record["source"]
    yield f'{record["title"]} · {origin["text_cutoff_date"]} · {origin["url"]}'
    text = comparison.compiled_text(args.identifier)
    if args.search is None:
        yield text.removesuffix("\n")
    else:
        yield from rows(matches(args.search, [(args.identifier, text)]))


def compilation_rows(query):
    catalog = comparison.compiled_laws()
    if query is not None:
        return rows(matches(query, ((key, comparison.compiled_text(key)) for key in catalog)))
    return rows((key, record["title"], record["source"]["text_cutoff_date"]) for key, record in catalog.items())


def bill(args):
    return reports.bill(args.identifier) if args.identifier else rows(reports.bill_record_rows())


def votes(args):
    return rows(reports.votes_of(args.legislator) if args.legislator else reports.vote_rows())


def archive_coverage(args):
    for title, section in coverage.SECTIONS.items():
        yield f"\n# {title}\n"
        yield from rows(section())


def national_inventory(args):
    for row, state, key in inventory.states():
        if args.state in (None, state):
            yield "\t".join((row["id"], state, row["materia"], row["titulo"], row["norma"], key))


def spij_index(args):
    subjects = index.catalog()["materias"]
    for row, state in index.states():
        if args.state in (None, state):
            names = "; ".join(subjects[key] for key in row["materias"].split())
            yield "\t".join((row["identificador"], state, row["norma"], row["titulo"], names))


def review(args):
    if args.law:
        yield law_checks.queue(args.law).removesuffix("\n")
        return
    yield "\t".join(("law", *law_checks.REVIEW_STATES))
    for key in compilation.instruments():
        yield "\t".join((key, *map(str, coverage.measures_of(key)["review"])))


def build(args):
    for title, component in (("Constitution", constitution), ("Review queues", results)):
        total, changed = component.build()
        yield f"{title}. Files: {total}. Changed: {changed}."


def export_history(args):
    tip, revisions = history.export(args.target)
    yield f"{args.target}\t{tip}\t{revisions} revisions"


def ingest(args):
    if args.reviewed and not args.apply:
        raise ValueError("--reviewed only has an effect with --apply")
    examination, written = ingestion.ingest(args.capture, args.file, apply=args.apply, reviewed=args.reviewed)

    yield f"{examination.key}. Routine changes: {len(examination.routine)}. To review: {len(examination.ambiguous)}."
    for group, changes in (("routine", examination.routine), ("review", examination.ambiguous)):
        yield from rows((group, *change) for change in changes)
    yield f"Lines that differ from the archived capture: {examination.lines}."
    if written is None:
        yield "Nothing was written. Repeat with --apply to save the capture."
    else:
        yield f"Capture saved. Derived files that changed: {written}."


def command(commands, name, action, summary):
    parser = commands.add_parser(name, help=summary, description=summary)
    parser.set_defaults(action=action)
    return parser


def with_law(parser):
    parser.add_argument("--law", default=CONSTITUTION, help="Law of the catalogue. By default, the Constitution.")
    return parser


def with_date(parser):
    selection = with_law(parser).add_mutually_exclusive_group()
    selection.add_argument("--date", type=iso_day, help="Day of the text in force, YYYY-MM-DD. By default, today.")
    selection.add_argument("--edition", help="Printed edition of Congress.")


def text_commands(commands):
    reading = command(commands, "show", show, "Read the text of a unit in force on a date.")
    reading.add_argument("unit")
    reading.add_argument("--district", help="Judicial district, for a law that started by districts.")
    with_date(reading)

    districts = command(
        commands, "calendar", lambda args: rows(calendar.rows(args.law)),
        "List the judicial districts and the day when the law started there.",
    )
    districts.add_argument("law", nargs="?", default="pe-codigo-procesal-penal-dl-957")

    query = command(commands, "search", search, "Search for a phrase in the text in force.")
    query.add_argument("query")
    with_date(query)

    between_dates = command(commands, "diff", diff, "Compare a unit between two dates.")
    between_dates.add_argument("unit")
    between_dates.add_argument("start", type=iso_day)
    between_dates.add_argument("end", type=iso_day)
    with_law(between_dates)

    versions = command(
        commands, "history", lambda args: rows(reports.history(args.law, args.unit)), "List the versions of a unit."
    )
    versions.add_argument("unit")
    with_law(versions)


def edition_commands(commands):
    printed = command(commands, "edition", edition, "List the printed editions or read one whole.")
    printed.add_argument("identifier", nargs="?")

    between_editions = command(
        commands, "compare", lambda args: editions.compare(args.article, args.earlier, args.later),
        "Compare an article between two printed editions.",
    )
    for argument in ("article", "earlier", "later"):
        between_editions.add_argument(argument)

    compilations = command(commands, "compilation", compiled, "Read the compilations of El Peruano.")
    compilations.add_argument("identifier", nargs="?")
    compilations.add_argument("--search")


def proceeding_commands(commands):
    reform_list = command(
        commands, "reforms", lambda args: rows(reports.reform_rows(args.article)), "List the constitutional reforms."
    )
    reform_list.add_argument("--article")
    reform = command(
        commands, "reform", lambda args: reports.reform(args.identifier),
        "Show the articles, bills and votes of a reform.",
    )
    reform.add_argument("identifier")

    vote_list = command(commands, "votes", votes, "List the votes, or those of one legislator.")
    vote_list.add_argument("--legislator")
    vote = command(
        commands, "vote", lambda args: reports.vote(args.identifier), "Read a vote and its list of names."
    )
    vote.add_argument("identifier")
    bill_file = command(
        commands, "bill-file", lambda args: reports.bill_file(args.law),
        "Show the passage through Congress of a law that changes a code.",
    )
    bill_file.add_argument("law")


def bill_commands(commands):
    register = command(
        commands, "bills",
        lambda args: rows(reports.bill_rows(args.query, args.state, args.outcome, args.period)),
        "Search for bills in the registers of Congress.",
    )
    register.add_argument("query", nargs="?", default="")
    register.add_argument("--state", help="State as the portal of Congress writes it.")
    register.add_argument("--outcome", help="Class of outcome: archivado, retirado, rechazado and others.")
    register.add_argument("--period")

    failed = command(commands, "bill", bill, "List the failed constitutional reforms or read one.")
    failed.add_argument("identifier", nargs="?")


def archive_commands(commands):
    command(commands, "check", lambda args: validation.check(), "Check the archive and its references.")
    command(commands, "build", build, "Regenerate the files derived from the captures.")
    command(commands, "coverage", archive_coverage, "Measure the coverage by law, period and chamber.")

    national = command(commands, "inventory", national_inventory, "List the national inventory and its state.")
    national.add_argument("--state", choices=inventory.STATES)
    by_subject = command(commands, "index", spij_index, "List the laws of the index of SPIJ and their state.")
    by_subject.add_argument("--state", choices=index.STATES)
    issues = command(commands, "review", review, "Count or list the annotations to review.")
    issues.add_argument("law", nargs="?")
    disagreements = command(
        commands, "discrepancies", lambda args: rows(reports.discrepancy_rows(args.unit)),
        "List the disagreements between sources and their resolution.",
    )
    disagreements.add_argument("unit", nargs="?")

    exported = command(commands, "export-history", export_history, "Write the Git history of the Constitution.")
    exported.add_argument("target")
    ingested = command(commands, "ingest", ingest, "Compare a new capture with the archived one and save it.")
    ingested.add_argument("capture")
    ingested.add_argument("file")
    ingested.add_argument("--apply", action="store_true", help="Save the capture and regenerate the derived files.")
    ingested.add_argument("--reviewed", action="store_true", help="Confirm that the ambiguous changes were examined.")


def argument_parser():
    root = argparse.ArgumentParser(prog="laws", description="Read the legislative archive of Peru.")
    commands = root.add_subparsers(metavar="command", required=True)
    for group in (text_commands, edition_commands, proceeding_commands, bill_commands, archive_commands):
        group(commands)
    return root


def main(arguments=None):
    args = argument_parser().parse_args(arguments)
    try:
        for line in args.action(args):
            print(line)
    except (KeyError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
