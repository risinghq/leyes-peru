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
    if not record["versiones"] and not record.get("incorporacion_pendiente"):
        raise ValueError(f"the unit {unit} has no text of its own in {law}")
    return record


def text_on(law, unit, day):
    if law == CONSTITUTION:
        return constitution.text_on(unit, day)
    record = record_of(law, unit)
    entry = applicable_version(law, unit, record["versiones"], day)
    return entry, entry and law_texts.text_of(record, entry)


def applicable_version(law, unit, versions, day):
    if residual_force.applies(law, unit, day):
        return residual_force.last_text(versions, day)
    return compilation.version_on(versions, day)


def notices(law, unit, day, district=None):
    notice = compilation.commencement_notice(record_of(law, unit)["versiones"], day)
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
    base = compilation.instrument(law)["desde"]
    first = [version["desde"] for version in record_of(law, unit)["versiones"][:1]]
    if day < min(base, *first):
        raise ValueError(f"date before the coverage of the article {unit}")


def show(law, unit, day):
    record = record_of(law, unit)
    require_coverage(law, unit, day)
    _, text = text_on(law, unit, day)
    if not record["versiones"]:
        return f'{record["titulo"]}. Not in force until its regulation is published.\n'
    if text is None:
        first = record["versiones"][0]
        if act := record.get("incorporacion_pendiente"):
            return (
                f'{record["titulo"]} added by {act}, without an established start date. '
                f'First dated text: {first["desde"]}, by {first["actos"][-1]}.\n'
            )
        return f'{record["titulo"]} added from {first["desde"]} by {first["actos"][-1]}.\n'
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
        entry = applicable_version(law, unit, record["versiones"], day)
        if entry and entry["texto"]:
            yield unit, law_texts.text_of(record, entry)


def search(law, query, day):
    return matches(query, texts_in_force(law, day))


def history(law, unit):
    record = record_of(law, unit)
    if law == CONSTITUTION:
        yield from mentions(unit)
    for entry in record["versiones"]:
        state = [entry["estado"]] if "estado" in entry else []
        yield entry["desde"], ", ".join(entry["actos"]), entry["fuente"], *state
    if act := record.get("incorporacion_pendiente"):
        yield "addition without a date" if record["versiones"] else "not yet in force", act, compilation.act_source(act, law)


def mentions(unit):
    for key, edition in records("ediciones").items():
        if unit in editions.articles(editions.text(key)):
            yield "Edition", key, edition["fuente"]
    for origin, publication, law, action, source in reforms.mentions(unit):
        yield origin, publication, law, *([action] if action else []), source


def reform_rows(article):
    for key, entry in reforms.catalog().items():
        if article and article not in entry["articulos"] and article not in reforms.units(key):
            continue
        registered = reforms.proceeding(key)["votaciones"]
        with_names = sum("nominal" in votes.vote(vote) for vote in registered)
        yield entry["publicacion"], key, entry["titulo"], f"votes {len(registered)}, with names {with_names}"


def reform(key):
    entry, proceeding = reforms.reform(key), reforms.proceeding(key)
    act = compilation.acts()[key]
    yield entry["titulo"]
    yield f'Publication · {entry["publicacion"]} · {compilation.act_source(key, CONSTITUTION)}'
    if "vigencia" in act:
        yield f'Start · {act["vigencia"]["desde"]} · «{act["vigencia"]["clausula"]}» · {act["vigencia"]["fuente"]}'
    yield from scope(key, entry, proceeding)

    yield f'\nBills of the period {proceeding["periodo"]} · {", ".join(proceeding["proyectos"])} · {proceeding["fuente_proyectos"]}'
    for vote in proceeding["votaciones"]:
        yield from vote_report(vote)
    if "referendo" in proceeding:
        yield from referendum(proceeding["referendo"])
    for gap in proceeding.get("brechas", ()):
        yield f"Gap · {gap}"


def scope(key, entry, proceeding):
    official = reforms.published(key)
    if official:
        yield "\nArticles affected according to the publication"
        for action, articles in official.items():
            yield f'  {action}: {", ".join(articles)}'
        yield f'{proceeding["publicacion_oficial"]["alcance"]} {proceeding["publicacion_oficial"]["fuente"]}'

    yield "\nUnits of the archive with text from this reform"
    for unit, version in constitution.units_of_act(key):
        yield f'  {unit} · {version.get("estado", "modificado")} · {version["desde"]}'
    if entry["articulos"]:
        yield f'Articles that the appendix mentions · {", ".join(entry["articulos"])} · {entry["fuente"]}'
    if "nota" in entry:
        yield entry["nota"]


def referendum(data):
    yield f'\n{data["fecha"]} · Referendum, question {data["pregunta"]} · {data["resultado"]}'
    yield f'  yes {data["si"]}, no {data["no"]}'
    yield f'  {data["fuente"]}'


def figures(count):
    return ", ".join(
        f"{field.replace('_', ' ')} {total}"
        for field, total in count.items()
        if field not in ("alcance", "fuente", "rige")
    )


def vote_report(key):
    record = votes.vote(key)
    yield f'\n{record["fecha"]} · {record["organo"]} · {record["etapa"]} · {record["resultado"]}'
    yield record["texto"]
    yield record["fuente"]
    for count in record.get("recuentos", ()):
        ruling = " · prevails over the incomplete list" if count.get("rige") else ""
        yield f'  {count["alcance"]} · {figures(count)}{ruling}'
        yield f'  {count["fuente"]}'

    if "nominal" in record:
        yield from list_of_names(key, record["nominal"])
    if "constancias" in record:
        yield from statements(record["constancias"])
    if "brecha" in record:
        yield f'  Gap · {record["brecha"]}'


def list_of_names(key, nominal):
    yield f'  Transcribed list of names · votaciones/{key}.csv · {figures(nominal["recuento"])}'
    yield f'  List of names in PDF · {nominal["fuente"]}'
    for field, label in (("diferencia", "Difference"), ("nota", "Note")):
        if field in nominal:
            yield f"  {label} · {nominal[field]}"


def statements(data):
    for direction in votes.DIRECTIONS:
        if direction in data:
            yield f'  Statements {votes.LABELS[direction]} · {", ".join(data[direction])}'
    yield f'  {data["fuente"]}'


def vote_rows():
    for key, record in votes.catalog().items():
        names = "list of names" if "nominal" in record else "no list of names"
        yield key, record["fecha"], record["organo"], record["etapa"], record["resultado"], names


def votes_of(legislator):
    for key, record, name, direction, origin in votes.votes_of(legislator):
        yield key, record["fecha"], record["etapa"], name, direction, origin
    for law, step, name, direction in vote_sheets.votes_of(legislator):
        yield law, step["fecha"], step["estado"], name, direction, "vote sheet"


def vote(key):
    yield from vote_report(key)
    if "nominal" in votes.vote(key):
        yield ""
        for name, direction in votes.name_list(key):
            yield f"{name}\t{direction}"


def bill_rows(query, state, kind, period):
    for key, chamber, row in bills.search(query, state, kind, period):
        filed = row["presentacion"] or row["fecha_impresa"]
        url = bills.row_link(key, chamber, row)
        yield row["proyecto"], filed, row["estado"], row["titulo"], url, row.get("autores", "")


def bill_record_rows():
    for key, record in bills.bill_records().items():
        yield key, record["resultado_fecha"], record["resultado"], record["titulo"]


def bill(key):
    record = bills.bill_record(key)
    yield record["titulo"]
    yield f'Filed · {record["presentacion"] or "no date found"}'
    yield f'Outcome · {record["resultado_fecha"] or "no date found"} · {record["resultado"]}'
    yield record["fuente"]
    for vote in record.get("votaciones", ()):
        yield from vote_report(vote)
    for gap in record.get("brechas", ()):
        yield f"Gap · {gap}"


def bill_file(law):
    record = bill_files.bill_file(law)
    yield from bills_of_file(law, record)

    for key, units in bill_files.units(law):
        yield f'{key} · {", ".join(units)}'
    for _, detail, resolution, *_ in discrepancy_rows(law):
        yield f"Discrepancy · {detail} {resolution}"
    yield ""
    for step in record["seguimientos"]:
        yield "\t".join(step_fields(step))


def bills_of_file(law, record):
    if "proyecto" not in record:
        yield f"{law} · no identified bill"
        yield f'Gap · {record["brecha"]["detalle"]}'
        for source in record["brecha"]["fuentes"]:
            yield f"Source · {source}"
        return

    yield f'{law} · bill {record["proyecto"]} · {bill_files.link(law)}'
    if record["acumulados"]:
        yield f'Joined bills · {", ".join(record["acumulados"])}'
    if revision := record.get("revision"):
        chamber = bills.CHAMBERS[bills.chamber_of(revision)]
        yield f"Revising chamber · {chamber} · {revision} · {bills.link(bills.period_of(revision), revision)}"


def step_fields(step):
    yield step["fecha"]
    if "camara" in step:
        yield bills.CHAMBERS[step["camara"]]
    yield step["estado"]
    yield step["detalle"]
    if "fuente" in step:
        yield step["fuente"]
    if vote_sheets.has_list(step):
        yield f"votaciones/leyes/{vote_sheets.path_of(step).name}"
    if "sin_lista" in step:
        yield f'No list of names: {step["sin_lista"]}'


def discrepancy_rows(unit):
    for entry in matching.registered():
        if unit in (None, entry["unidad"]):
            yield entry["unidad"], entry["detalle"], entry["resolucion"], *entry.get("fuentes", ())
