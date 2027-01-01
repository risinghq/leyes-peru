"""Comparison of each law with its reference edition, and the decision on each difference."""

import re
from datetime import date
from functools import cache

from laws import compilation, formulas, law_folder, sources, units, wording
from laws.columns import as_rows
from laws.corpus import ROOT, records, require_https
from laws.printing import RunningText, uncovered_stretches

COMPILATIONS = "ediciones/fundacionales"
IDENTIFIER = re.compile(r"[a-z0-9-]+")
FIELDS = ("unidad", "clase", "detalle", "parrafo")
UNDECIDED = "por decidir"
ONLY_IN_REFERENCE = "referencia"
FOREIGN = "ajeno a la ley"
# The classes of difference. The value says whether the decision requires a source.
# A misprint of the capture that the publication disproves is not decided here:
# once `correcciones.json` corrects it, the difference disappears.
CLASSES = {
    FOREIGN: False,
    "errata de la publicación": True,
    "errata de la referencia": False,
    "errata sin publicación": False,
    "extracción": False,
    "variante": False,
    "otra versión": True,
    "fondo": True,
}


def compiled_laws():
    return records(COMPILATIONS)


def compiled_law(key):
    if key not in compiled_laws():
        raise ValueError(f"law outside the coverage: {key}")
    return compiled_laws()[key]


def compiled_text(key):
    compiled_law(key)
    return (ROOT / COMPILATIONS / f"{key}.txt").read_text(encoding="utf-8")


def without_running_heads(printed, patterns):
    for pattern in patterns:
        printed = re.sub(pattern, "", printed, flags=re.MULTILINE)
    return printed


def has_reference(key):
    return "contraste" in compilation.instrument(key)


def printings(key):
    """The reference texts, with that of the law itself first.

    They are a single edition, or the publication of the law and those of the acts that gave it text.
    """
    reference = compilation.instrument(key)["contraste"]
    if "compilacion" in reference:
        tables = [sources.text(reference["cuadros"])] if "cuadros" in reference else []
        texts = ["\n\n".join([compiled_text(reference["compilacion"]), *tables])]
    else:
        texts = map(sources.text, reference.get("publicaciones") or [reference["fuente"]])
    texts = [without_running_heads(text, reference.get("cabeceras", ())) for text in texts]
    if "columna" in reference:
        texts = [as_rows(text, reference["columna"]) for text in texts]
    return texts


def acts_without_publication(key):
    """The acts whose publication was sought and not found, with what was sought. Their text is SPIJ's and is not compared."""
    return compilation.instrument(key).get("contraste", {}).get("sin_publicacion", {})


def paragraphs_without_publication(key, unit):
    acts = acts_without_publication(key)
    return {paragraph.text for paragraph in unit.paragraphs if paragraph.act in acts}


def compared_versions(key, unit):
    """The version on the day of the edition. Publications do not have one day: they answer for every version."""
    reference = compilation.instrument(key)["contraste"]
    versions = units.versions(unit)
    if "publicaciones" in reference:
        return versions + units.never_in_force(unit)
    version = compilation.version_on(versions, reference["fecha"])
    return [version] if version else []


def compared_paragraphs(key, unit):
    versions = [version["texto"].split("\n\n") for version in compared_versions(key, unit) if version["texto"]]
    if len(versions) == 1:
        paragraphs = versions[0]
    else:
        paragraphs = list(dict.fromkeys(paragraph for paragraphs in versions for paragraph in paragraphs))

    unpublished = paragraphs_without_publication(key, unit)
    return [paragraph for paragraph in paragraphs if paragraph not in unpublished]


@cache
def agreement(key):
    printed = RunningText("\n\n".join(printings(key)))

    equal, different = 0, []
    for unit in compilation.reading(key).units:
        for paragraph in compared_paragraphs(key, unit):
            if printed.contains(paragraph):
                equal += 1
            else:
                different.append((unit.id, " ".join(paragraph.split())))
    return equal, different


def compared_pieces(key):
    """Each paragraph and title, and both joined, because the reference can print them on a single line.

    Of an annex also its heading, which the reference prints right after the signatures.
    """
    for unit in compilation.reading(key).units:
        for version in compared_versions(key, unit):
            title, paragraphs = version["sumilla"] or "", version["texto"].split("\n\n")
            yield from (title, *paragraphs, f"{title} {paragraphs[0]}")
            if unit.kind == "anexo":
                yield f"{unit.heading} {title}"


@cache
def missing(key):
    """What the edition, or the publication of the law, prints and no compared paragraph contains.

    The publication of another act is not checked in this direction, because it also changes other laws.
    """
    similar = [paragraph for _, paragraph in agreement(key)[1]]
    return [
        (ONLY_IN_REFERENCE, stretch) for stretch in uncovered_stretches(printings(key)[0], compared_pieces(key), similar)
    ]


def differences(key):
    return agreement(key)[1] + missing(key)


def check_decision(key, decision):
    place = f"{key}, {decision['unidad']}"
    if decision["clase"] not in CLASSES:
        raise ValueError(f"unknown class of difference in {place}: {decision['clase']}")
    if not decision["detalle"].strip():
        raise ValueError(f"decision without detail in {place}")
    if CLASSES[decision["clase"]] and not decision.get("fuentes"):
        raise ValueError(f"decision without a source in {place}")
    for source in decision.get("fuentes", ()):
        require_https(source)


def decided_by_rule(key, different):
    """The decision of each promulgation formula, by its place among the differences."""
    decision = {"clase": FOREIGN, "detalle": formulas.DETAIL}
    instrument = compilation.instrument(key)
    title = " ".join(wording.words(instrument["titulo"]))
    is_published = "publicaciones" in instrument["contraste"]
    preamble = formulas.preamble_of(" ".join(wording.words(printings(key)[0]))) if is_published else ""
    return {
        place: decision
        for place, (unit, stretch) in enumerate(different)
        if unit == ONLY_IN_REFERENCE and formulas.is_formula(stretch, title, preamble)
    }


def decide(key, different, decisions):
    """The decision of each difference.

    A decision on a paragraph matches a single difference, or those of a
    paragraph that the article repeats with the same text. If `empieza` is a
    whole paragraph, it wins over those that only begin the same. One on the
    reference can cover several, because the edition repeats its own notes.
    Deciding by hand what the rule already decides is an error:
    `tools.prune_decisions` removes that decision.
    """
    found = decided_by_rule(key, different)
    for decision in decisions:
        check_decision(key, decision)
        places = [
            place
            for place, (unit, paragraph) in enumerate(different)
            if unit == decision["unidad"] and paragraph.startswith(decision["empieza"])
        ]
        if decision["unidad"] != ONLY_IN_REFERENCE:
            exact = [place for place in places if different[place][1] == decision["empieza"]]
            places = exact or places
        texts = {different[place][1] for place in places}
        is_ambiguous = len(texts) > 1 and decision["unidad"] != ONLY_IN_REFERENCE
        if not places or is_ambiguous or found.keys() & set(places):
            raise ValueError(
                f"the decision does not match a single difference of {key}: {decision['unidad']} «{decision['empieza']}»"
            )
        found |= dict.fromkeys(places, decision)
    return [found.get(place) for place in range(len(different))]


def decisions(key):
    return decide(key, differences(key), law_folder.entries(key, "contraste"))


def undecided(key):
    return decisions(key).count(None)


def table(key):
    rows = ["\t".join(FIELDS)]
    for (unit, paragraph), decision in zip(differences(key), decisions(key)):
        kind, detail = (decision["clase"], decision["detalle"]) if decision else (UNDECIDED, "")
        rows.append("\t".join((unit, kind, detail, paragraph)))
    return "\n".join(rows) + "\n"


def check_compilations():
    archived = {path.stem for path in (ROOT / COMPILATIONS).glob("*.txt")}
    if archived != compiled_laws().keys():
        raise ValueError(f"compilations without their text or their data: {sorted(archived ^ compiled_laws().keys())}")
    for key, compiled in compiled_laws().items():
        if not IDENTIFIER.fullmatch(key):
            raise ValueError(f"invalid identifier of a law: {key}")
        require_https(compiled["source"]["url"])
        date.fromisoformat(compiled["source"]["text_cutoff_date"])
        body = compiled_text(key)
        if not body.strip() or "\ufffd" in body:
            raise ValueError(f"unreadable transcription: {key}")
        if sources.digest(body.encode("utf-8")) != compiled["sha256"]:
            raise ValueError(f"the transcription does not match its digest: {key}")
    return len(compiled_laws())
