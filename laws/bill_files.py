"""The passage through Congress of each law that changes an archived text: its bills, its steps and its counts."""

import re
from datetime import date
from urllib.parse import urlsplit

from laws import bills, links, results, votes
from laws.corpus import records, require_https

DIRECTORY = "catalogo/expedientes"
START_OF_PERIOD = "2021-07-27"
PUBLISHED = "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO"
APPROVAL = re.compile(r"\bAPROBAD[OA]\b|^EXONERADO DE SEGUNDA VOTACIÓN")


def catalog():
    return records(DIRECTORY)


def bill_file(law):
    if law not in catalog():
        raise ValueError(f"law without a linked bill file: {law}")
    return catalog()[law]


def link(law):
    record = bill_file(law)
    if "fuente" in record:
        return record["fuente"]
    if "proyecto" in record:
        return bills.link(bills.period_of(record["proyecto"]), record["proyecto"])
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
    return [step for step in bill_file(law).get("seguimientos", ()) if APPROVAL.search(step["estado"])]


def linked_and_missing(key):
    recent = {
        act
        for act, publication in amending_acts(key).items()
        if act.startswith("ley-") and publication >= START_OF_PERIOD
    }
    return sorted(recent & catalog().keys()), sorted(recent - catalog().keys())


def publications(record):
    return {step["fecha"] for step in record["seguimientos"] if step["estado"] == PUBLISHED}


def verify_source(url):
    host = urlsplit(require_https(url)).hostname or ""
    if host != "congreso.gob.pe" and not host.endswith(".congreso.gob.pe"):
        raise ValueError(f"source foreign to Congress: {url}")


def verify_votes(law, step):
    """Require possible counts, and that the last one approve what the step gives as approved.

    The last one is `votos_finales`, which adds the oral votes. It appears only if the electronic count is not enough.
    """
    if not APPROVAL.search(step["estado"]):
        raise ValueError(f"count in a step that is not an approval in {law}, {step['fecha']}: {step['estado']}")
    verify_count(law, step, step["votos"])
    if "votos_finales" not in step:
        if not approves(step["votos"]):
            raise ValueError(f"count contrary to the approval in {law}, {step['fecha']}: {step['votos']}")
        return

    verify_count(law, step, step["votos_finales"])
    if approves(step["votos"]) or not approves(step["votos_finales"]):
        raise ValueError(f"final votes that do not decide the approval in {law}, {step['fecha']}: {step['votos_finales']}")


def approves(count):
    return count["favor"] > count.get("contra", 0)


def verify_count(law, step, count):
    """Require a well-formed count that fits in the legal number and matches the detail of the step.

    If the source does not print the votes against or the abstentions, the count omits that figure.
    """
    foreign = count.keys() - set(votes.DIRECTIONS)
    if "favor" not in count or foreign or any(type(total) is not int or total < 0 for total in count.values()):
        raise ValueError(f"malformed count in {law}, {step['fecha']}: {count}")
    if sum(count.values()) > votes.legal_number(law, step["fecha"], step.get("camara")):
        raise ValueError(f"count greater than the legal number of members in {law}, {step['fecha']}: {count}")
    if not {total for total in count.values() if total > 1} <= {int(figure) for figure in re.findall(r"\d+", step["detalle"])}:
        raise ValueError(f"count different from its detail in {law}, {step['fecha']}: {count}")


def verify_gap(law, record):
    """Require an explanation of why the bill is missing, and that each known step cite its own source."""
    gap = record.get("brecha")
    if not gap or not gap.get("detalle") or not gap.get("fuentes"):
        raise ValueError(f"law without a bill or a documented gap: {law}")
    for url in gap["fuentes"]:
        verify_source(url)
    if any("fuente" not in step for step in record["seguimientos"]):
        raise ValueError(f"step without a source in a law without a bill: {law}")


def verify_bills(record):
    if "fuente" in record:
        verify_source(record["fuente"])
    for bill in bills_of(record):
        bills.verify(bill)


def verify_steps(law, record, publication):
    for step in record["seguimientos"]:
        date.fromisoformat(step["fecha"])
        if "fuente" in step:
            verify_source(step["fuente"])
        if "votos" in step:
            verify_votes(law, step)
        elif "sin_lista" in step:
            raise ValueError(f"reason for a missing list in a step without a count in {law}, {step['fecha']}")
    if publication not in publications(record):
        raise ValueError(f"publication date not reconciled between SPIJ and Congress: {law}")


def bills_of(record):
    if "proyecto" not in record:
        return ()
    revision = [record["revision"]] if "revision" in record else []
    return (record["proyecto"], *record["acumulados"], *revision)


def check(files):
    laws = amending_laws()
    for law, record in files.items():
        if law not in laws:
            raise ValueError(f"bill file of a law that changes no code: {law}")

        if "proyecto" in record:
            verify_bills(record)
        else:
            verify_gap(law, record)
        links.verify(law, bills_of(record))
        if "proyecto" in record or record["seguimientos"]:
            verify_steps(law, record, laws[law])
    return len(files)
