"""Read a capture of SPIJ: each original text, followed by the annotations that changed it."""

import re
from dataclasses import dataclass, field, replace

from laws import acts as a
from laws import grammar as g
from laws.units import (
    AWAITING_REGULATION,
    NO_EFFECT,
    TO_REVIEW,
    UNDATED,
    Change,
    Interpretation,
    Issue,
    Law,
    Note,
    Paragraph,
    Unit,
    date_repeal,
    defer,
    paragraphs_on,
    strike_phrases,
    versions,
)

NO_DATE_YET = "sin-fechar"
ADDED_ARTICLE = re.compile(r"\d+-[A-ZÑ]")

# A title replaced as a whole removes the articles that the new text does not repeat.
REPLACED_BLOCK = "sustituido"
ANNOUNCED = "anunciado"
UNCONSTITUTIONAL = "inconstitucional"
# «Declarado inconstitucional por» is read like any other change, with the verb cut to its root.
STRIKES_DOWN = frozenset({UNCONSTITUTIONAL, "declarad"})

UNDELIMITED_RULING = "sentencia que declara inconstitucional un texto que la anotación no delimita"

STATE_OF_ACTION = {"undated": UNDATED, "awaiting-regulation": AWAITING_REGULATION, "no-effect": NO_EFFECT}


@dataclass
class Quotation:
    number: int
    act: a.Act | None
    scope: str = "unit"
    has_quotes: bool = True
    """False while the annotation announces the text and its quotes have not opened: the capture prints the title first."""


@dataclass(frozen=True)
class Awaited:
    act: a.Act
    scope: str
    mark: str
    annotation: str
    line: str
    replaces: bool
    announced: bool = True


@dataclass
class Addition:
    last_line: str
    act: a.Act
    units: list = field(default_factory=list)


class Reader:
    def __init__(self, base, base_act, commencements, sections=(), decisions=(), *, acts, edition=False, additions=None, starts=None, repeated=(), tables=(), quoted=(), without_final_stop=(), labels=(), annexes=None):
        self.base = base
        self.starts = starts or {}
        self.base_act = base_act
        self.commencements = commencements
        self.edition = edition
        self.acts = acts
        self.sections = {title: g.slug(title) for title in sections}

        self.decisions = {}
        for decision in decisions:
            self.decisions.setdefault((decision["unit"], decision["annotation"]), []).append(decision)

        self.additions = additions or {}
        self.addition = None
        self.repeated = frozenset(repeated)
        self.tables = frozenset(tables)
        self.without_final_stop = frozenset(without_final_stop)
        self.labels = frozenset(labels)
        self.quoted = frozenset(quoted)
        self.annexes = annexes or {}

        self.units = {}
        self.issues = []
        self.changes = []
        self.annotations = 0

        self.current = None
        self.quotations = []
        self.quotation_count = 0
        self.awaited = None
        self.announcement = None
        self.added_block = None
        self.announced_repeals = {}
        self.repealed_blocks = []
        self.set_aside = []

        self.path = {}
        self.section = None
        self.section_is_singular = False
        self.previous = None
        self.taken_title = None
        self.in_list = False
        self.reopened = False

    def read(self, lines):
        lines = list(lines)
        self.restorations = self.find_restorations(lines)
        self.restorations_read = set()

        for number, raw in lines:
            text = g.compact(raw)
            if not text or self.is_editorial(raw, text):
                continue
            self.read_line(number, text)

        self.flush_previous()
        self.review_open_block()
        self.close_unit(None)
        for repeal in self.repealed_blocks:
            self.close_path(*repeal)
        self.date_paragraphs()
        self.review_versions()
        self.review_publications()

        for unit, line, annotation in self.announced_repeals.values():
            self.issues.append(Issue(unit, line, "derogación anunciada en el encabezado sin su anotación final", annotation))

        if self.decisions:
            raise ValueError(f"review decisions without an annotation in the capture: {sorted(self.decisions)}")
        if self.addition:
            raise ValueError(f"addition without an end: {self.addition.last_line}")
        if unknown := set(self.starts) - set(self.units):
            raise ValueError(f"start dates of units that the law does not have: {sorted(unknown)}")
        return Law(list(self.units.values()), self.issues, self.annotations, self.changes)

    def review_open_block(self):
        """Without the closing quote, the rest of the law takes the date of the act that added the block."""
        for quotation in self.quotations:
            if quotation.scope == "block" and quotation.act is not None:
                self.issue(None, "bloque incorporado sin comillas de cierre", quotation.act.id)

    def find_restorations(self, lines):
        restorations = {}
        first_line = None
        for number, line in lines:
            text = g.compact(line)
            if g.article_number(text) or g.DIVISION.match(text):
                first_line = number if g.OPENING_QUOTE.match(text) else None
            note = g.ANNOTATION.match(text)
            if first_line is None or note is None:
                continue
            change = g.CHANGE.match(note[2])
            if change and change[1].lower() == "artículo" and change[3].lower() == "incorporad":
                act = a.read_act(note[2], self.commencements)
                if act and act.dated and act.id in self.acts:
                    restorations[first_line] = (number, act)
                first_line = None
        return restorations

    def review_publications(self):
        first_changes = {}
        for change in self.changes:
            first = first_changes.setdefault(change.act.id, change)
            if first.act.publication != change.act.publication:
                reason = "la misma norma figura con dos fechas de publicación"
                detail = f"{change.act.id}: {first.act.publication} en {first.line}, {change.act.publication} en {change.line}"
                self.issues.append(Issue(change.unit, change.line, reason, detail))

    def is_editorial(self, raw, text):
        if g.EDITORIAL_LABEL.match(text):
            self.in_list = True
            return True
        if self.in_list and self.continues_list(raw, text):
            return True
        self.in_list = False
        return False

    def continues_list(self, raw, text):
        if g.LIST_LINE.match(raw):
            return True
        return not g.starts_paragraph(text) and (g.LAW_REFERENCE.match(text) or g.continues_reference(text))

    def read_line(self, number, text):
        if number in self.additions:
            self.flush_previous()
            if self.addition:
                raise ValueError(f"overlapping additions: {number}")
            self.addition = self.additions[number]
        annotation = g.ANNOTATION.match(text)
        if annotation and not numbers_an_item(annotation[1], annotation[2]):
            self.flush_previous()
            if self.addition and number == self.addition.last_line:
                self.finish_addition(number, annotation[2])
                return
            self.read_annotation(number, annotation[1].replace(" ", ""), annotation[2])
            return

        if self.read_heading(number, text):
            return
        self.flush_previous()
        self.previous = (number, text)
        if self.awaited is not None or number in self.without_final_stop:
            self.flush_previous()

    def finish_addition(self, number, text):
        addition = self.addition
        self.addition = None
        self.annotations += 1
        for key in dict.fromkeys(addition.units):
            unit = self.units[key]
            unit.notes.append(Note(number, text, addition.act.id))
            self.changes.append(Change(key, number, "incorporad", addition.act))

    def flush_previous(self):
        if self.previous is not None:
            number, text = self.previous
            self.previous = None
            self.add(number, text)

    def take_title(self):
        self.taken_title = None
        if self.previous is None:
            return ""
        text = g.without_clarifications(self.previous[1])
        if self.division_lacks_name() or self.article_lacks_text() or not g.is_title(text):
            self.flush_previous()
            return ""
        self.taken_title, self.previous = self.previous, None
        if self.taken_title[0] in self.labels:
            self.taken_title = None
            return ""
        return text

    def division_lacks_name(self):
        return self.current is not None and self.current.kind == "division" and not self.live()

    def article_lacks_text(self):
        """After the title of an article without paragraphs comes its text, even if the publication leaves out the full stop."""
        return self.current is not None and self.current.kind in ("article", "disposition") and not self.current.paragraphs

    def read_heading(self, number, text):
        without_marks, _ = g.split_marks(g.without_correction_notice(text))
        if number in self.annexes:
            self.flush_previous()
            self.path, self.section = {}, None
            self.open(self.annexes[number], "annex", number, g.split_quotes(without_marks)[0], quoted=g.OPENING_QUOTE.match(text))
            return True
        if self.current is not None and self.current.kind == "annex":
            return self.replace_annex(number, without_marks) or self.title_annex(without_marks)
        if without_marks in self.sections and self.awaited is None:
            self.flush_previous()
            self.section = None
            self.open(self.sections[without_marks], "section", number, without_marks)
            return True
        if number in self.quoted:
            return False

        dispositions = g.DISPOSITIONS_HEADING.match(without_marks)
        names_division = self.previous is None and self.division_lacks_name()
        if dispositions and self.awaited is None and not names_division:
            self.flush_previous()
            self.start_section(dispositions)
            self.current = None
            return True

        division = g.DIVISION.match(without_marks) or g.LOOSE_DIVISION.match(without_marks)
        if division and self.awaited is not None and self.awaited.scope == "block" and g.OPENING_QUOTE.match(text):
            self.replace_block(division)
        if division and self.awaited is None:
            self.flush_previous()
            self.open_division(number, text, division)
            _, opens, closes = g.split_quotes(without_marks)
            if opens and closes and self.quotations:
                # The act rewrites only the heading. The articles that follow keep their origin.
                self.quotations.pop()
            return True

        article = g.article_number(text)
        if article:
            self.read_article(number, text, article)
            return True

        named = g.NAMED_DISPOSITION.match(without_marks)
        if named and not self.labels_another_law(named[2]):
            self.read_named_disposition(number, text, named)
            return True

        if self.section is None and self.awaited is None and g.DISPOSITION.match(text):
            self.start_division_section()
        disposition = g.DISPOSITION.match(text) if self.section else None
        if disposition and self.awaited is None:
            title = self.take_title()
            key = f"{self.section}-{g.slug(disposition[1])}"
            if number in self.repeated:
                key += "-repetido"
            self.open(key, "disposition", number, disposition[0].strip(' "“'), title, g.OPENING_QUOTE.match(text))
            self.add_rest(number, text, disposition.end())
            return True
        if disposition and self.replaces_disposition(disposition[1]):
            self.add(number, text[: disposition.start(1)] + text[disposition.end():])
            self.recognize_title()
            return True
        return False

    def replace_annex(self, number, text):
        """The new text of an annex repeats its heading, which is not part of the text."""
        heading, opens, _ = g.split_quotes(text)
        if self.awaited is None or not opens or g.slug(heading) != g.slug(self.current.heading):
            return False
        self.add(number, text[: text.index(heading)])
        return True

    def title_annex(self, text):
        """An annex has only a title and paragraphs. Its chapters and items are not units of the law."""
        not_started = self.previous is None and not self.current.paragraphs and not self.current.title
        if not not_started or self.awaited is not None or not g.is_title(text):
            return False
        self.current.title = text
        return True

    def replaces_disposition(self, ordinal):
        """The new text of a disposition repeats its ordinal, which is not part of the text."""
        return self.awaited is not None and self.current is not None and self.current.id.endswith(f"-{g.slug(ordinal)}")

    def start_section(self, dispositions):
        name = g.slug(dispositions[1])
        self.section = name.replace("disposiciones-", "").replace("disposicion-", "")
        self.section_is_singular = not name.startswith("disposiciones-")
        self.path = {}

    def start_division_section(self):
        """«CAPÍTULO VII, DISPOSICIONES TRANSITORIAS» can hold articles. Only its first disposition opens the section."""
        if self.previous is not None:
            name = self.previous[1]
        elif self.current is not None and self.current.kind == "division" and self.live():
            name = self.live()[-1].text
        else:
            return
        dispositions = g.DISPOSITIONS_HEADING.match(name)
        if dispositions:
            self.flush_previous()
            self.start_section(dispositions)

    def labels_another_law(self, kind):
        """The amending dispositions copy labels of other laws, except those that say «Disposición Modificatoria»."""
        return "modificatorias" in (self.section or "") and "modificatoria" not in kind.lower()

    def read_named_disposition(self, number, text, named):
        ordinal = g.slug(named[1])
        if self.replaces_disposition(ordinal):
            self.add(number, text[: named.start(1)] + text[named.end():])
            return

        title = self.take_title()
        self.section = "-".join(g.DISPOSITION_PLURALS.get(kind, kind) for kind in named[2].lower().split())
        self.open(f"{self.section}-{ordinal}", "disposition", number, named[1], title, g.OPENING_QUOTE.match(text))
        self.add_rest(number, text, named.end())

    def open_single_disposition(self, number):
        """«DISPOSICIÓN FINAL» names the section and also its only unit, when the unit has no number."""
        key = self.section
        self.section = key.removesuffix("-unica")
        self.open(key, "disposition", number, "Única")

    def open_unnumbered_dispositions(self, number):
        """Under «DISPOSICIONES FINALES», loose paragraphs or ones with Arabic numerals make a single unit."""
        self.open(self.section, "disposition", number, "")

    def replace_block(self, division):
        awaited, self.awaited = self.awaited, None
        self.close_block(division, awaited.line, awaited.act)
        self.open_quotation(awaited.act, "block")

    def close_block(self, division, line, act, verb=REPLACED_BLOCK):
        self.close_path(tuple(self.division_path(division).items()), line, act, verb)

    def close_path(self, path, line, act, verb, spared=()):
        self.announced_repeals.pop(path, None)
        for unit in self.units.values():
            if unit.path[: len(path)] != path or unit.id in spared:
                continue
            applicable = self.act_for_unit(act, unit.id)
            replaced = [p for p in unit.paragraphs if p.end is None and p.start <= applicable.start]
            for paragraph in replaced:
                paragraph.end, paragraph.end_act = applicable.start, applicable.id
            if replaced:
                self.changes.append(Change(unit.id, line, verb, applicable))

    def act_for_unit(self, act, unit):
        """The act with the date that its law sets for that unit alone, if it sets one."""
        commencement = self.acts.get(act.id, {}).get("commencement", {})
        for clause in (commencement, *commencement.get("separate_starts", ())):
            if unit in clause.get("units", ()) and not clause.keys() & {"paragraph", "repealed"}:
                return replace(act, start=clause["start"], dated=True)
        return act

    def date_paragraphs(self):
        """Date the paragraphs that their act brings into force or repeals on another day than the rest of the article."""
        for unit in self.units.values():
            for key in {act for paragraph in unit.paragraphs for act in (paragraph.act, paragraph.end_act)}:
                for clause in self.acts.get(key, {}).get("commencement", {}).get("separate_starts", ()):
                    if unit.id not in clause.get("units", ()):
                        continue
                    if "paragraph" in clause:
                        defer(unit, key, clause)
                    if "repealed" in clause:
                        date_repeal(unit, key, clause)

    def division_kind(self, division):
        return g.slug(division[1]).replace("sub-capitulo", "subcapitulo")

    def division_path(self, division):
        kind = self.division_kind(division)
        parents = list(self.path)
        # The preliminary title comes before the first section. It does not contain it.
        after_preliminary = kind == "seccion" and self.path.get("titulo") == "preliminar"
        if kind == "libro" or after_preliminary:
            parents = []
        elif kind in parents:
            parents = parents[: parents.index(kind)]
        return {parent: self.path[parent] for parent in parents} | {kind: g.slug(division[2])}

    def open_division(self, number, text, division):
        self.added_block = None
        self.path = self.division_path(division)
        if number in self.repeated:
            self.path[self.division_kind(division)] += "-repetido"
        self.section = None
        key = "-".join(f"{k}-{v}" for k, v in self.path.items())
        self.open(key, "division", number, f"{division[1]} {division[2]}", quoted=g.OPENING_QUOTE.match(text))
        if division[3]:
            self.add(number, division[3] + text[len(g.split_marks(text)[0]):])

    def read_article(self, number, text, article):
        title = self.take_title()
        body_start = g.ARTICLE.match(text).end()
        key = self.article_key(article)
        if number in self.repeated:
            key += "-repetido"

        same = self.current is not None and self.current.id == key
        quoted = g.OPENING_QUOTE.match(text) or g.OPENING_QUOTE.match(title)
        if same and self.awaited is None and self.announcement and quoted and not self.quotations:
            self.fulfil_announcement("unit")

        if same and self.awaited is not None:
            if quoted and self.awaited.scope == "phrase":
                self.awaited = replace(self.awaited, scope="paragraph")
            self.add(number, text, body_start)
            self.recognize_title()
            return
        if same and self.quotations:
            self.recognize_title()
            self.add(number, text, body_start)
            return

        restoration = self.restorations.get(number) if same and not self.live() else None
        if restoration:
            act = self.act_for_unit(restoration[1], key)
        else:
            act = self.renumber_single_article(key) if quoted else None
        self.open(key, "article", number, f"{g.article_word(text)} {article}", title, quoted, act)
        if restoration:
            self.restorations_read.add(restoration[0])
        self.add_rest(number, text, body_start)

    def renumber_single_article(self, key):
        """The act that adds articles to a law of a single article publishes that text as article 1."""
        if key != "1" or self.current is None or self.current.id != "unico":
            return None
        if self.awaited is None or self.awaited.scope != "unit":
            return None
        awaited, self.awaited = self.awaited, None
        self.close(awaited, None)
        return awaited.act

    def recognize_title(self):
        last = self.current.paragraphs[-1]
        if self.quotations and last.quotation == self.quotations[-1].number and self.is_unit_title(last.text):
            last.text = last.text.removesuffix("-").rstrip(" .")
            last.is_title = True

    def is_unit_title(self, text):
        return g.is_title(text, maximum=300 if self.current.kind == "article" else 220)

    def article_key(self, article):
        article = article.translate(g.WITHOUT_ACCENTS)
        if self.section:
            return f"{self.section}-articulo-{article}"
        if article.isalpha() and self.path.get("titulo") == "preliminar":
            return f"TP-{article}"
        return article

    def add_rest(self, number, text, body_start):
        rest = text[body_start:]
        without_marks, marks = g.split_marks(g.without_clarifications(rest))
        if not without_marks or marks or number in self.without_final_stop or not self.is_unit_title(without_marks):
            if rest:
                self.add(number, rest)
            return

        title = g.BEFORE_TITLE.sub("", g.split_quotes(without_marks)[0]).removesuffix("-").rstrip(" .")
        if self.current.title:
            self.review_taken_title()
            start, act = self.origin()
            quotation = self.quotations[-1].number if self.quotations else 0
            self.current.paragraphs.append(Paragraph(title, start, act, quotation=quotation, is_title=True, line=number))
        else:
            self.current.title = title

    def review_taken_title(self):
        """The article has its title on its own line, so the line above names a section or is text of the previous article."""
        if self.taken_title is None:
            return
        number, text = self.taken_title
        if number not in self.labels and not g.SECTION_LABEL.match(text):
            self.issue(number, "línea sin punto final antes de un artículo que ya trae su título", text)

    def open(self, key, kind, line, heading, title="", quoted=None, act=None):
        self.close_unit(line)
        self.forget_announcement(key)
        path = tuple(self.path.items())
        if key in self.units:
            self.reopen(self.units[key], line, title, path)
        else:
            self.current = Unit(key, kind, line, path, self.section, heading, g.split_quotes(title)[0])
            self.units[key] = self.current
        if self.addition:
            self.addition.units.append(key)
        if quoted:
            self.open_quotation(act)
        if act and title:
            paragraph = self.current.paragraphs[-1]
            paragraph.start, paragraph.act = act.start, act.id

    def reopen(self, unit, line, title, path):
        self.current = unit
        self.reopened = True
        unit.path = path
        if self.live() and self.origin()[1] != NO_DATE_YET:
            self.issue(line, "texto repetido sin cambio que lo explique", unit.heading)
        if title:
            text, _, _ = g.split_quotes(title)
            start, act = self.origin()
            self.current.paragraphs.append(Paragraph(text, start, act, is_title=True, line=line))

    def close_unit(self, line):
        if self.awaited is not None:
            self.issue(self.awaited.line, "la captura anuncia un texto que no contiene", self.awaited.annotation)
            self.awaited = None
        while self.quotations and self.quotations[-1].scope != "block":
            quotation = self.quotations.pop()
            if quotation.act is not None and quotation.scope != "unit":
                self.issue(line, "comillas sin cierre en el texto incorporado", quotation.act.id)
        if self.set_aside:
            self.put_back()
        self.discard_undated(line)
        self.review_origin()

    def fulfil_announcement(self, scope):
        """The announced text arrived. Until now the annotation was a note, because it names no known change."""
        announcement, self.announcement = self.announcement, None
        self.awaited = replace(announcement, scope=scope)
        self.changes.append(Change(self.current.id, announcement.line, ANNOUNCED, announcement.act, announcement.annotation))

    def forget_announcement(self, key):
        """An announced text that was not recognized belongs to its article. It cannot pass to the next one."""
        if self.current is not None and self.current.id != key:
            self.announcement = None

    def review_origin(self):
        if self.edition or self.current is None or not ADDED_ARTICLE.match(self.current.id):
            return
        if any(p.act == self.base_act for p in self.current.paragraphs):
            self.issue(self.current.line, "artículo con letra sin norma que lo incorpore", self.current.heading)

    def review_versions(self):
        for unit in self.units.values():
            for version in versions(unit):
                reason = self.inconsistency(unit, version)
                if reason:
                    detail = f"{unit.heading}, texto vigente desde {version['start']}"
                    self.issues.append(Issue(unit.id, unit.line, reason, detail))
                    break

    def inconsistency(self, unit, version):
        paragraphs = [p for p in paragraphs_on(unit, version["start"]) if not p.is_title and not g.CREDIT.match(p.text)]
        if unit.line not in self.tables:
            if self.repeats_paragraph(paragraphs):
                return "versión con un párrafo repetido"
            if self.repeats_item([p.text for p in paragraphs if not p.inside_item]):
                return "versión con un numeral repetido"
        if not paragraphs and any(p.start > version["start"] for p in unit.paragraphs) and not self.has_recorded_repeal(unit, version):
            return "intervalo sin texto vigente"
        return None

    @staticmethod
    def repeats_item(texts):
        """Inside item 1, a paragraph that ends in a colon opens another list. Its «1.» does not repeat the first."""
        previous, opens_list = None, False
        for text in texts:
            label = g.label(text) or ""
            if not label.isdigit():
                opens_list = text.endswith(":")
                continue

            if label == previous and not (label == "1" and opens_list):
                return True
            previous, opens_list = label, False
        return False

    def repeats_paragraph(self, paragraphs):
        """A law can repeat an item in two lists, or a paragraph under two items.

        It cannot repeat a paragraph inside the same item. When the copies come
        from different acts, the earlier one was never closed. Dots stand for
        what a quotation leaves out, and they do repeat.
        """
        seen, acts = set(), {}
        opening, item = ("", ""), ""
        for paragraph in paragraphs:
            text = paragraph.text
            if g.OMITTED_PARAGRAPH.fullmatch(text):
                continue

            labelled = g.label(text) is not None
            copy = text, paragraph.quotation if paragraph.inside_item else 0, opening if labelled else item
            act = acts.setdefault(copy[:2], paragraph.act)
            if copy in seen or not labelled and act != paragraph.act:
                return True

            seen.add(copy)
            if text.endswith(":"):
                opening = text, item
            if labelled:
                item = text
        return False

    def has_recorded_repeal(self, unit, version):
        return any(
            change.unit == unit.id and change.act.start == version["start"]
            and (change.verb in {REPLACED_BLOCK, *STRIKES_DOWN} or self.repeals(change) or self.is_restored(change))
            for change in self.changes
        )

    def is_restored(self, repeal):
        """A later law adds the article again, so the interval without text is real."""
        return repeal.verb == "derogad" and any(
            change.unit == repeal.unit and change.line in self.restorations_read for change in self.changes
        )

    def repeals(self, change):
        return change.verb == "derogad" and self.acts.get(change.act.id, {}).get("kind") == "repeal"

    def discard_undated(self, line):
        if self.current is None:
            self.reopened = False
            return
        loose = [p for p in self.current.paragraphs if p.act == NO_DATE_YET]
        if loose:
            self.current.paragraphs = [p for p in self.current.paragraphs if p.act != NO_DATE_YET]
            self.issue(loose[0].line, "texto repetido sin norma que lo incorpore", loose[0].text)
        self.reopened = False

    def open_quotation(self, act, scope="unit", has_quotes=True):
        self.quotation_count += 1
        self.quotations.append(Quotation(self.quotation_count, act, scope, has_quotes))

    def open_quotes(self, text, closes):
        """Quotes open the quotation that was waiting for them, or a text quoted inside another.

        A paragraph that only begins with a term in quotes does not quote anything.
        """
        if self.quotations and not self.quotations[-1].has_quotes:
            self.quotations[-1].has_quotes = True
        elif not self.quotations or closes or len(g.QUOTES.findall(text)) % 2:
            self.open_quotation(None)

    def issue(self, line, reason, annotation, state=TO_REVIEW):
        unit = self.current.id if self.current else "heading"
        self.issues.append(Issue(unit, line, reason, annotation[:500], state))

    def origin(self):
        for quotation in reversed(self.quotations):
            if quotation.act is not None:
                act = self.act_for_unit(quotation.act, self.current.id) if quotation.scope == "block" else quotation.act
                return act.start, act.id
        if self.addition and (self.reopened or self.current.last_full_act is None):
            act = self.addition.act
            return act.start, act.id
        start = self.starts.get(self.current.id, self.base)
        if self.reopened:
            return start, NO_DATE_YET
        if self.current.last_full_act is not None:
            return self.current.last_full_act.start, self.current.last_full_act.id
        return start, self.base_act

    def add(self, number, raw, body_start=0):
        if self.current is None and self.section:
            if self.section_is_singular:
                self.open_single_disposition(number)
            else:
                self.open_unnumbered_dispositions(number)
        if self.current is None:
            self.issue(number, "texto fuera de toda unidad", raw)
            return
        text, marks = g.split_marks(self.separate_correction_notice(number, raw))
        body, opens, closes = g.split_quotes(g.INLINE_MARK.sub("", text))
        if body_start:
            body = g.ARTICLE.sub("", body)

        if self.announcement and self.awaited is None and opens and not self.quotations and g.label(body):
            self.fulfil_announcement("label")
        inside_item = bool(self.quotations and self.quotations[-1].scope == "quoted-item")
        if self.awaited is not None:
            body = self.start_replacement(body, opens)
        elif self.current.kind == "disposition" and g.ITEM_WITH_QUOTATION.match(text):
            self.open_quotation(None, "quoted-item")
        elif opens:
            self.open_quotes(text, closes)

        if body:
            if self.quotations and self.quotations[-1].scope == "awaiting-commencement":
                if closes:
                    self.quotations.pop()
                return
            start, act = self.origin()
            quotation = self.quotations[-1].number if self.quotations else 0
            scope = self.quotations[-1].scope if self.quotations else None
            is_title = scope in {"title", "title-and-paragraph"}
            if is_title:
                body = body.removesuffix("-").rstrip(" .")
            if scope == "title":
                closes = True
            elif scope == "title-and-paragraph":
                self.quotations[-1].scope = "paragraph"
            self.current.paragraphs.append(
                Paragraph(body, start, act, marks=marks, quotation=quotation, line=number,
                          is_title=is_title, inside_item=inside_item, opens_quotation=bool(opens))
            )
        elif marks and self.current.paragraphs:
            self.current.paragraphs[-1].marks += marks
        if closes and self.quotations:
            self.quotations.pop()
            self.put_back()

    def separate_correction_notice(self, number, text):
        text = g.JOINED_NOTE_END.sub(" ", g.LINK_PLACEHOLDER.sub("", text))
        found = g.correction_notice(text)
        if found:
            self.current.notes.append(Note(number, found[1], None))
        return g.without_clarifications(text)

    def start_replacement(self, body, opens):
        awaited, self.awaited = self.awaited, None
        if not awaited.announced and not opens:
            self.issue(awaited.line, "modificación sin el texto nuevo", awaited.annotation)
            return body
        if awaited.scope == "awaiting-commencement":
            self.open_quotation(awaited.act, awaited.scope)
            return body

        if not awaited.replaces and self.repeats_live_item(body):
            awaited = replace(awaited, scope="label", replaces=True)
        if awaited.scope == "phrase" and self.rewrites_paragraph(awaited, body):
            awaited = replace(awaited, scope="paragraph")

        if awaited.replaces:
            self.close(awaited, g.label(body), body)
            if awaited.scope == "unit":
                self.current.last_full_act = awaited.act

        if awaited.scope == "block":
            self.open_quotation(awaited.act, "block", has_quotes=opens)
            return body
        self.open_quotation(awaited.act, awaited.scope, has_quotes=opens)
        division = g.DIVISION.match(body.upper()) if self.current.kind == "division" else None
        return g.compact(body[division.start(3):]) if division else body

    def repeats_live_item(self, body):
        label = g.label(body)
        first_words = body.split()[:5]
        return label is not None and any(p.text.split()[:5] == first_words for p in self.live())

    def rewrites_paragraph(self, awaited, body):
        """A «phrase» can be the whole paragraph: the new text begins the same way and has no dots."""
        live = self.live()
        if not live or awaited.mark not in live[-1].marks or g.OMISSION.search(body):
            return False
        if g.DEFINITION.match(awaited.annotation):
            return g.words(body)[:3] == g.words(live[-1].text)[:3]
        return body.split()[:5] == live[-1].text.split()[:5]

    def read_annotation(self, number, mark, text):
        self.annotations += 1
        text = g.compact(g.CLARIFICATION_IN_ANNOTATION.sub(" ", text))
        act = self.with_own_start(a.read_act(text, self.commencements))
        ruling = g.UNCONSTITUTIONAL.search(text)
        change = g.CHANGE.match(self.with_leading_unit(text))
        is_delimited = self.current is not None and (self.current.id, text) in self.decisions

        if g.CURRENT_BLOCK.match(text) and act:
            self.open_current_block(number, text, act)
        elif g.REPLACED_BLOCK.match(text) and self.current is not None:
            self.current.notes.append(Note(number, text, act.id if act else None))
        elif ruling and act and not is_delimited:
            self.strike_down(number, text, act, ruling[1])
        elif change is None:
            self.record_note(number, mark, text, act)
        elif act is None:
            self.issue(number, "cambio sin norma o fecha de publicación legible", text)
        elif self.current is None:
            self.issue(number, "cambio anotado fuera de un artículo", text)
        else:
            self.change(number, mark, text, act, change)

    def with_leading_unit(self, text):
        in_article = self.current is not None and self.current.kind == "article"
        if in_article and g.REPEAL_WITHOUT_UNIT.match(text):
            return f"Artículo {text}"
        if self.current is not None and self.current.kind == "annex":
            return g.WHOLE_ANNEX.sub(r"\1Texto", text)
        text = g.CHANGE_AFTER_COMMENCEMENT.sub(r"\2 \1 ", text)
        return g.LEADING_PARTICIPLE.sub(r"\2 \1 ", text)

    def open_current_block(self, number, text, act):
        self.close_unit(number)
        self.close_block(g.DIVISION.match(text), number, act)
        self.current = Unit("block", "division", number)
        self.open_quotation(act, "block")
        self.changes.append(Change("block", number, REPLACED_BLOCK, act))

    def record_note(self, number, mark, text, act):
        if self.current is not None:
            self.current.notes.append(Note(number, text, act.id if act else None))
            move = g.MOVED_HERE.search(text)
            if move and move[1].upper() == self.current.id and act and act.dated and act.id in self.acts:
                self.date_move(number, act)
            decision = self.take_decision(text)
            if decision:
                self.decide_mention(decision, number, mark, text, act)
                return

        interprets = act and self.current and self.live() and g.INTERPRETATION.search(text)
        if act and act.dated and self.current and g.RULING_THAT_REWRITES.search(text):
            self.changes.append(Change(self.current.id, number, UNCONSTITUTIONAL, act, text))
            self.awaited = Awaited(act, "unit", mark, text, number, True)
            return
        if g.MENTIONS_RULING.search(text) and not interprets:
            self.issue(number, UNDELIMITED_RULING, text)
            return

        if act and self.current and self.current.kind == "division" and g.DIVISION_REPEAL.match(text):
            self.announced_repeals[tuple(self.path.items())] = (self.current.id, number, text)
            return
        if act and g.ANNOUNCES_TEXT.search(text):
            self.announcement = Awaited(act, "unit", mark, text, number, True)

        if not g.NOTE.match(text):
            self.issue(number, "anotación sin forma reconocida", text)
        elif interprets:
            self.current.interpretations.append(Interpretation(self.live()[-1], act.start, text))
        elif g.ANNOUNCED_CHANGE.search(text) and not g.ANNOUNCES_TEXT.search(text):
            self.issue(number, "modificación anunciada sin su texto", text)

    def take_decision(self, annotation):
        """Identical annotations of a unit take their decisions in the order of the capture."""
        key = (self.current.id, annotation)
        remaining = self.decisions.get(key)
        if not remaining:
            return None
        decision = remaining.pop(0)
        if not remaining:
            del self.decisions[key]
        return decision

    def decide_mention(self, decision, number, mark, text, act):
        if decision["action"] == "no-effect":
            self.issue(number, decision["reason"], text, NO_EFFECT)
            return
        if decision["action"] not in {"close", "strike", "replace", "interpret"}:
            raise ValueError(f"invalid action for a mention: {decision['unit']}")

        ruling = self.registered_act(decision["act"]) if "act" in decision else act
        if decision["action"] == "interpret":
            read = self.live_paragraph(decision, decision["paragraph"])
            self.current.interpretations.append(Interpretation(read, ruling.start, text))
            return

        self.changes.append(Change(self.current.id, number, UNCONSTITUTIONAL, ruling, text))
        if decision["action"] == "strike":
            self.strike(decision, ruling)
        elif decision["action"] == "replace":
            self.apply_decision(decision, Awaited(ruling, "unit", mark, text, number, True))
        else:
            self.close_paragraphs(decision, decision["paragraphs"], ruling)

    def with_own_start(self, act):
        if act is None or self.current is None:
            return act
        return self.once_law_applies(self.act_for_unit(act, self.current.id))

    def once_law_applies(self, act):
        """A change published between the publication of the law and its commencement takes effect when the law does."""
        start = self.starts.get(self.current.id, self.base)
        if self.edition or not act.dated or act.start >= start:
            return act
        return replace(act, start=start)

    def registered_act(self, key):
        return a.registered_act(key, self.acts[key]["publication"], self.commencements.get(key))

    def strike(self, decision, ruling):
        paragraph = self.live_paragraph(decision, decision["paragraph"])
        strike_phrases(self.current, paragraph, decision["phrases"], ruling)

    def date_move(self, line, act):
        day = act.start
        self.current.paragraphs[:] = [p for p in self.current.paragraphs if p.end is None or p.end > day]
        for paragraph in self.current.paragraphs:
            if paragraph.start < day:
                paragraph.start, paragraph.act = day, act.id
        self.changes[:] = [
            change for change in self.changes
            if change.unit != self.current.id or change.act.start >= day
        ]
        self.changes.append(Change(self.current.id, line, "reubicado", act))

    def change(self, number, mark, text, act, change):
        verb = g.verb(change)
        scope = g.scope(change[1])
        if scope == "title" and self.current.kind == "division":
            # A title or chapter has no text beyond its name.
            scope = "unit"
        if scope == "title" and self.current.paragraphs:
            heading = self.current.paragraphs[-1]
            if heading.line == self.current.line and mark in heading.marks:
                heading.is_title = True
        if scope == "title" and g.TITLE_AND_PARAGRAPH.match(text):
            scope = "title-and-paragraph"

        rewritten = "unit" if g.WHOLE_ARTICLE.search(text) else "label" if g.WHOLE_ITEM.search(text) else None
        scope = rewritten or scope

        announces = g.ANNOUNCES_TEXT.search(text) is not None
        adds = verb.startswith(("incorpor", "agreg", "adicion", "añad", "anad"))
        restores = verb.startswith("restitu")

        if not act.dated and a.COMMENCES_BY_DECREE.search(text):
            awaited = Awaited(act, "awaiting-commencement", mark, text, number, False)
            self.changes.append(Change(self.current.id, number, verb, act))

            decision = self.take_decision(text)
            if decision:
                self.apply_decision(decision, awaited)
                return
            if adds and scope == "unit" and not announces:
                self.postpone_addition(awaited)
                self.issue(number, "vigencia pendiente de la publicación del reglamento", text, AWAITING_REGULATION)
            else:
                self.issue(number, "vigencia pendiente de la publicación del decreto supremo", text, AWAITING_REGULATION)
                if verb != "derogad":
                    self.awaited = awaited
            return
        if not act.dated:
            self.issue(number, "entrada en vigor sin fecha calculable: se cuenta desde el día siguiente a la publicación", text)

        # Under the heading, the annotation comes before the articles it closes. «repeal_block» applies it at the end.
        after_articles = self.current.kind != "division"
        if verb == "derogad" and scope == "block" and after_articles and act.dated and act.id in self.acts:
            division = g.DIVISION.match((change[1] + change[2]).upper())
            cited = tuple(self.division_path(division).items()) if division else None
            if cited and tuple(self.path.items())[:len(cited)] == cited:
                self.close_path(cited, number, act, verb, g.spared_articles(text))
                return
        if verb == "derogad" and scope == "block" and self.repeal_block(number, text, act, change[1] + change[2]):
            return

        self.changes.append(Change(self.current.id, number, verb, act, text))
        if not verb.startswith("derog") and g.REPEALED_LATER.search(text):
            self.issue(number, "la norma del cambio fue derogada después: falta el fin de su texto", text)
        if number in self.restorations_read:
            return

        awaited = Awaited(act, scope, mark, text, number, rewritten is not None or not (adds or restores))
        decision = self.take_decision(text)
        if decision:
            self.apply_decision(decision, awaited)
            return

        if verb.startswith(("derog", "suprim", "reubic", "declar")):
            if scope == "block" and self.is_repealed_by(act):
                return
            cited = g.CITED_LABEL.search(change[2])
            self.close(awaited, cited[1].lower() if cited else None)
        elif announces:
            self.awaited = awaited
        elif adds and scope == "block":
            self.add_block(awaited, change[1] + change[2])
        elif adds:
            self.date(awaited, change[2])
        else:
            self.awaited = replace(awaited, announced=False)

    def repeal_block(self, line, text, act, cited_text):
        """The annotation stands under the heading of the block or after its last article. It applies once all were read."""
        path = tuple(self.path.items())
        division = g.DIVISION.match(cited_text.upper())
        if division:
            cited = tuple(self.division_path(division).items())
        else:
            kinds = list(self.path)
            kind = g.slug(cited_text)
            cited = path[: kinds.index(kind) + 1] if kind in kinds else ()

        if not cited or path[: len(cited)] != cited:
            return False
        remaining = self.decisions.get((self.current.id, text))
        if remaining and remaining[0]["action"] == "close":
            return False  # The act repeals only the heading and leaves its articles in force.

        decision = self.take_decision(text)
        if decision:
            if decision["action"] not in {"no-effect", "awaiting-regulation"}:
                raise ValueError(f"invalid action for the repeal of a block: {decision['unit']}")
            self.record_unapplied(decision, line, text)
        elif not act.dated or act.id not in self.acts:
            self.issue(line, "derogación de un bloque por una norma sin registrar en catalog/acts", text)
        else:
            self.repealed_blocks.append((cited, line, act, "derogad", g.spared_articles(text)))
        return True

    def is_repealed_by(self, act):
        """The act that repeals a block can also repeal one of its articles in another annotation."""
        paragraphs = self.current.paragraphs
        return bool(paragraphs) and not self.live() and paragraphs[-1].end_act == act.id

    def postpone_addition(self, awaited):
        unit = self.current
        text = unit.paragraphs[-1] if unit.paragraphs else None
        if not text or not text.quotation or awaited.mark not in text.marks:
            raise ValueError(f"pending addition without a quoted block: {awaited.line}")

        unit.paragraphs[:] = [p for p in unit.paragraphs if p.quotation != text.quotation]
        unit.pending_addition = awaited.act.id

    def add_block(self, awaited, heading):
        division = g.DIVISION.match(heading.upper())
        path = tuple(self.division_path(division).items()) if division else None
        if " " not in heading and next(reversed(self.path), None) == g.slug(heading):
            path = tuple(self.path.items())
        if path == self.current.path and self.current.kind == "division":
            if self.quotations and self.quotations[-1].act is None:
                quotation = self.quotations[-1]
                quotation.act, quotation.scope = awaited.act, "block"
                self.date(awaited, "")
                self.added_block = (path, awaited.act)
                return
            if not self.quotations and self.current.paragraphs and self.current.paragraphs[-1].quotation:
                self.date(awaited, "")
                return
        if (path, awaited.act) != self.added_block:
            self.issue(awaited.line, "incorporación de un bloque sin delimitar", awaited.annotation)

    def apply_decision(self, decision, awaited):
        if decision["action"] in STATE_OF_ACTION:
            self.leave_unapplied(decision, awaited)
            return
        if decision["action"] == "strike":
            self.strike(decision, awaited.act)
            return
        if decision["action"] not in {"close", "replace"}:
            raise ValueError(f"unknown review action: {decision['action']}")

        if decision["action"] == "close" and "paragraph" in decision:
            self.close_or_withdraw([self.live_paragraph(decision, decision["paragraph"])], awaited)
            return
        if "start" in decision:
            last = self.close_range(decision, awaited.act)
        else:
            last = self.close_paragraphs(decision, decision["paragraphs"], awaited.act)
        if decision["action"] == "replace":
            self.move_aside(last)
            self.awaited = replace(awaited, replaces=False)

    def close_range(self, decision, act):
        """Close from the given paragraph to the annotation and return the last one. It serves tables with equal cells."""
        first = self.live_paragraph(decision, decision["start"])
        paragraphs = self.current.paragraphs
        affected = [p for p in paragraphs[paragraphs.index(first):] if p.end is None]
        for paragraph in affected:
            paragraph.end, paragraph.end_act = act.start, act.id
        return affected[-1]

    def close_paragraphs(self, decision, prefixes, act):
        """Close the paragraphs that begin that way and return the last one."""
        for prefix in prefixes:
            closed = self.live_paragraph(decision, prefix)
            closed.end, closed.end_act = act.start, act.id
        return closed

    def move_aside(self, replaced):
        """The text in force after the replaced one goes behind the new text, which the capture prints further down."""
        paragraphs = self.current.paragraphs
        later = paragraphs[paragraphs.index(replaced) + 1:]
        self.set_aside = [p for p in later if p.end is None]
        self.current.paragraphs = [p for p in paragraphs if not any(p is aside for aside in self.set_aside)]

    def put_back(self):
        self.current.paragraphs.extend(self.set_aside)
        self.set_aside = []

    def live_paragraph(self, decision, prefix):
        found = [p for p in self.live() if p.text.startswith(prefix)]
        if len(found) != 1:
            raise ValueError(f"the decision does not point to a single paragraph in force: {decision['unit']}, {prefix}")
        return found[0]

    def record_unapplied(self, decision, line, annotation):
        """The reason of the decision replaces the issues that the same annotation already left."""
        self.issues[:] = [p for p in self.issues if (p.unit, p.line) != (self.current.id, line)]
        self.issue(line, decision["reason"], annotation, STATE_OF_ACTION[decision["action"]])

    def leave_unapplied(self, decision, awaited):
        self.record_unapplied(decision, awaited.line, awaited.annotation)
        if g.ANNOUNCES_TEXT.search(awaited.annotation):
            self.awaited = replace(awaited, scope="awaiting-commencement")
        elif decision["action"] != "no-effect" and not awaited.replaces:
            self.postpone_addition(awaited)

    def live(self):
        return [p for p in self.current.paragraphs if p.end is None]

    def paragraph_with_items(self, live, new_text):
        """The paragraph that introduces a list takes it along: the new text repeats its beginning and brings its items."""
        first_words = new_text.lower().split()[:5]
        if live[-1].text.lower().split()[:5] == first_words:
            return live[-1:]

        for position in range(len(live) - 1, -1, -1):
            text = live[position].text.lower()
            if first_words and text.endswith(":") and text.split()[:5] == first_words:
                return live[position:]
        return live[-1:]

    def affected(self, awaited, label, new_text=""):
        live = self.live()
        if not live and awaited.scope == "unit" and (self.current.pending_addition or self.is_struck_down()):
            return [], None
        if not live:
            return [], "no queda texto vigente que cambiar"
        if awaited.scope in {"unit", "block"}:
            return live, None
        if awaited.scope == "paragraph" and self.was_struck_down(self.current.paragraphs[-1], awaited.mark):
            return [], None
        if awaited.mark not in live[-1].marks:
            return [], "el texto anterior no lleva la marca de la anotación"
        if awaited.scope == "paragraph":
            return self.paragraph_with_items(live, new_text), None
        if awaited.scope == "title":
            return [p for p in live if p.is_title], None
        if awaited.scope == "title-and-paragraph":
            return [p for p in live if p.is_title] + live[-1:], None

        if label is None and awaited.scope == "phrase":
            return live[-1:], "extremo: la captura no delimita la parte sustituida"
        if label is None:
            label = next((g.label(p.text) for p in reversed(live) if g.label(p.text)), None)
        for position in range(len(live) - 1, -1, -1):
            paragraph = live[position]
            if not paragraph.inside_item and g.label(paragraph.text) == label:
                return live[position:], None
        return [], f"no hay un texto vigente con la etiqueta {label}"

    def is_struck_down(self):
        """A ruling left the unit without text. A later law can write it again."""
        return self.closed_by_ruling({p.end_act for p in self.current.paragraphs if p.end == self.last_closing()})

    def was_struck_down(self, paragraph, mark):
        """A ruling struck down the paragraph that the later law writes again."""
        return mark in paragraph.marks and self.closed_by_ruling({paragraph.end_act})

    def closed_by_ruling(self, closing_acts):
        return any(
            change.unit == self.current.id and change.verb in STRIKES_DOWN and change.act.id in closing_acts
            for change in self.changes
        )

    def last_closing(self):
        return max((paragraph.end for paragraph in self.current.paragraphs if paragraph.end), default=None)

    def close(self, awaited, label, new_text=""):
        affected, reason = self.affected(awaited, label, new_text)
        if reason:
            self.issue(awaited.line, reason, awaited.annotation)
        self.close_or_withdraw(affected, awaited)

    def close_or_withdraw(self, affected, awaited):
        """Close the paragraphs. Text that was not yet in force when the new act reaches it is withdrawn."""
        day = awaited.act.start
        deferred = {paragraph.act for paragraph in affected if paragraph.start > day}
        if deferred and not self.displace(deferred, affected, awaited):
            self.issue(awaited.line, "cambio anterior al texto que sustituye", awaited.annotation)
            return
        for paragraph in affected:
            paragraph.end, paragraph.end_act = day, awaited.act.id

    def displace(self, deferred, affected, awaited):
        """Withdraw the text of an earlier, deferred act that a later one rewrote.

        The act published later prevails, even if the earlier one takes effect
        after it: its text never comes into force. Returns False when the order
        cannot be established.
        """
        new, unit = awaited.act, self.current
        changes = {change.act.id: change for change in self.changes if change.unit == unit.id}
        if any(key not in changes or changes[key].act.publication >= new.publication for key in deferred):
            return False
        withdrawn = [p for p in affected if p.act in deferred]
        quotations = {p.quotation for p in withdrawn}
        if any(p.quotation in quotations and p not in withdrawn for p in self.live()):
            return False

        self.extend_replaced(withdrawn[0], deferred, new)
        unit.paragraphs[:] = [p for p in unit.paragraphs if p not in withdrawn]
        affected[:] = [p for p in affected if p not in withdrawn]
        for key in sorted(deferred):
            reason = f"{new.id}, de publicación posterior, reescribió este texto antes de que {key} entrara en vigor"
            self.issue(changes[key].line, reason, changes[key].annotation, NO_EFFECT)
        return True

    def extend_replaced(self, first, deferred, new):
        """Extend up to the new act the text before the withdrawn one, which the withdrawn one had closed."""
        earlier = self.current.paragraphs[:self.current.paragraphs.index(first)]
        for paragraph in reversed(earlier):
            if paragraph.end_act not in deferred:
                return
            paragraph.end, paragraph.end_act = new.start, new.id

    def date(self, awaited, detail):
        live = self.live()
        if not live:
            self.issue(awaited.line, "no queda texto vigente que fechar", awaited.annotation)
            return

        last = live[-1]
        if awaited.scope == "phrase" and (ending := g.QUOTED_ENDING.search(last.text)):
            self.add_ending(last, ending, awaited.act)
            return
        loose = [p for p in live if p.act == NO_DATE_YET]
        if loose and awaited.scope == "unit":
            self.close_repeated_text(awaited, loose)
            affected = loose
        elif awaited.scope == "unit" and last.quotation and last.act == self.base_act and awaited.mark in last.marks:
            affected = [p for p in self.current.paragraphs if p.quotation == last.quotation and p.act == self.base_act]
        elif awaited.scope in {"unit", "block"}:
            affected = live
        elif awaited.scope == "label" and (label := g.CITED_LABEL.search(detail)):
            affected, reason = self.affected(awaited, label[1].lower())
            if reason:
                self.issue(awaited.line, reason, awaited.annotation)
        elif last.quotation:
            affected = self.quoted_range(awaited, [p for p in live if p.quotation == last.quotation])
        else:
            affected = self.added_range(awaited, live)

        for paragraph in affected + self.already_replaced(affected, awaited.act.start):
            if paragraph.start <= awaited.act.start or paragraph.act == NO_DATE_YET:
                paragraph.start, paragraph.act = awaited.act.start, awaited.act.id

    def quoted_range(self, awaited, quoted):
        """The paragraphs that the note dates inside a quotation.

        A law can add paragraphs to a text that another one had already replaced.
        The added ones begin at the last quote that opens inside that quotation.
        """
        if awaited.scope != "paragraph":
            return quoted
        for position in range(len(quoted) - 1, 0, -1):
            if quoted[position].opens_quotation and quoted[position - 1].act not in {self.base_act, NO_DATE_YET}:
                return quoted[position:]
        return quoted

    def add_ending(self, paragraph, ending, act):
        """Split the paragraph in two: the earlier one, without the quoted phrase, and the one that adds it."""
        before = paragraph.text[:ending.start()]
        after = replace(paragraph, text=f"{before} {ending[1].strip()}", start=act.start, act=act.id)
        paragraph.text, paragraph.end, paragraph.end_act = before, act.start, act.id
        self.current.paragraphs.insert(self.current.paragraphs.index(paragraph) + 1, after)

    def already_replaced(self, affected, day):
        """The original paragraphs that another act replaced after that day.

        Only those of a quotation that the range covers in full count: the note
        on one item does not date its neighbours.
        """
        others = {paragraph.quotation for paragraph in self.live() if all(paragraph is not own for own in affected)}
        quotations = {paragraph.quotation for paragraph in affected if paragraph.quotation} - others
        return [
            p for p in self.current.paragraphs
            if p.end and p.end > day and p.act == self.base_act and p.quotation in quotations
        ]

    def added_range(self, awaited, live):
        if awaited.scope == "paragraph":
            marked = [paragraph for paragraph in live if awaited.mark in paragraph.marks]
            if len(marked) == 1:
                return marked

        affected, reason = self.affected(awaited, None)
        if reason:
            self.issue(awaited.line, reason, awaited.annotation)
        return affected

    def close_repeated_text(self, awaited, loose):
        for paragraph in self.live():
            if paragraph not in loose:
                paragraph.end, paragraph.end_act = awaited.act.start, awaited.act.id

    def strike_down(self, number, text, ruling, law):
        if self.current is None:
            self.issue(number, "sentencia fuera de un artículo", text)
            return
        struck_law = a.act_id(*a.ACT.search(law).groups())
        day = ruling.start
        self.changes.append(Change(self.current.id, number, UNCONSTITUTIONAL, ruling))
        self.current.notes.append(Note(number, text, ruling.id))

        struck = [p for p in self.current.paragraphs if p.act == struck_law and p.end is None]
        if not struck:
            self.issue(number, "la sentencia no alcanza ningún texto vigente", text)
        for paragraph in struck:
            paragraph.end, paragraph.end_act = day, ruling.id
        if g.ANNOUNCES_TEXT.search(text):
            self.awaited = Awaited(ruling, "unit", "", text, number, False)
            return

        restored = [p for p in self.current.paragraphs if p.end_act == struck_law]
        self.current.paragraphs.extend(
            replace(p, start=day, act=ruling.id, end=None, end_act=None, marks=()) for p in restored
        )


def numbers_an_item(mark, text):
    """«(1) Hasta el 10 %» numbers an item of the law: it names no act and does not comment on the text."""
    comments = g.CHANGE.match(text) or g.NOTE.match(text) or a.ACT.search(text) or a.PUBLICATION.search(text) or a.NUMERIC_PUBLICATION.search(text)
    return "*" not in mark and comments is None
