"""The publications that the comparison of a law needs: its own and that of each act that gave it text."""

import re

from laws import compilation, sources
from laws.corpus import ROOT

KINDS = {"ley": "ley", "dleg": "decreto-legislativo", "dl": "decreto-ley", "ds": "decreto-supremo"}
NUMBER = re.compile(r"-(?:(ley|dl|dleg)-(\d+)|(ds)-(\d+-\d+-[a-z]+))\Z")
# Laws earlier than the numbering of laws: their key is also that of their publication.
WITHOUT_NUMBER = ("pe-codigo-comercio-1902",)
OFFICIAL = ("elperuano", "congreso", "tc")
# Publishers that printed a law whose official publication is not open to read.
PRIVATE = ("sweet-maxwell",)


def own_act(key):
    """The act that published the law: `pe-ley-canon-ley-27506` came out as `ley-27506`.
    A single ordered text comes out with the supreme decree that approves it."""
    if key in WITHOUT_NUMBER:
        return key
    found = NUMBER.search(key)
    if not found:
        raise ValueError(f"the key does not end in ley-N, dl-N, dleg-N or ds-N-YEAR-SECTOR: {key}")
    kind, number = filter(None, found.groups())
    return f"{KINDS[kind]}-{number}"


def paragraphs_by_act(key):
    """The paragraphs that each act gave, with the act of the law itself first."""
    own, given = own_act(key), {own_act(key): []}
    for unit in compilation.reading(key).units:
        for paragraph in unit.paragraphs:
            if paragraph.act:
                given.setdefault(own if paragraph.act == key else paragraph.act, []).append(paragraph.text)
    return {act: given[act] for act in (own, *sorted(given.keys() - {own}))}


def dates(key):
    """The day on which each act was published, as the capture of the law cites it."""
    capture = compilation.instrument(key)["capturas"][0]["id"]
    cited = {
        change.act.id: change.act.publication.isoformat()
        for change in compilation.reading(key).changes
        if change.act and change.act.publication
    }
    return cited | {own_act(key): sources.source(capture)["publicacion"]}


def archived(act):
    """The key of the archived source of the act. A ruling is archived by its number: `exp-00005-2013`.
    Its clarification adds `-aclaracion`."""
    ruling = re.match(r"expediente-(\d+)-(\d{4}).*?(-aclaracion)?$", act)
    name = f"exp-{ruling[1]:0>5}-{ruling[2]}{ruling[3] or ''}" if ruling else act
    for publisher in (*OFFICIAL, *PRIVATE):
        if (ROOT / "fuentes" / publisher / f"{name}.json").exists():
            return f"{publisher}-{name}"
    return declared_source(act)


def declared_source(act):
    """An act that the gazette does not publish apart, such as the end of a temporary decree, is read in its declared source."""
    address = compilation.acts().get(act, {}).get("fuente")
    return next((key for key, record in sources.index().items() if record["url"] == address), None)
