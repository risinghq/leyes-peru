"""The passage through Congress of each law that changes an archived text: its bills, its steps and its counts."""

import re
from datetime import date
from urllib.parse import urlsplit

from laws import bills, links, results, votes
from laws.corpus import records, require_https

DIRECTORY = "catalog/bill-files"
START_OF_PERIOD = "2021-07-27"
PUBLISHED = "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO"
# The portal also prints "NO APROBADO", and "PROPUESTA LEGISLATIVA APROBADA" for the letter that sends the text.
APPROVAL = re.compile(r"^(?!NO\b|PROPUESTA\b).*\bAPROBAD[OA]\b|^EXONERADO DE SEGUNDA VOTACIÓN")
# The typos "RECHAZDA" and "ALCAZÓ" are of the portal.
PORTAL_VOTE = re.compile(r"^ASISTENCIA Y VOTACIÓN")
FAILED_VOTE = re.compile(r"\bRECHAZA?DA\b|\bNO APROBADA\b|\bNO ALCAN?ZÓ\b")


def catalog():
    return records(DIRECTORY)


def bill_file(law):
    if law not in catalog():
        raise ValueError(f"law without a linked bill file: {law}")
    return catalog()[law]


def link(law):
    record = bill_file(law)
    if "source" in record:
        return record["source"]
    if "bill" in record:
        return bills.link(bills.period_of(record["bill"]), record["bill"])
    return None


def amending_acts(key):
    return {act: data["publication"] for act, data in results.results()[key].acts.items()}


def gather_publications(by_law):
    """Give each act its publication date, which must be the same in every text the act modifies."""
    found = {}
    for key, acts in by_law:
        for act, publication in acts.items():
            previous, where = found.setdefault(act, (publication, key))
            if previous != publication:
                raise ValueError(f"{act} with two publication dates: {previous} in {where}, {publication} in {key}")
    return {act: publication for act, (publication, _) in found.items()}


def act_publications():
    return gather_publications((key, amending_acts(key)) for key in results.results())


def amending_laws():
    return {act: publication for act, publication in act_publications().items() if act.startswith("ley-")}


def units(law):
    for key, result in results.results().items():
        if law in result.acts:
            yield key, result.acts[law]["units"]


def approvals(law):
    return [step for step in bill_file(law).get("steps", ()) if is_approval(step)]


def is_approval(step):
    """Whether the step is a vote that approved something.

    The portal prints on each step the state of the bill, not the result of the step: a letter or a rejected
    reconsideration also says "APROBADO". Only its detail tells them apart.
    """
    if not APPROVAL.search(step["state"]):
        return False
    detail = step.get("detail", "")
    return step["date"] < START_OF_PERIOD or bool(PORTAL_VOTE.search(detail) and not FAILED_VOTE.search(detail))


def is_pending(step):
    """Whether nobody has read the count of this approval, nor said why it has none."""
    return is_approval(step) and "tally" not in step and "without_tally" not in step


def linked_and_missing(key):
    recent = {
        act
        for act, publication in amending_acts(key).items()
        if act.startswith("ley-") and publication >= START_OF_PERIOD
    }
    return sorted(recent & catalog().keys()), sorted(recent - catalog().keys())


def publications(record):
    return {step["date"] for step in record["steps"] if step["state"] == PUBLISHED}


def verify_source(url):
    host = urlsplit(require_https(url)).hostname or ""
    if host != "congreso.gob.pe" and not host.endswith(".congreso.gob.pe"):
        raise ValueError(f"source foreign to Congress: {url}")


def verify_votes(law, step):
    """Require possible counts, and that the last one approve what the step gives as approved.

    The last one is `final_tally`, which adds the oral votes. It appears only if the electronic count is not enough.
    """
    if not APPROVAL.search(step["state"]):
        raise ValueError(f"count in a step that is not an approval in {law}, {step['date']}: {step['state']}")
    verify_count(law, step, step["tally"])
    if "final_tally" not in step:
        if is_approval(step) and not approves(step["tally"]):
            raise ValueError(f"count contrary to the approval in {law}, {step['date']}: {step['tally']}")
        return

    verify_count(law, step, step["final_tally"])
    if approves(step["tally"]) or not approves(step["final_tally"]):
        raise ValueError(f"final votes that do not decide the approval in {law}, {step['date']}: {step['final_tally']}")


def approves(count):
    return count["in_favor"] > count.get("against", 0)


def verify_count(law, step, count):
    """Require a well-formed count that fits in the legal number and matches the detail of the step.

    If the source does not print the votes against or the abstentions, the count omits that figure.
    """
    foreign = count.keys() - set(votes.DIRECTIONS)
    if "in_favor" not in count or foreign or any(type(total) is not int or total < 0 for total in count.values()):
        raise ValueError(f"malformed count in {law}, {step['date']}: {count}")
    if sum(count.values()) > votes.legal_number(law, step["date"], step.get("chamber")):
        raise ValueError(f"count greater than the legal number of members in {law}, {step['date']}: {count}")
    if not {total for total in count.values() if total > 1} <= {int(figure) for figure in re.findall(r"\d+", step["detail"])}:
        raise ValueError(f"count different from its detail in {law}, {step['date']}: {count}")


def verify_missing_count(law, step):
    """Require that a reason for a missing count belong to an approval that has none."""
    if not is_approval(step) or "tally" in step or not step["without_tally"].strip():
        raise ValueError(f"reason for a missing count out of place in {law}, {step['date']}: {step['state']}")


def verify_gap(law, record):
    """Require an explanation of why the bill is missing, and that each known step cite its own source."""
    gap = record.get("gap")
    if not gap or not gap.get("detail") or not gap.get("sources"):
        raise ValueError(f"law without a bill or a documented gap: {law}")
    for url in gap["sources"]:
        verify_source(url)
    if any("source" not in step for step in record["steps"]):
        raise ValueError(f"step without a source in a law without a bill: {law}")


def verify_bills(record):
    if "source" in record:
        verify_source(record["source"])
    for bill in bills_of(record):
        bills.verify(bill)


def verify_steps(law, record, publication):
    for step in record["steps"]:
        date.fromisoformat(step["date"])
        if "source" in step:
            verify_source(step["source"])
        if is_approval(step) and step["date"] > publication:
            raise ValueError(f"approval after the publication of {law}: {step['date']}, {step['state']}")
        if "without_tally" in step:
            verify_missing_count(law, step)
        if "tally" in step:
            verify_votes(law, step)
        elif "without_list" in step:
            raise ValueError(f"reason for a missing list in a step without a count in {law}, {step['date']}")
    if publication not in publications(record):
        raise ValueError(f"publication date not reconciled between SPIJ and Congress: {law}")


def bills_of(record):
    if "bill" not in record:
        return ()
    revision = [record["review"]] if "review" in record else []
    return (record["bill"], *record["joined_bills"], *revision)


def check(files):
    laws = amending_laws()
    for law, record in files.items():
        if law not in laws:
            raise ValueError(f"bill file of a law that changes no code: {law}")

        if "bill" in record:
            verify_bills(record)
        else:
            verify_gap(law, record)
        links.verify(law, bills_of(record))
        if "bill" in record or record["steps"]:
            verify_steps(law, record, laws[law])
    return len(files)
