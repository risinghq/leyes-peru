"""How much of each law, period and chamber the archive has."""

from collections import Counter

from laws import (
    bill_files,
    bills,
    comparison,
    compilation,
    inventory,
    law_checks,
    reforms,
    results,
    vote_sheets,
    votes,
)
from laws.compilation import CONSTITUTION

MILITARY_GOVERNMENT = "1968-1980, without Congress"
CLOSURE_OF_1992 = "1992, without Congress"
WITHOUT_CONGRESS = (MILITARY_GOVERNMENT, CLOSURE_OF_1992)
PERIODS = (
    ("Before October 1968", ""),
    (MILITARY_GOVERNMENT, "1968-10-03"),
    ("1980-1985", "1980-07-28"),
    ("1985-1990", "1985-07-28"),
    ("1990-1992", "1990-07-28"),
    (CLOSURE_OF_1992, "1992-04-06"),
    ("1992-1995", "1992-12-31"),
    ("1995-2000", "1995-07-27"),
    ("2000-2001", "2000-07-27"),
    ("2001-2006", "2001-07-27"),
    ("2006-2011", "2006-07-27"),
    ("2011-2016", "2011-07-27"),
    ("2016-2021", "2016-07-27"),
    ("2021-2026", "2021-07-27"),
    ("2026-2031", "2026-07-27"),
)


def period_of(publication):
    return next(name for name, start in reversed(PERIODS) if start <= publication)


def proportion(part, total):
    return f"{part}/{total}" + (f" ({part / total:.1%})" if total else "")


def agreement(key, measures):
    if key == CONSTITUTION:
        return "see «check»"
    if "comparison" not in measures:
        return "without a reference"
    equal, different = measures["comparison"]["equal"], measures["comparison"]["different"]
    return proportion(equal, equal + different)


def measures_of(key):
    return results.measure(key) if key == CONSTITUTION else results.results()[key].measures


def instruments():
    columns = ("articles", "units", "versions", "acts")
    yield "law", "state", "start", *columns, *law_checks.REVIEW_STATES, "agreement", comparison.UNDECIDED
    for key, record in compilation.instruments().items():
        measures = measures_of(key)
        yield (
            key,
            record["state"],
            record["start"],
            proportion(measures["numbered"], record["articles"]),
            measures["units"],
            measures["versions"],
            len(acts_of(key)),
            *measures["review"],
            agreement(key, measures),
            measures.get("comparison", {}).get("undecided", 0),
        )


def acts_of(key):
    if key != CONSTITUTION:
        return bill_files.amending_acts(key)
    return {
        act: record["publication"]
        for act, record in compilation.acts().items()
        if record.get("law", CONSTITUTION) == key and record["kind"] != "promulgation"
    }


def passage(law):
    """Whether the archive has the bill of a law, a dated vote, its count and its list of names."""
    if law in reforms.proceedings():
        registered = [votes.vote(key) for key in reforms.proceeding(law)["votes"]]
        return True, bool(registered), *(any(field in record for record in registered) for field in ("tallies", "roll_call"))
    if law in bill_files.catalog():
        approvals = bill_files.approvals(law)
        with_count = any("tally" in step for step in approvals)
        with_list = any(vote_sheets.has_list(step) for step in approvals)
        return "bill" in bill_files.bill_file(law), bool(approvals), with_count, with_list
    return False, False, False, False


def periods():
    yield "law", "period", "acts", "laws", "with_bill", "with_dated_vote", "with_count", "with_names"
    for key in compilation.instruments():
        by_period = {}
        for act, publication in acts_of(key).items():
            by_period.setdefault(period_of(publication), []).append(act)
        for name, _ in PERIODS:
            if name in by_period:
                yield key, name, *tallies_of_period(by_period[name])


def tallies_of_period(acts):
    laws = [act for act in acts if act.startswith("ley-")]
    passages = [passage(law) for law in laws]
    achieved = (sum(known[position] for known in passages) for position in range(4))
    return len(acts), len(laws), *(proportion(total, len(laws)) for total in achieved)


def approvals():
    """The approvals of the amending laws, by the day of the vote."""
    yield "period", "approvals", "with_count", "with_names", "explained", "pending"
    by_period = {}
    for law in bill_files.catalog():
        for step in bill_files.approvals(law):
            by_period.setdefault(period_of(step["date"]), []).append(step)
    for name, _ in PERIODS:
        if steps := by_period.get(name):
            yield (
                name,
                len(steps),
                proportion(sum("tally" in step for step in steps), len(steps)),
                sum(map(vote_sheets.has_list, steps)),
                sum("without_tally" in step for step in steps),
                sum(map(bill_files.is_pending, steps)),
            )


def rounds():
    yield "period", "body", "reforms", "votes", "rounds", "with_names", "individual_votes", "gaps"
    groups = {}
    for law, data in reforms.proceedings().items():
        for key in data["votes"]:
            groups.setdefault((data["period"], votes.vote(key)["body"]), []).append((law, key))
    for (period, body), linked in sorted(groups.items()):
        keys = sorted({key for _, key in linked})
        records = [votes.vote(key) for key in keys]
        with_names = [key for key, record in zip(keys, records) if "roll_call" in record]
        yield (
            period,
            body,
            len({law for law, _ in linked}),
            len(records),
            sum(record["stage"] in votes.ROUNDS for record in records),
            proportion(len(with_names), len(records)),
            sum(len(votes.name_list(key)) for key in with_names),
            sum("gap" in record for record in records),
        )


def registers():
    outcomes = list(bills.catalog()["outcomes"])
    yield "period", "chamber", "bills", *outcomes
    for name, _ in PERIODS:
        if name in WITHOUT_CONGRESS:
            continue
        if name[:4] not in bills.periods():
            yield name, "all", "without a register", *("" for _ in outcomes)
            continue
        for code, tally in bills.count(name[:4]).items():
            yield name, bills.CHAMBERS[code], sum(tally.values()), *(tally[outcome] for outcome in outcomes)


def national():
    yield "subject", "laws", *inventory.STATES
    by_subject = {}
    for row, state, _ in inventory.states():
        by_subject.setdefault(row["subject"], Counter())[state] += 1
    for subject, tally in sorted(by_subject.items(), key=lambda pair: (-sum(pair[1].values()), pair[0])):
        yield subject, sum(tally.values()), *(tally[state] for state in inventory.STATES)
    total = sum(by_subject.values(), Counter())
    yield "Total", sum(total.values()), *(total[state] for state in inventory.STATES)


SECTIONS = {
    "Instruments": instruments,
    "Amending acts by law and period of publication": periods,
    "Approvals of the amending laws by period": approvals,
    "Votes of the 36 reforms by period and body": rounds,
    "Registers of bills by period and chamber": registers,
    "National inventory by subject": national,
}
