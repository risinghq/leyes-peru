"""Every check of the archive, in the order of its report."""

from laws import (
    bill_files,
    bills,
    comparison,
    constitution,
    editions,
    index,
    inventory,
    law_folder,
    legislators,
    links,
    matching,
    reforms,
    results,
    sources,
    vote_sheets,
    votes,
)


def of_the_text():
    yield f"Sources archived with their sha256. Captures: {sources.check()}."
    yield f"Files of corrections and decisions: {law_folder.check()}."
    for key, articles in editions.check():
        yield f"Edition {key}. Articles: {articles}."
    yield f"Founding compilations. Laws: {comparison.check_compilations()}."

    units, versions = constitution.check()
    yield f"Constitution reproduced from the capture. Units: {units}. Versions: {versions}."
    for key, articles in results.check():
        yield f"{key} reproduced from the capture. Articles: {articles}."
    yield f"Acts with a single publication date in every text: {len(bill_files.act_publications())}."


def of_the_comparison():
    tally, registered = matching.check()
    for group in ("ley", "edicion", "original"):
        pairs = [pair for key, pair in tally.items() if key.startswith(f"{group}:")]
        equal, total = (sum(column) for column in zip(*pairs))
        yield f"Matching of the Constitution, {group}. Equal: {equal} of {total}."
    yield f"Registered differences of the matching: {registered}. Of metadata: {len(matching.metadata())}."
    for key, result in results.results().items():
        if measured := result.measures.get("comparison"):
            yield (
                f"Comparison of {key}. Different paragraphs: {measured['different']}. "
                f"Stretches only in the reference: {measured['missing']}. Undecided: {measured['undecided']}."
            )


def of_the_proceedings():
    rounds, lists, individual = votes.check(reforms.ordinary_laws())
    yield f"Votes: {rounds}. With a list of names: {lists}. Individual votes: {individual}."
    yield f"Constitutional reforms with a bill and a vote: {reforms.check()}."
    for period, chamber, total in bills.check_registers():
        yield f"Register of bills {period}, {chamber}. Bills: {total}."
    yield f"Bills published as law, 1995-2021: {links.check()}."
    yield f"Failed constitutional reforms: {bills.check_records(votes.catalog())}."
    yield f"Laws that change the codes, with a bill file: {bill_files.check(bill_files.catalog())}."
    yield f"Legislators in the lists by period: {legislators.check()}."
    lists, individual = vote_sheets.check()
    yield f"Votes of those laws with a list of names: {lists}. Individual votes: {individual}."
    yield f"National inventory. Laws: {inventory.check()}."
    yield f"Subject index of SPIJ. Laws: {index.check()}."


def check():
    for part in (of_the_text, of_the_comparison, of_the_proceedings):
        yield from part()
    yield "Valid archive."
