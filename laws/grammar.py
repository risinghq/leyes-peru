"""The forms in which SPIJ and the laws write headings, labels, marks and annotations."""

import re

WITHOUT_ACCENTS = str.maketrans("áéíóúüÁÉÍÓÚÜ", "aeiouuAEIOUU")

EDITORIAL_LABEL = re.compile(
    r"^(CONCORDANCIAS?\b|(?:J\s+)?JURISPRUDENCIA\b|PROCESOS CONSTITUCIONALES|LINK DE ACCESO|(?:Enlace|Gr[áa]fico) Web|"
    r"Casaci[óo]n\s+N\s*[°º.]|R\.PRES\.\s+N\s*[°º.]|Nota\.-\s+Posteriormente\b)",
    re.IGNORECASE,
)
LAW_REFERENCE = re.compile(
    r"^(?:[A-Z]{1,5}\.|Const\.|Reg\.|\(Reg\)|R\s+N[°º]|Ley|LEY|Res|Acuerdo|Directiva|DIRECTIVA|Decreto|Ordenanza|Oficio|Casaci|Exp|EXP|STC|Fe de|TUO|"
    r"PROYECTO|Comunicado|COMUNICADO|Convenio|Convención|RTF|Sentencia|Pleno|Anexo|Reglamento)[^a-z]*\b.*(?:N\s*[°º.]|\d)"
)

MARK = r"\(\s?(?:\*+|\d{1,2})\)"
FINAL_MARKS = re.compile(rf"\s*((?:{MARK}\s*\.?\s*)+)$")
MARK_BEFORE_CLOSING_QUOTE = re.compile(rf"({MARK})\s*([\"”])\s*$")
INLINE_MARK = re.compile(r"\s*\(\*+\)")
"""SPIJ also puts its mark beside the word it comments on. It is not text of the law."""
ANNOTATION = re.compile(rf"^\s*({MARK})\s*(\S.*)$", re.DOTALL)
NOTE = re.compile(
    r"^(De con?formidad|De acuerdo|Para efectos?|Para subsanar|Confrontar|Mediante|Por (?:inter)?medio|Hacer Click|NOTA|La referencia|Ver|"
    r"Plazo ampliado|"
    r"Posteriormente|Vigencia|El presente art[íi]culo entr|RECTIFICADO|Rectificad|Extracto|Expresi|Texto del|Entra|Nota|"
    r"Los art[íi]culos \d+ y \d+ del Decreto Ley|En relaci[óo]n con los art[íi]culos|"
    r"Incorporadas? Fe de Erratas|Art[íi]culo (?:suspendido|dejado en suspenso|reafirmado como constitucional) por)",
    re.IGNORECASE,
)
SUSPENSION = re.compile(
    r"^(?:Art[íi]culo (?:suspendido|dejado en suspenso)|Vigencia suspendida) por\b"
    r"|\bquedan? (?:suspendido (?:el presente art[íi]culo|el \w+ p[áa]rrafo)|en suspenso)\b",
    re.IGNORECASE,
)
"""It leaves out the notes on something else that is suspended: a penalty, a term or a commencement."""
SIMPLE_ORDINAL = r"(?:Primer[oa]?|Segund[oa]|Tercer[oa]?|Cuart[oa]|Quint[oa]|Sext[oa]|S[eé]p?tim[oa]|Octav[oa]|Noven[oa]|[ÚU]ltim[oa]|P[eé]n[úu]ltim[oa])"
ORDINAL = rf"(?:(?:D[ée]cim[oa]|Vig[ée]sim[oa])(?:\s+{SIMPLE_ORDINAL})?|{SIMPLE_ORDINAL})"
UNIT = (
    rf"(?:(?:{ORDINAL}(?:\s+y\s+{ORDINAL})?|(?:Dos|Tres)\s+[úu]ltimos)\s+)?"
    r"(?:Art[íi]culos?|Norma|Incisos?|(?:Sub[\s-]*)?Numeral(?:es)?|Literal(?:es)?|Acápites?|Apartados?|P[áa]rrafos?|Principios?|Extremos?|Encabezado|Ep[íi]grafe|"
    r"Denominaci[óo]n|Subt[íi]tulo|Sumilla|T[íi]tulo|(?:Sub[\s-]*)?Cap[íi]tulo|Secci[óo]n|Libro|Texto(?:\s+introductorio)?|Disposici[óo]n(?:es)?|"
    r"Definici[óo]n|Rubro|Viñetas?|Etapa|Organismo|Nombre(?:\s+del\s+(?:T[íi]tulo|Cap[íi]tulo))?)"
)
CHANGE = re.compile(
    rf"^(?:El\s+(?:presente\s+)?(?=\w+(?:\s+\w\))?\s+qued[óo]\s))?({UNIT})\b(.{{0,120}}?)\s+(modificad|sustitu[íi]d|incorporad|restituid|agregad|adicionad|a[ñn]adid|derogad|dejad|suprimid|"
    r"reubicad|declarad|incluid|eliminad|precisad|reordenad)[oa]s?\s+(?:y\s+(?:renumerad|modificad|reformad)[oa]s?\s+|INCONSTITUCIONAL(?:ES)?\s+|sin\s+efecto\s+|"
    r"al\s+agregarse\s+[^,.]{1,40}?\s+)?(?:por|mediante|con|conforme|de\s+conformidad\s+con|el\s+Art[íi]culo)\b",
    re.IGNORECASE | re.DOTALL,
)
REPEAL_WITHOUT_UNIT = re.compile(r"^Derogado por el Art[íi]culo\b")
"""After the text of an article, the annotation leaves out what it repeals: the whole article."""
CHANGE_AFTER_COMMENCEMENT = re.compile(r"^De conformidad con .{1,400}\bsiendo (modificad[oa]) (?:el|la) presente (P[áa]rrafo|Disposici[óo]n) (?=por\b)", re.IGNORECASE)
"""The annotation first says when the amendment takes effect and then what it changes."""
LEADING_PARTICIPLE = re.compile(r"^(Sustituido) ((?:primer|[úu]ltimo) p[áa]rrafo(?: e inciso \w\))?) (?=por\b)", re.IGNORECASE)
WHOLE_ANNEX = re.compile(r"^(El presente )?(?:Anexo|Glosario|Lista)\b", re.IGNORECASE)
DEFINITION = re.compile(r"^Definici[óo]n\b", re.IGNORECASE)
DIVISION_REPEAL = re.compile(r"^DEROGADO por\b")
"""Under the heading of a chapter, it announces the repeal that the last annotation of the chapter dates."""
REPLACED_BLOCK = re.compile(r"^(?:(?:SUB)?CAP[ÍI]TULO|T[ÍI]TULO)\s+(?:[IVXL]+|\d+)\s+MODIFICADO de conformidad", re.IGNORECASE)
"""It stands beside the heading of the block. The CURRENT_BLOCK annotation after it brings the text and the date."""
CURRENT_BLOCK = re.compile(r"^(?:(?:SUB)?CAP[ÍI]TULO|T[ÍI]TULO)\s+(?:[IVXL]+|\d+)\s+VIGENTE de conformidad", re.IGNORECASE)
MOVED_HERE = re.compile(
    r"\bse dispuso reubicar y renumerar el art[íi]culo \d+(?:-[A-ZÑ])? "
    r"por el art[íi]culo (\d+(?:-[A-ZÑ])?)\b",
    re.IGNORECASE,
)
UNCONSTITUTIONAL = re.compile(r"((?:Ley|Decreto Legislativo)\s*N?\s*[°º]?\s*\d+)\s+fue\s+DECLARAD[OA]\s+INCONSTITUCIONAL")
MENTIONS_RULING = re.compile(r"\binconstitucional|\bfundadas?\b", re.IGNORECASE)
RULING_THAT_REWRITES = re.compile(
    r"\bINCONSTITUCIONAL.*\b(?:subsistiendo|queda(?:ndo)? subsistente)\b.*\b(?:de la siguiente forma|con la siguiente redacci[óo]n):$",
    re.IGNORECASE | re.DOTALL,
)
"""The court strikes down a part and the capture prints the whole text that remains."""
REPEALED_LATER = re.compile(r"\bPosteriormente\b.{0,120}?\bderogad[oa]\b", re.IGNORECASE)
ANNOUNCES_TEXT = re.compile(
    r"(:|siguiente|siguientes|siguiente texto|siguiente manera|siguientes términos|términos siguientes)\s*\.?\s*$",
    re.IGNORECASE,
)
ANNOUNCED_CHANGE = re.compile(
    r"\b(?:modific|incorpor|deroga)\w*.*\bcorrespondiendo al\b"
    r"|\bse\s+(?:modifican?|incorporan?)\s+(?:(?:el|los)\s+art[íi]culos?\s+(?:\d|[IVX]+\b)|un\s+\w+\s+p[áa]rrafo\s+en\b)"
    r"|\bincorporando\s+el\s+art[íi]culo\s+\d"
    r"|\bse\s+dispone\s+la\s+derogaci[óo]n\s+del\s+art[íi]culo\s+\d"
    r"|\bse\s+disp(?:one|uso)\s+la\s+incorporaci[óo]n\s+del\s+\w+\s+[\w.]+\s+al\s+art[íi]culo\s+\d"
    r"|\bse\s+disp(?:one|uso)\s+la\s+incorporaci[óo]n\s+del\s+(?:t[íi]tulo|cap[íi]tulo)\s+[IVXLC]+\b"
    r"|\bse\s+disp(?:one|uso)\s+(?:(?:modificar|incorporar|derogar)|la\s+(?:modificaci[óo]n|incorporaci[óo]n|derogaci[óo]n)\s+de)"
    r"\s*(?:el|la|l|los|las)\s+(?:art[íi]culo|numeral|literal|inciso|p[áa]rrafo|definici[óo]n)"
    # A change to an article of another law or decree does not touch this text.
    r"(?!\s+\S+\s+de(?:\s+la\s+ley|l\s+[“\"]?decreto)\b)",
    re.IGNORECASE | re.DOTALL,
)
SPARED_ARTICLES = re.compile(r"\b(?:excepto|salvo)\s+(?:el|los)\s+art[íi]culos?\s+((?:\d+[°º]?(?:-[A-Z])?(?:,\s*|\s+y\s+)?)+)", re.IGNORECASE)
INTERPRETATION = re.compile(r"\bse\s+resuelve\s+INTERPRETAR\b|\binfundada\s+la\s+demanda\b.{0,60}?\b(?:debiendo\s+interpretarse|debi[ée]ndose\s+INTERPRETAR)\b", re.DOTALL)
CREDIT = re.compile(
    r"^\((?:Texto|Art[íi]culo|Numeral|P[áa]rrafo|Literal|Inciso)\b.*\bDecreto Legislativo\b.*\)$"
    r"|^\((?:Texto seg[úu]n|El texto del (?:art[íi]culo|numeral))\b", re.DOTALL
)
WHOLE_ARTICLE = re.compile(r"quedando redactado el artículo", re.IGNORECASE)
WHOLE_ITEM = re.compile(r"quedando redactado el numeral", re.IGNORECASE)
TITLE_AND_PARAGRAPH = re.compile(r"^Ep[íi]grafe y (?:encabezado|primer p[áa]rrafo)\b", re.IGNORECASE)
ITEM_WITH_QUOTATION = re.compile(r'^\d+\.\s+["“«]\s*Art[íi]culo\b', re.IGNORECASE)

BEFORE_TITLE = re.compile(r"^(?:\(\d+\)|[\s.\-–])+")
"""The call of a note or the repeated punctuation between the number of an article and its title."""

SECTION_LABEL = re.compile(r"(?i:(?:\(Texto según .*?\)\s*)?(?:(?:(?:sub-?)?cap[íi]tulo|t[íi]tulo|secci[óo]n)\b|\d+º\s))|[^a-záéíóúñü\d]+$")
"""The line that names a section of the law: it says so, numbers it, or is in capitals without figures."""

CLARIFICATION_IN_TEXT = re.compile(r"\s*\(\*\)\s*NOTA (?:SPIJ|DE EDITOR)")
"""SPIJ sometimes joins the next word («NOTA SPIJpor»). The comma after the mark belongs to the law. In an
annotation it belongs to the mark."""
CLARIFICATION_IN_ANNOTATION = re.compile(rf"{CLARIFICATION_IN_TEXT.pattern},?")
JOINED_NOTE_END = re.compile(r"(?<=NOTA SPIJ)(?=\w)|(?<=FE DE ERRATAS)(?=[a-záéíóúñ])")
LINK_PLACEHOLDER = re.compile(r"\$\{MP_\d+_\d+\}\$")
CORRECTION_NOTICE = re.compile(
    r"\s*\((?:\*|\d)\)\s*(RECTIFICADO POR FE DE ERRATAS)\b(?:\s*[.:]?\s*(?=$|\((?:\*|\d))|(?=\s*[-\w,]))", re.IGNORECASE
)

CORRECTION_NOTICE_BEFORE_STOP = re.compile(r"(?<=\w)\s*\((?:\*|\d)\)\s*(RECTIFICADO POR FE DE ERRATAS)(?=[.:])", re.IGNORECASE)
"""The full stop after the mark belongs to the law. Without it the paragraph looks like the title of what follows."""

# A preliminary title can call its articles «Norma I», with a colon or alone on the line.
NORMA = re.compile(r"^\s*[\"“”«']?\s*Norma\s+[IVXL]+\s*(?::|$)", re.IGNORECASE)
ARTICLE_IN_WORDS = ("primero", "segundo", "tercero", "cuarto", "quinto", "sexto", "s[ée]p?timo", "octavo", "noveno", "d[ée]cimo")
ARTICLE = re.compile(
    r"^\s*[\"“”«']?\s*(?:Art[íi]culo(?:\s+|(?=\d))|Art\.\s+(?=\d+\s*\.\s*-)|Norma\s+(?=[IVXL]+\s*(?::|$)))(\d+(?:\s*-\s*[A-ZÑ]{1,2}(?![A-Za-záéíóúñ])(?:-\d{1,2}(?=\s*\.\s*-))?|\s*\.\s*-\s*[A-Z](?=\s*\.\s*-)|\s+[A-Z](?=\s*\.\s*-)|\s+(?-i:[A-Z])(?=\.\s+(?-i:[A-ZÁÉÍÓÚ]))|(?-i:[A-NP-Z])(?=\s*\.|\s+(?-i:[A-ZÁÉÍÓÚ])))?|[IVXL]+|[úu]nico(?=\s*[.:])|adicional(?=\s*\.)|" + "|".join(ARTICLE_IN_WORDS) + r")(?:\s*[°º]|o\b)?"
    r"(?:\s*\(art[^)]{1,40}\))?\s*(?:\.\s*[-—]|[.:]—?|[-–—]|(?=\s(?-i:[A-ZÁÉÍÓÚ])[^\s.;:]{1,})|(?<=[IVXL])$)\s*",
    re.IGNORECASE,
)
LOOSE_DIVISION = re.compile(
    r"^\s*[\"“]?\s*(T[íi]tulo|Cap[íi]tulo|Secci[óo]n|Sub[\s-]*[Cc]ap[íi]tulo)\s+([IVXL]+(?:\s*-\s*[A-Z])?|\d{1,2}|(?<=T[íi]tulo\s)Preliminar|"
    r"(?:Primer|Segund|Tercer|Cuart|Quint|Sext|S[ée]ptim|Octav|Noven|D[ée]cim|[ÚU]nic)[oa](?=\s*$))"
    r"(?:(?=\s*$)|\s*\.\s*-\s*(?=\S))(.*)$"
)
DIVISION = re.compile(
    r"^\s*[\"“]?\s*(LIBRO|SECCI[ÓO]N|T[ÍI]TULO|SUB[\s-]*CAP[ÍI]TULO|CAP[ÍI]TULO)\s+"
    r"(PRELIMINAR|[ÚU]NIC[OA]|[IVXL]+(?:\s*-\s*[A-Z])?|"
    r"(?:D[ÉE]CIM|VIG[ÉE]SIM)[OA]\s+(?:PRIMER|SEGUND|TERCER|CUART|QUINT|SEXT|S[ÉE]P?TIM|OCTAV|NOVEN)[OA]|"
    r"[A-ZÁÉÍÓÚ]+|\d{1,2})\b\s*[.:–-]*\s*(.*)$"
)
DISPOSITIONS_HEADING = re.compile(
    r"^\s*[\"“]?\s*(?:D(?:E LAS|e las)\s+)?("
    r"DISPOSICI(?:ONES|[ÓO]N)\s+(?:COMPLEMENTARIAS?|FINAL(?:ES)?|TRANSITORIAS?|"
    r"ESPECIAL(?:ES)?|MODIFICATORIAS?|DEROGATORIAS?)[A-ZÁÉÍÓÚÑ ,]*"
    r"|Disposici(?:ones|[óo]n)\s+(?:Complementarias?|Final(?:es)?|Transitorias?|Modificatorias?|Derogatorias?)"
    r"(?:,?\s+(?:y\s+)?[A-ZÁÉÍÓÚ][a-záéíóú]+)*)$"
)
DISPOSITION_UNITS = r"(?:PRIMERA|SEGUNDA|TERCERA|CUARTA|QUINTA|SEXTA|S[EÉ]P?TIMA|OCTAVA|NOVENA)"
DISPOSITION_ORDINAL = (
    rf"(?:CENT[EÉ]SIM[OA](?!\w)|(?:CENT[EÉ]SIM[OA]\s+)?(?:{DISPOSITION_UNITS}|D[EÉ]CIMO?A?|UND[EÉ]CIM[OA]|DUOD[EÉ]CIM[OA]|"
    rf"(?:VI|TRI|CUADRA|QUINCUA|SEXA|SEPTUA|OCT[OA]|NONA)G[EÉ]SIM[OA]|[ÚU]NICA)(?:(?:\s*-\s*|\s*){DISPOSITION_UNITS})?)"
    r"(?:\s*-\s*(?-i:[A-H])(?=\s*[.:–-]))?"
)
DISPOSITION = re.compile(rf"^\s*[\"“«]?\s*({DISPOSITION_ORDINAL})\s*(?:\.\s*-|[.:]|-|–)\s*", re.IGNORECASE)
NAMED_DISPOSITION = re.compile(
    rf"^\s*[\"“]?\s*({DISPOSITION_ORDINAL})\s+DISPOSICI[ÓO]N\s+"
    r"((?:COMPLEMENTARIA\s+(?:Y\s+)?)?(?:TRANSITORIA|FINAL|DEROGATORIA|MODIFICATORIA)|COMPLEMENTARIA)\s*(?:$|\.\s*-\s*|:\s*)",
    re.IGNORECASE,
)
"""«Quinta Disposición Transitoria»: each label carries the kind, with no common heading above."""
DISPOSITION_PLURALS = {
    "transitoria": "transitorias", "final": "finales", "complementaria": "complementarias", "derogatoria": "derogatorias",
    "modificatoria": "modificatorias",
}
LABEL = re.compile(
    r"^\s*[\"“”']?\s*((?:\d+(?:-[A-ZÑ](?:-\d{1,2})?|\.[A-Za-zÑñ](?=\.\d))?|[a-zñ])(?:\.\d+)+(?:-[A-ZÑ])?)(?:\s*\)\s*|\.\s*-?\s*|\s+)(?=\S)"
    r"|^\s*[\"“”']?\s*(\d{1,2}(?:-[A-ZÑ](?=[.)]))?|1\d{2}(?=\.\s)|[a-zñ]{1,2}|[IVX]{1,5})\s*(?:\)|\.\s*-|\.(?!\d|[A-Z]\d)|-)\s*\S"
)
# «Literales y párrafo» does not cite item y.
CITED_LABEL = re.compile(r"\b(?!y\s+p[áa]rrafo)((?:\d{1,3}|[a-zñ])(?:\.\d{1,2})+|\d{1,2}|[a-zñ])\b\s*\)?")
CITED_ITEM = re.compile(r"\b(?:incisos?|literal(?:es)?|numeral(?:es)?)\s+(?:\w{1,3}\)(?:,|\s+[yeo]\b)?\s*)+", re.IGNORECASE)
"""The parenthesis of «inciso d)» closes none."""
OMISSION = re.compile(r"\.\.\.|…")
OMITTED_PARAGRAPH = re.compile(rf"[(\[]?(?:{OMISSION.pattern})[)\]]?|\(\.\)")
"""SPIJ sometimes reduces the three dots in parentheses to one."""
QUOTES = re.compile(r"[\"“”«»]")
OPENING_QUOTE = re.compile(r"^\s*[\"“”«]\s*")
CLOSING_QUOTE = re.compile(r"\s*[\"”“»]\s*([.;]?)\s*$")
QUOTED_ENDING = re.compile(r"(?<=\S)\s+[\"“]([^\"“”]+)[\"”]\s*$")
"""The end of a paragraph that another law added, in quotation marks of its own."""

JOINED_ITEM_LETTER = re.compile(r"^([a-zñ]\))(?=[^\W\d_])")
"""Some captures leave out the space between the letter of an item and its text."""


def compact(text):
    line = " ".join(text.replace("\xa0", " ").replace("\u200b", "").split())
    return JOINED_ITEM_LETTER.sub(r"\1 ", line)


def slug(text):
    """El Peruano prints «OCTAGÉSIMA» in some laws. It is the same disposition as «OCTOGÉSIMA»."""
    plain = text.translate(WITHOUT_ACCENTS).lower().replace("ñ", "n").replace("octagesim", "octogesim")
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")


ORDINAL_VALUES = {
    "unic": 1, "primer": 1, "segund": 2, "tercer": 3, "cuart": 4, "quint": 5, "sext": 6, "setim": 7, "septim": 7, "octav": 8, "noven": 9,
    "decim": 10, "undecim": 11, "duodecim": 12, "vigesim": 20, "trigesim": 30, "cuadragesim": 40, "quincuagesim": 50, "sexagesim": 60,
    "septuagesim": 70, "octogesim": 80, "nonagesim": 90, "centesim": 100,
}
ORDINAL_ROOT = re.compile("|".join(sorted(ORDINAL_VALUES, key=len, reverse=True)))


def ordinal_number(unit_id):
    """«decimo-quinta» and «decimoquinta» are 15. An id without an ordinal gives 0."""
    return sum(ORDINAL_VALUES[root] for root in ORDINAL_ROOT.findall(unit_id))


LIST_LINE = re.compile(r"\s{15}")
"""SPIJ indents the lines of a list of references this much. The paragraphs of the law have five spaces."""


CAPITAL_ITEM = re.compile(r"[A-Z]\.\s[A-ZÁÉÍÓÚ][a-záéíóú]*\s[a-záéíóú]")


def starts_paragraph(text):
    """«SEXTA.» and «B. El patrimonio» have the form of the acronym of a cited law, such as «D.S. Nº 5»."""
    return DISPOSITION.match(text) or CAPITAL_ITEM.match(text)


def continues_reference(text):
    without_citations = CITED_ITEM.sub("", text)
    return label(text) is None and not ARTICLE.match(text) and (
        text[0].islower() or without_citations.count(")") > without_citations.count("(")
    )


def correction_notice(text):
    """The notice that the text already carries the change of a correction notice («fe de erratas»)."""
    return CORRECTION_NOTICE_BEFORE_STOP.search(text) or CORRECTION_NOTICE.search(text)


def without_correction_notice(text):
    return CORRECTION_NOTICE.sub("", CORRECTION_NOTICE_BEFORE_STOP.sub("", text))


def without_clarifications(text):
    """The text of the law without the notices that SPIJ puts inside it."""
    text = JOINED_NOTE_END.sub(" ", LINK_PLACEHOLDER.sub("", text))
    return CLARIFICATION_IN_TEXT.sub("", without_correction_notice(text)).strip()


def split_marks(text):
    text = MARK_BEFORE_CLOSING_QUOTE.sub(r"\2\1", text)
    found = FINAL_MARKS.search(text)
    if found is None:
        return text, ()
    return text[: found.start()].rstrip(), tuple(mark.replace(" ", "") for mark in re.findall(MARK, found[1]))


def split_quotes(text):
    opens = OPENING_QUOTE.match(text) is not None
    body = OPENING_QUOTE.sub("", text) if opens else text
    closes = CLOSING_QUOTE.search(body) is not None and len(QUOTES.findall(body)) % 2 == 1
    if closes:
        closing = CLOSING_QUOTE.search(body)
        before = body[: closing.start()].rstrip()
        body = before if before.endswith((".", ";", ":", ",")) else before + closing[1]
    return body.strip(), opens, closes


def article_number(text):
    found = ARTICLE.match(text)
    if found is None:
        return None
    if found[1].lower() in ("único", "unico"):
        return "único"
    if found[1].lower() == "adicional":
        return "adicional"
    for position, ordinal in enumerate(ARTICLE_IN_WORDS, start=1):
        if re.fullmatch(ordinal, found[1], re.IGNORECASE):
            return str(position)
    number = re.sub(r"[\s.]+", "", found[1]).upper()
    return re.sub(r"(?<=\d)(?=[A-ZÑ])", "-", number)


def article_word(text):
    return "Norma" if NORMA.match(text) else "Artículo"


def words(text):
    return re.findall(r"\w+", text.lower())


def label(text):
    found = LABEL.match(text)
    return (found[1] or found[2]).lower() if found else None


def verb(change):
    """The root of the participle of CHANGE. «Dejado sin efecto» and «eliminado» repeal, «incluido» adds."""
    root = change[3].lower()
    return {"dejad": "derogad", "eliminad": "derogad", "incluid": "incorporad"}.get(root, root)


def is_title(text, maximum=220):
    """MAXIMUM can be higher when the text follows the number of its article: a long title there is not a paragraph."""
    return len(text) < maximum and not text.endswith((".", ";", ":", ",", "”", "»", '"', ")")) and label(text) is None


def spared_articles(text):
    """The articles that the repeal of a block leaves in force."""
    exception = SPARED_ARTICLES.search(text)
    return frozenset(re.findall(r"\d+(?:-[A-Z])?", exception[1])) if exception else frozenset()


def scope(unit):
    plain = unit.translate(WITHOUT_ACCENTS).lower()
    if re.search(r"parrafo|encabezado|introductorio|organismo", plain):
        return "paragraph"
    if re.search(r"inciso|numeral|literal|acapite|apartado", plain):
        return "label"
    if re.search(r"extremo|definicion", plain):
        return "phrase"
    if re.search(r"epigrafe|sumilla|rubro|^(nombre|denominacion)$", plain):
        return "title"
    if plain.startswith("nombre"):
        return "unit"
    if re.search(r"^(titulo|(sub[\s-]*)?capitulo|seccion|libro)", plain):
        return "block"
    return "unit"
