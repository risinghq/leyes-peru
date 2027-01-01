import re
from difflib import unified_diff

from laws.corpus import ROOT, records, require_https

ARTICLE = re.compile(r"^## Artículo ([0-9]+(?:-[A-Z]+)?)\s*$")


def text(edition):
    if edition not in records("ediciones"):
        raise ValueError(f"edition outside the coverage: {edition}")
    return (ROOT / "ediciones" / f"{edition}.md").read_text(encoding="utf-8")


def articles(document):
    found = {}
    current = None
    for line in document.splitlines(keepends=True):
        if line.startswith(("## ", "# ")):
            heading = ARTICLE.fullmatch(line)
            current = heading[1] if heading else None
            if current in found:
                raise ValueError(f"article repeated in the edition: {current}")
            if current is not None:
                found[current] = []
        elif current is not None:
            found[current].append(line)
    return {article: "".join(lines).strip() for article, lines in found.items()}


def article(edition, number):
    found = articles(text(edition))
    if number not in found:
        raise ValueError(f"article missing from the edition: {number}")
    return found[number]


def compare(number, earlier, later):
    old = articles(text(earlier))
    new = articles(text(later))
    if number not in old and number not in new:
        raise ValueError(f"article missing from both editions: {number}")
    return difference(
        old.get(number, ""), new.get(number, ""), f"{earlier}/{number}", f"{later}/{number}"
    )


def difference(old, new, old_name, new_name):
    return unified_diff(old.splitlines(), new.splitlines(), fromfile=old_name, tofile=new_name, lineterm="")


def check():
    editions = records("ediciones")
    if not editions:
        raise ValueError("the corpus has no editions of the Constitution")
    for key, edition in editions.items():
        require_https(edition["fuente"])
        document = text(key)
        found = articles(document)
        expected = {str(i) for i in range(1, 207)} | set(edition["articulos_adicionales"])
        if found.keys() != expected or not all(found.values()):
            missing, extra = sorted(expected - found.keys()), sorted(found.keys() - expected)
            raise ValueError(f"incomplete articles in {key}: missing {missing}, extra {extra}")
        for section in edition["secciones"]:
            if section not in document.splitlines():
                raise ValueError(f"section missing from {key}: {section}")
        yield key, len(found)
