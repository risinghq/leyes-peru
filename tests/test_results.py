"""The stored results of each law: they are computed again only when its sources change."""

import subprocess
import sys
import unittest

from tests.support import WithCopy, ask

REFORMED = "pe-codigo-penal-militar-policial-dleg-1094"
PUBLICATION = "elperuano-ley-32735"

PRINT_THE_COMPUTED = """
from laws import results

compute_all = results.compute_all
results.compute_all = lambda keys: print(*keys) or compute_all(keys)
results.results()
"""


class ResultsTest(WithCopy):
    def computed(self):
        command = [sys.executable, "-c", PRINT_THE_COMPUTED]
        result = subprocess.run(command, cwd=self.copy, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.split()

    def test_only_the_laws_whose_sources_changed_are_computed(self):
        self.computed()
        self.assertEqual(self.computed(), [])

        text = self.copy / "fuentes/elperuano/ley-32735.txt"
        text.write_text(text.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        citing = {
            record.parent.name
            for record in (self.copy / "catalogo/normas").glob("*/ficha.json")
            if PUBLICATION in record.read_text(encoding="utf-8")
        }

        self.assertIn(REFORMED, citing)
        self.assertEqual(set(self.computed()), citing)

    def test_a_derived_file_changed_by_hand_is_rejected(self):
        queue = f"revision/{REFORMED}.tsv"
        (self.copy / queue).write_text("", encoding="utf-8")

        self.assertIn(f"{queue} is not reproduced from the capture", ask("check", root=self.copy).stderr)


if __name__ == "__main__":
    unittest.main()
