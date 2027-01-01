"""Save the text of a law of SPIJ as its public link shows it."""

import argparse
import subprocess
import sys
from pathlib import Path

from tools import browser

PORTAL = "https://spij.minjus.gob.pe/spij-ext-web/#/detallenorma/"
START = "Fecha de Publicación:"
SEARCH_BOX = "CRTL+F para buscar"
SUBSCRIBERS_ONLY = "Información accesible para suscriptores del SPIJ"
LINK_TO_THE_IMAGE = "para visualizar el texto en formato PDF"
MINIMUM_LINES = 20


class WithoutText(Exception):
    """The page loaded, but SPIJ does not show the text of the law in it."""


def document(page):
    if SUBSCRIBERS_ONLY in page:
        raise WithoutText("SPIJ shows it only to its subscribers")

    lines = page.split("\n")
    start = next((i for i, line in enumerate(lines) if line.startswith(START)), None)
    if start is None:
        return ""

    end = next((i for i, line in enumerate(lines) if i > start and line == SEARCH_BOX), len(lines))
    if end - start < MINIMUM_LINES:
        if LINK_TO_THE_IMAGE in page:
            raise WithoutText("SPIJ only links the image in PDF")
        return ""
    return "\n".join(lines[start:end]).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("identifier", help="identifier of SPIJ, such as H682695")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()

    try:
        text = browser.capture(PORTAL + args.identifier, document)
    except WithoutText as error:
        sys.exit(f"Error: {args.identifier}: {error}. Look for its publication in El Peruano or in Congress")
    except browser.PageNotLoaded as error:
        sys.exit(f"Error: {error}")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Error: the browser failed: {error.stderr.strip()}")

    args.file.write_text(text, encoding="utf-8")
    print(f"{args.identifier}: {text.count(chr(10))} lines in {args.file}")


if __name__ == "__main__":
    main()
