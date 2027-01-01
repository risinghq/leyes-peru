"""The history of each unit of a law, its text on a date and the notices that the reader of that text needs."""

from laws import comparison, compilation, sources, suspensions
from laws import units as law_units
from laws.compilation import CONSTITUTION


def codes():
    return [key for key in compilation.instruments() if key != CONSTITUTION]


def units(key):
    return {unit.id: unit for unit in compilation.reading(key).units}


def unit_of(key, identifier):
    found = units(key)
    if identifier not in found:
        raise ValueError(f"article outside the coverage of {key}: {identifier}")
    return found[identifier]


def history(key, identifier):
    law, unit = compilation.reading(key), unit_of(key, identifier)
    entries = []
    for position, version in enumerate(law_units.versions(unit)):
        entry = {"desde": version["desde"], "actos": version["actos"], "sumilla": version["sumilla"], "texto": version["texto"]}
        if not version["texto"]:
            entry["estado"] = "derogado"
        elif position == 0 and not unit.pending_addition and version["desde"] > compilation.instrument(key)["desde"]:
            entry["estado"] = "incorporado"
        evidence = compilation.evidence(law, unit, version)
        entries.append(entry | compilation.provenance(version["actos"][-1], key, evidence) | {"evidencia": evidence})
    record = {"titulo": compilation.title(unit), "clase": unit.kind, "versiones": entries}
    if unit.pending_addition:
        record["incorporacion_pendiente"] = unit.pending_addition
    return record


def text_of(record, entry):
    act = entry["actos"][-1]
    ending = "Declarado inconstitucional, sin efecto" if act.startswith("expediente-") else "Derogado"
    body = entry["texto"] or f'{ending} desde {entry["desde"]} por [{act}]({entry["fuente"]}).'
    title = f'*{entry["sumilla"]}*\n\n' if entry["sumilla"] else ""
    return f'# {record["titulo"]}\n\n{title}{body}\n'


def notices(key, identifier, day):
    record = compilation.instrument(key)
    if record["estado"] != "verificado":
        yield f'{record["titulo"]}: text {record["estado"]}, not verified against each publication.'
    if "aviso" in record:
        yield record["aviso"]
    if "hasta" in record and day >= record["hasta"]["desde"]:
        yield record["hasta"]["nota"]
    elif "corte" in record and day > record["corte"]:
        yield f'The capture reaches {record["corte"]}. It does not include later changes.'

    yield from private_edition_notices(key)

    unit = unit_of(key, identifier)
    yield from law_units.readings_on(unit, day)
    yield from compilation.territorial_notices(acts_on(unit, day), unit.id)
    yield from suspensions.notices(key, identifier, day)
    yield from unpublished_act_notices(key, unit, day)

    for issue in compilation.reading(key).issues:
        if issue.unit == identifier:
            yield f"Annotation ({issue.state}) at {issue.line}: {issue.reason.rstrip('.')}. «{issue.annotation}»"


def private_edition_notices(key):
    for capture in compilation.instrument(key).get("contraste", {}).get("publicaciones", ()):
        if not sources.source(capture)["oficial"]:
            yield f"Text compared with a private edition, not with the official publication: {sources.source(capture)['titulo']}."


def unpublished_act_notices(key, unit, day):
    sought = comparison.acts_without_publication(key)
    for act in acts_on(unit, day):
        if act in sought:
            yield f"Text according to SPIJ, not compared: the publication of {act} was not found. {sought[act]}"


def acts_on(unit, day):
    """The acts that gave the text in force that day, or the one that left the unit without text."""
    applicable = compilation.version_on(law_units.versions(unit), day)
    own = [paragraph.act for paragraph in law_units.paragraphs_on(unit, day)]
    return sorted({*own, *(applicable["actos"] if applicable else ())})
