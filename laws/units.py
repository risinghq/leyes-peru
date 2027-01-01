"""The units of a law, their dated paragraphs and the versions that the dates give."""

from dataclasses import dataclass, field, replace

from laws.acts import Act

# States of an annotation that the reader could not simply apply.
TO_REVIEW = "por revisar"
UNDATED = "sin fecha"
AWAITING_REGULATION = "por reglamentar"
NO_EFFECT = "sin efecto"


@dataclass
class Paragraph:
    text: str
    start: str
    act: str
    end: str | None = None
    end_act: str | None = None
    marks: tuple = ()
    quotation: int = 0
    is_title: bool = False
    line: str = ""
    inside_item: bool = False
    opens_quotation: bool = False
    notice: str = ""


@dataclass
class Unit:
    id: str
    kind: str
    line: str
    path: tuple = ()
    section: str | None = None
    heading: str = ""
    title: str = ""
    paragraphs: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    last_full_act: Act | None = None
    pending_addition: str | None = None
    interpretations: list = field(default_factory=list)


@dataclass(frozen=True)
class Interpretation:
    """The reading that a ruling imposes on a paragraph without changing its text."""

    paragraph: Paragraph
    start: str
    text: str


@dataclass(frozen=True)
class Note:
    line: str
    text: str
    act: str | None


@dataclass(frozen=True)
class Issue:
    unit: str
    line: str
    reason: str
    annotation: str
    state: str = TO_REVIEW


@dataclass(frozen=True)
class Change:
    unit: str
    line: str
    verb: str
    act: Act
    annotation: str = ""


@dataclass
class Law:
    units: list
    issues: list
    annotations: int
    changes: list

    @property
    def to_review(self):
        return [issue for issue in self.issues if issue.state == TO_REVIEW]


def defer(unit, key, clause):
    found = [p for p in unit.paragraphs if p.act == key and p.text.startswith(clause["parrafo"])]
    if len(found) != 1 or found[0].end and found[0].end <= clause["desde"]:
        raise ValueError(f"the clause of {key} does not point to a single paragraph in force: {unit.id}")
    found[0].start = clause["desde"]


def date_repeal(unit, key, clause):
    found = [p for p in unit.paragraphs if p.end_act == key and p.text.startswith(clause["derogado"])]
    if len(found) != 1 or found[0].start >= clause["desde"]:
        raise ValueError(f"the clause of {key} does not point to a single repealed paragraph: {unit.id}")
    found[0].end = clause["desde"]


def strike_phrases(unit, before, phrases, ruling, notice=""):
    """Remove from the paragraph the phrases that a ruling declared unconstitutional."""
    text = before.text
    for phrase in phrases:
        if text.count(phrase) != 1:
            raise ValueError(f"the phrase does not appear exactly once: {unit.id}, {phrase}")
        text = text.replace(phrase, "")

    after = replace(before, text=text, start=ruling.start, act=ruling.id, notice=notice)
    before.end, before.end_act = ruling.start, ruling.id
    unit.paragraphs.insert(unit.paragraphs.index(before) + 1, after)


def readings_on(unit, day):
    """Notices of the paragraphs in force that day on how a ruling orders them to be read."""
    current = paragraphs_on(unit, day)
    own = [paragraph.notice for paragraph in current if paragraph.notice]
    imposed = [
        f"Binding interpretation since {reading.start}: «{reading.text}»"
        for reading in unit.interpretations
        if reading.start <= day and any(paragraph is reading.paragraph for paragraph in current)
    ]
    return list(dict.fromkeys(own + imposed))


def paragraphs_on(unit, day):
    return [p for p in unit.paragraphs if p.start <= day and (p.end is None or p.end > day)]


def never_in_force(unit):
    """The published text that another act changed before it took effect, as a version that the history leaves out."""
    paragraphs = [p for p in unit.paragraphs if p.end and p.end <= p.start]
    if not paragraphs:
        return []
    text = "\n\n".join(p.text for p in paragraphs if not p.is_title)
    title = next((p.text for p in paragraphs if p.is_title), unit.title)
    return [{"desde": paragraphs[0].start, "actos": [paragraphs[0].act], "sumilla": title, "texto": text}]


def versions(unit):
    days = sorted({p.start for p in unit.paragraphs} | {p.end for p in unit.paragraphs if p.end})
    result = []
    for day in days:
        current = paragraphs_on(unit, day)
        acts = sorted({p.act for p in unit.paragraphs if p.start == day} | {p.end_act for p in unit.paragraphs if p.end == day})
        text = "\n\n".join(p.text for p in current if not p.is_title)
        title = next((p.text for p in current if p.is_title), unit.title)
        if result and (result[-1]["texto"], result[-1]["sumilla"]) == (text, title):
            continue
        result.append({"desde": day, "actos": acts, "sumilla": title, "texto": text})
    return result
