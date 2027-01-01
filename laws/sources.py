import hashlib
import re
from datetime import date
from functools import cache

from laws.corpus import ROOT, read_json, require_https, to_json

PAGE_HEADER = re.compile(r"^(Actualizado al \d|Fecha de Publicación:)")
PARAGRAPH_START = re.compile(
    r"^(\s{3,}|\(\*|CONCORDANCIAS|(?:T[ÍI]TULO|CAP[ÍI]TULO|DISPOSICIONES) [A-Z])"
    r"|^\s{0,2}(?:Art[íi]culo\s+(?:\d+|[IVXL]+)[.°º:-]|\(Texto seg[úu]n\b)"
)
PDF_DIVISION = re.compile(r"^(?:T[ÍI]TULO|CAP[ÍI]TULO|DISPOSICIONES) [A-Z]")
# In some captures SPIJ writes the hyphen of «Artículo 4.-» with this invisible character.
OPTIONAL_HYPHEN = "\u00ad"


def key_of(path):
    """SPIJ numbers its laws. In the other folders a name is unique only together with its folder."""
    folder = path.parent.name
    return path.stem if folder == "spij" else f"{folder}-{path.stem}"


@cache
def index():
    """The data of each archived text, kept beside it in a file of the same name."""
    records = sorted((ROOT / "sources").glob("*/*.json"))
    return {key_of(path): {"file": str(text_path(path)), **read_json(path.relative_to(ROOT))} for path in records}


def text_path(record):
    return record.relative_to(ROOT).with_suffix(".txt")


def save(location, content, record):
    """Archive a text and its data, with the hash of the text."""
    require_https(record["url"])
    file = ROOT / location
    file.parent.mkdir(exist_ok=True)
    file.write_bytes(content)
    file.with_suffix(".json").write_text(to_json(record | {"sha256": digest(content)}), encoding="utf-8")


def source(key):
    if key not in index():
        raise ValueError(f"capture not archived in sources: {key}")
    return index()[key]


def text(key):
    return (ROOT / source(key)["file"]).read_text(encoding="utf-8")


def lines(key, content=None):
    printed = number_lines(key, text(key) if content is None else content)
    if source(key).get("format") == "pdf":
        return list(pdf_paragraphs(printed))
    return [(locator, line.replace(OPTIONAL_HYPHEN, "-")) for locator, line in printed]


def number_lines(key, content):
    return [(f"{key}:{number}", line) for number, line in enumerate(content.split("\n"), 1)]


def pdf_paragraphs(printed):
    place, opened = None, ""
    for locator, line in printed:
        line = line.replace("\f", "")
        if not line.strip() or PAGE_HEADER.match(line):
            continue
        if opened and not PARAGRAPH_START.match(line) and not PDF_DIVISION.match(opened):
            opened += f" {line.strip()}"
            continue
        if opened:
            yield place, opened
        place, opened = locator, line
    if opened:
        yield place, opened


def line_at(locator):
    key, _, number = locator.partition(":")
    return text(key).split("\n")[int(number) - 1]


def digest(content):
    return hashlib.sha256(content).hexdigest()


def check():
    registered = set()
    for key, record in index().items():
        require_https(record["url"])
        date.fromisoformat(record["capture"])
        if record["publication"] is not None:
            date.fromisoformat(record["publication"])
        path = ROOT / record["file"]
        if digest(path.read_bytes()) != record["sha256"]:
            raise ValueError(f"the capture does not match its hash: {key}")
        registered |= {path, path.with_suffix(".json")}

    archived = {path for path in (ROOT / "sources").rglob("*") if path.is_file()}
    if archived != registered:
        loose = sorted(str(path.relative_to(ROOT)) for path in archived ^ registered)
        raise ValueError(f"texts without their data in sources: {loose}")
    return len(index())
