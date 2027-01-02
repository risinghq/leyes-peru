"""The answers of the command line: texts, histories, votes and bill files as lines to print."""

from laws import (
    bill_files,
    bills,
    calendar,
    compilation,
    constitution,
    editions,
    law_texts,
    matching,
    reforms,
    residual_force,
    vote_sheets,
    votes,
)
from laws.compilation import CONSTITUTION
from laws.corpus import matches, records


def record_of(law, unit):
    record = constitution.history(unit) if law == CONSTITUTION else law_texts.history(law, unit)
    if not record["versions"] and not record.get("pending_addition"):
        raise ValueError(f"the unit {unit} has no text of its own in {law}")
    return record


def text_on(law, unit, day):
    if law == CONSTITUTION:
        return constitution.text_on(unit, day)
    record = record_of(law, unit)
    entry = applicable_version(law, unit, record["versions"], day)
    return entry, entry and law_texts.text_of(record, entry)


def applicable_version(law, unit, versions, day):
    if residual_force.applies(law, unit, day):
        return residual_force.last_text(versions, day)
    return compilation.version_on(versions, day)


def notices(law, unit, day, district=None):
    notice = compilation.commencement_notice(record_of(law, unit)["versions"], day)
    if notice:
        yield notice
    if law != CONSTITUTION:
        yield from law_texts.notices(law, unit, day)
    if residual_force.applies(law, unit, day):
        yield from residual_force.notices(law, unit, day, district)
        return
    yield from calendar.notices(law, unit, day, district)


def require_coverage(law, unit, day):
    """An article can be in force before the rest of its law: then it counts from its own start."""
    base = compilation.instrument(law)["start"]
    first = [version["start"] for version in record_of(law, unit)["versions"][:1]]
    if day < min(base, *first):
        raise ValueError(f"date before the coverage of the article {unit}")


def show(law, unit, day):
    record = record_of(law, unit)
    require_coverage(law, unit, day)
    _, text = text_on(law, unit, day)
    if not record["versions"]:
        return f'{record["title"]}. Not in force until its regulation is published.\n'
    if text is None:
        first = record["versions"][0]
        if act := record.get("pending_addition"):
            return (
                f'{record["title"]} added by {act}, without an established start date. '
                f'First dated text: {first["start"]}, by {first["acts"][-1]}.\n'
            )
        return f'{record["title"]} added from {first["start"]} by {first["acts"][-1]}.\n'
    return text


def difference(law, unit, start, end):
    for day in (start, end):
        require_coverage(law, unit, day)
    old, new = (text_on(law, unit, day)[1] or "" for day in (start, end))
    return editions.difference(old, new, f"{start}/{unit}", f"{end}/{unit}")


def texts_in_force(law, day):
    if law == CONSTITUTION:
        yield from constitution.texts_in_force(day)
        return
    for unit in law_texts.units(law):
        record = law_texts.history(law, unit)
        entry = applicable_version(law, unit, record["versions"], day)
        if entry and entry["text"]:
            yield unit, law_texts.text_of(record, entry)


def search(law, query, day):
    return matches(query, texts_in_force(law, day))


def history(law, unit):
    record = record_of(law, unit)
    if law == CONSTITUTION:
        yield from mentions(unit)
    for entry in record["versions"]:
        state = [entry["state"]] if "state" in entry else []
        yield entry["start"], ", ".join(entry["acts"]), entry["source"], *state
    if act := record.get("pending_addition"):
        yield "addition without a date" if record["versions"] else "not yet in force", act, compilation.act_source(act, law)


def mentions(unit):
    for key, edition in records("editions").items():
        if unit in editions.articles(editions.text(key)):
            yield "Edition", key, edition["source"]
    for origin, publication, law, action, source in reforms.mentions(unit):
        yield origin, publication, law, *([action] if action else []), source


def reform_rows(article):
    for key, entry in reforms.catalog().items():
        if article and article not in entry["articles"] and article not in reforms.units(key):
            continue
        registered = reforms.proceeding(key)["votes"]
        with_names = sum("roll_call" in votes.vote(vote) for vote in registered)
        yield entry["publication"], key, entry["title"], f"votes {len(registered)}, with names {with_names}"


def reform(key):
    entry, proceeding = reforms.reform(key), reforms.proceeding(key)
    act = compilation.acts()[key]
    yield entry["title"]
    yield f'Publication · {entry["publication"]} · {compilation.act_source(key, CONSTITUTION)}'
    if "commencement" in act:
        yield f'Start · {act["commencement"]["start"]} · «{act["commencement"]["clause"]}» · {act["commencement"]["source"]}'
    yield from scope(key, entry, proceeding)

    yield f'\nBills of the period {proceeding["period"]} · {", ".join(proceeding["bills"])} · {proceeding["bills_source"]}'
    for vote in proceeding["votes"]:
        yield from vote_report(vote)
    if "referendum" in proceeding:
        yield from referendum(proceeding["referendum"])
    for gap in proceeding.get("gaps", ()):
        yield f"Gap · {gap}"


def scope(key, entry, proceeding):
    official = reforms.published(key)
    if official:
        yield "\nArticles affected according to the publication"
        for action, articles in official.items():
            yield f'  {action}: {", ".join(articles)}'
        yield f'{proceeding["official_publication"]["scope"]} {proceeding["official_publication"]["source"]}'

    yield "\nUnits of the archive with text from this reform"
    for unit, version in constitution.units_of_act(key):
        yield f'  {unit} · {version.get("state", "amended")} · {version["start"]}'
    if entry["articles"]:
        yield f'Articles that the appendix mentions · {", ".join(entry["articles"])} · {entry["source"]}'
    if "note" in entry:
        yield entry["note"]


def referendum(data):
    yield f'\n{data["date"]} · Referendum, question {data["question"]} · {data["result"]}'
    yield f'  yes {data["yes"]}, no {data["no"]}'
    yield f'  {data["source"]}'


def figures(count):
    return ", ".join(
        f"{field.replace('_', ' ')} {total}"
        for field, total in count.items()
        if field not in ("scope", "source", "prevails")
    )


def vote_report(key):
    record = votes.vote(key)
    yield f'\n{record["date"]} · {record["body"]} · {record["stage"]} · {record["result"]}'
    yield record["text"]
    yield record["source"]
    for count in record.get("tallies", ()):
        ruling = " · prevails over the incomplete list" if count.get("prevails") else ""
        yield f'  {count["scope"]} · {figures(count)}{ruling}'
        yield f'  {count["source"]}'

    if "roll_call" in record:
        yield from list_of_names(key, record["roll_call"])
    if "statements" in record:
        yield from statements(record["statements"])
    if "gap" in record:
        yield f'  Gap · {record["gap"]}'


def list_of_names(key, nominal):
    yield f'  Transcribed list of names · votes/{key}.csv · {figures(nominal["tally"])}'
    yield f'  List of names in PDF · {nominal["source"]}'
    for field, label in (("difference", "Difference"), ("note", "Note")):
        if field in nominal:
            yield f"  {label} · {nominal[field]}"


def statements(data):
    for direction in votes.DIRECTIONS:
        if direction in data:
            yield f'  Statements {votes.LABELS[direction]} · {", ".join(data[direction])}'
    yield f'  {data["source"]}'


def vote_rows():
    for key, record in votes.catalog().items():
        names = "list of names" if "roll_call" in record else "no list of names"
        yield key, record["date"], record["body"], record["stage"], record["result"], names


def votes_of(legislator):
    for key, record, name, direction, origin in votes.votes_of(legislator):
        yield key, record["date"], record["stage"], name, direction, origin
    for law, step, name, direction in vote_sheets.votes_of(legislator):
        yield law, step["date"], step["state"], name, direction, "vote sheet"


def vote(key):
    yield from vote_report(key)
    if "roll_call" in votes.vote(key):
        yield ""
        for name, direction in votes.name_list(key):
            yield f"{name}\t{direction}"


def bill_rows(query, state, kind, period):
    for key, chamber, row in bills.search(query, state, kind, period):
        filed = row["filed"] or row["printed_date"]
        url = bills.row_link(key, chamber, row)
        yield row["bill"], filed, row["state"], row["title"], url, row.get("authors", "")


def bill_record_rows():
    for key, record in bills.bill_records().items():
        yield key, record["result_date"], record["result"], record["title"]


def bill(key):
    record = bills.bill_record(key)
    yield record["title"]
    yield f'Filed · {record["filed"] or "no date found"}'
    yield f'Outcome · {record["result_date"] or "no date found"} · {record["result"]}'
    yield record["source"]
    for vote in record.get("votes", ()):
        yield from vote_report(vote)
    for gap in record.get("gaps", ()):
        yield f"Gap · {gap}"


def bill_file(law):
    record = bill_files.bill_file(law)
    yield from bills_of_file(law, record)

    for key, units in bill_files.units(law):
        yield f'{key} · {", ".join(units)}'
    for _, detail, resolution, *_ in discrepancy_rows(law):
        yield f"Discrepancy · {detail} {resolution}"
    yield ""
    for step in record["steps"]:
        yield "\t".join(step_fields(step))


def bills_of_file(law, record):
    if "bill" not in record:
        yield f"{law} · no identified bill"
        yield f'Gap · {record["gap"]["detail"]}'
        for source in record["gap"]["sources"]:
            yield f"Source · {source}"
        return

    yield f'{law} · bill {record["bill"]} · {bill_files.link(law)}'
    if record["joined_bills"]:
        yield f'Joined bills · {", ".join(record["joined_bills"])}'
    if revision := record.get("review"):
        chamber = bills.CHAMBERS[bills.chamber_of(revision)]
        yield f"Revising chamber · {chamber} · {revision} · {bills.link(bills.period_of(revision), revision)}"


def step_fields(step):
    yield step["date"]
    if "chamber" in step:
        yield bills.CHAMBERS[step["chamber"]]
    yield step["state"]
    yield step["detail"]
    if "source" in step:
        yield step["source"]
    if vote_sheets.has_list(step):
        yield f"votes/laws/{vote_sheets.path_of(step).name}"
    if "without_tally" in step:
        yield f'No count: {step["without_tally"]}'
    if "without_list" in step:
        yield f'No list of names: {step["without_list"]}'


def discrepancy_rows(unit):
    for entry in matching.registered():
        if unit in (None, entry["unit"]):
            yield entry["unit"], entry["detail"], entry["settlement"], *entry.get("sources", ())
