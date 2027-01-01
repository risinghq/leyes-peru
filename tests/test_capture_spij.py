"""The capture of a law from SPIJ, with a program in the place of the browser that always shows the same page."""

import os
import shlex
import sys
import unittest
from unittest import mock

from tests.support import WithFolder, run_module

FAKE_BROWSER = """
import sys
from pathlib import Path

if sys.argv[2:4] == ["get", "text"]:
    print(Path(sys.argv[1]).read_text(encoding="utf-8"))
"""


class CaptureSpijTest(WithFolder):
    def capture(self, page):
        """The result of the tool, and the text that it saved or None."""
        script, shown, saved = (self.folder / name for name in ("browser.py", "page.txt", "capture.txt"))
        script.write_text(FAKE_BROWSER, encoding="utf-8")
        shown.write_text(page, encoding="utf-8")

        browser = shlex.join([sys.executable, str(script), str(shown)])
        with mock.patch.dict(os.environ, LAWS_BROWSER=browser):
            result = run_module("tools.capture_spij", "H1", saved)
        return result, saved.read_text(encoding="utf-8") if saved.exists() else None

    def check_not_saved(self, page, reason):
        result, saved = self.capture(page)

        self.assertEqual(result.returncode, 1)
        self.assertIn(reason, result.stderr)
        self.assertIsNone(saved)

    def test_it_saves_the_text_between_the_date_and_the_search_box(self):
        law = "Fecha de Publicación: 4 de julio de 1962\n" + "\n".join(f"Artículo {n}.- Texto." for n in range(1, 21))

        result, saved = self.capture(f"home\n{law}\nCRTL+F para buscar\npalabra")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(saved, f"{law}\n")

    def test_a_law_for_subscribers_is_not_taken_for_a_page_that_did_not_load(self):
        self.check_not_saved(
            "Fecha de Publicación:\nInformación accesible para suscriptores del SPIJ. Para informes",
            "H1: SPIJ shows it only to its subscribers",
        )

    def test_a_law_that_only_links_its_image_is_reported(self):
        self.check_not_saved(
            "Fecha de Publicación: 4 de julio de 1962\nLEY Nº 14104\n"
            "(Enlace Web: Hacer clic aquí para visualizar el texto en formato PDF)\nCRTL+F para buscar",
            "H1: SPIJ only links the image in PDF",
        )


if __name__ == "__main__":
    unittest.main()
