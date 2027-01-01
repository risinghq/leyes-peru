"""Adding a law to the catalogue, and the checks on the record of each law."""

import shutil
import subprocess
import sys
import unittest

from tests.support import WithCopy, run_module

KEY = "pe-ley-control-tabaco-ley-32159"
CAPTURE = "H1388988"
FIRST_LINE, CLOSING_LINE = 22, 258


def record_path(key):
    return f"catalogo/normas/{key}/ficha.json"


class WithRecords(WithCopy):
    def run_code(self, code):
        return subprocess.run([sys.executable, "-c", code], cwd=self.copy, capture_output=True, text=True, check=False)

    def check_law(self, key):
        return self.run_code(f"from laws import law_checks; law_checks.check_law('{key}')")

    def check_index(self):
        return self.run_code("from laws import index; index.check()")

    def check_without(self, key, field):
        """The check of the law before and after its record loses the field."""
        record = self.read(record_path(key))
        declared = self.check_law(key)
        del record[field]
        self.write(record_path(key), record)
        return declared, self.check_law(key)


class RegisterLawTest(WithRecords):
    def register(self, key, capture, first, closing, title):
        return run_module("tools.register_law", key, capture, first, closing, "--title", title, root=self.copy)

    def test_registering_a_capture_restores_the_record_that_was_removed(self):
        expected = self.read(record_path(KEY)) | {"estado": "en revisión"}
        expected.pop("contraste", None)
        (self.copy / record_path(KEY)).unlink()

        result = self.register(KEY, CAPTURE, FIRST_LINE, CLOSING_LINE, expected["titulo"])

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read(record_path(KEY)), expected)

    def test_registering_the_same_law_twice_does_not_change_its_record(self):
        before = self.read(record_path(KEY))

        result = self.register(KEY, CAPTURE, FIRST_LINE, CLOSING_LINE, "Otro título")

        self.assertIn(f"already in the catalogue: {KEY}", result.stderr)
        self.assertEqual(self.read(record_path(KEY)), before)

    def test_a_consolidated_text_is_in_force_since_the_day_after_its_decree(self):
        key = "pe-ley-telecomunicaciones-tuo-ds-013-93-tcc"
        shutil.rmtree(self.copy / "catalogo/normas" / key)

        result = self.register(key, "H758719", 53, 1244, "Ley de Telecomunicaciones")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read(record_path(key))["desde"], "1993-05-07")


class RecordCheckTest(WithRecords):
    def test_a_law_without_a_reference_text_cannot_be_verified(self):
        record = self.read(record_path(KEY)) | {"estado": "verificado"}
        record.pop("contraste", None)
        self.write(record_path(KEY), record)

        self.assertIn(f"{KEY} is marked as verified and has no reference text", self.check_law(KEY).stderr)

    def test_an_article_with_a_title_and_no_text_is_rejected(self):
        key = "pe-ley-fomento-inversion-construccion-dleg-727"

        _, undeclared = self.check_without(key, "sin_punto_final")

        self.assertIn(f"units of {key} with a title and no text", undeclared.stderr)
        self.assertIn("finales-tercera", undeclared.stderr)

    def test_a_quoted_article_that_is_not_declared_is_rejected(self):
        key = "pe-ley-apellidos-del-hijo-ley-28720"

        _, undeclared = self.check_without(key, "citados")

        self.assertIn(f"articles of {key} above its count", undeclared.stderr)
        self.assertIn("['20', '21']", undeclared.stderr)

    def test_a_number_that_the_law_skips_is_declared(self):
        key = "pe-decreto-compensaciones-competitividad-dleg-1077"

        declared, undeclared = self.check_without(key, "articulos_omitidos")

        self.assertEqual(declared.returncode, 0, declared.stderr)
        self.assertIn(f"articles missing from {key}: ['2']", undeclared.stderr)

    def test_a_disposition_that_the_law_skips_is_declared(self):
        key = "pe-ley-proteccion-datos-personales-ley-29733"

        declared, undeclared = self.check_without(key, "disposiciones_omitidas")

        self.assertEqual(declared.returncode, 0, declared.stderr)
        self.assertIn(
            "out of order, perhaps quoted from another law: complementarias-finales-duodecima", undeclared.stderr
        )


class SourceCheckTest(WithRecords):
    def test_the_daily_that_spij_serves_is_not_a_publication(self):
        daily = "https://spij.minjus.gob.pe/Normas/textos/250606T.pdf"
        file = min((self.copy / "fuentes/elperuano").glob("*.json")).relative_to(self.copy)
        self.write(file, self.read(file) | {"url": daily})

        result = self.run_code("from laws import sources; sources.check()")

        self.assertIn(f"the daily that SPIJ serves is not a publication: {daily}", result.stderr)

    def test_a_law_foreign_to_both_lists_is_rejected(self):
        foreign = "pe-ley-ajena-ley-99999"
        record = self.read(record_path(KEY))
        record["capturas"][0]["id"] = "elperuano-ley-99999"
        (self.copy / "catalogo/normas" / foreign).mkdir()
        self.write(record_path(foreign), record)

        self.assertIn(
            f"instruments without a row in the inventory or in the SPIJ index: ['{foreign}']", self.check_index().stderr
        )

    def test_a_law_archived_from_its_publication_is_recognized_by_its_number(self):
        record = self.read(record_path(KEY))
        record["capturas"][0]["id"] = "elperuano-ley-32159"
        self.write(record_path(KEY), record)

        result = self.check_index()

        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
