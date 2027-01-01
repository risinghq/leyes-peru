from tests.support import ROOT, WithCopy, WithFolder, ask

CONSTITUTION = "H682678"
PENAL_CODE = "H682692"
HEADING = '"Artículo 108-B.- Feminicidio'
ATTRIBUTION = f"Ley N° 30819, publicada el\u00a013 julio 2018, cuyo texto es el siguiente:\n\n\u00a0 \u00a0 \u00a0\u00a0{HEADING}"
PARAGRAPH = "La forma del matrimonio y las causas de separación y de disolución son reguladas por la ley."
AMENDED_PARAGRAPH = f"""{PARAGRAPH}(*)

(*) Párrafo segundo modificado por el Artículo Único de la Ley Nº 99999, publicada el 10 enero 2030, cuyo texto es el siguiente:


     "La forma del matrimonio se regula por la ley."
"""
ARTICLE_5 = (
    "Artículo 5.- La unión estable de un varón y una mujer, libres de impedimento matrimonial, que forman un hogar de hecho, "
    "da lugar a una comunidad de bienes sujeta al régimen de la sociedad de gananciales en cuanto sea aplicable."
)
ANNOTATION_WITHOUT_CHANGE = f"""{ARTICLE_5}(*)

(*) Artículo modificado por el Artículo Único de la Ley Nº 99999, publicada el 10 enero 2030, cuyo texto es el siguiente:

     "{ARTICLE_5}"
"""
NEXT_CHAPTER = "\nCAPITULO XII\n"
CHAPTER_IN_FORCE = f"""
(2) CAPÍTULO XI VIGENTE de conformidad con el Artículo Único de la Ley Nº 99999, publicada el 10 enero 2030, cuyo texto es el siguiente:

“CAPÍTULO XI

DE LA DEFENSORÍA DEL PUEBLO

     Artículo 161.- La Defensoría del Pueblo es autónoma.

     Artículo 162.- La Defensoría del Pueblo supervisa a la administración.”
{NEXT_CHAPTER}"""


class IngestionTest(WithFolder):
    def capture_with(self, *changes, capture=CONSTITUTION):
        """Save the archived capture with each (original, changed) replaced once."""
        content = (ROOT / f"fuentes/spij/{capture}.txt").read_text(encoding="utf-8")
        for original, changed in changes:
            self.assertIn(original, content)
            content = content.replace(original, changed, 1)
        file = self.folder / "capture.txt"
        file.write_text(content, encoding="utf-8")
        return file

    def test_a_capture_without_changes_proposes_nothing(self):
        result = ask("ingest", CONSTITUTION, self.capture_with())

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Routine changes: 0. To review: 0.", result.stdout)

    def test_a_later_reform_is_routine_and_needs_its_law_registered(self):
        capture = self.capture_with((PARAGRAPH, AMENDED_PARAGRAPH))
        proposed = ask("ingest", CONSTITUTION, capture)
        applied = ask("ingest", CONSTITUTION, capture, "--apply")

        self.assertEqual(proposed.returncode, 0, proposed.stderr)
        self.assertIn("Routine changes: 1. To review: 0.", proposed.stdout)
        self.assertIn("routine\t4\t2030-01-11\tnew version", proposed.stdout)
        self.assertEqual(applied.returncode, 1)
        self.assertIn("register first in catalogo/actos: ley-99999", applied.stderr)

    def test_the_annotation_of_another_article_without_a_new_version_needs_review(self):
        changes = (PARAGRAPH, AMENDED_PARAGRAPH), (ARTICLE_5, ANNOTATION_WITHOUT_CHANGE)
        capture = self.capture_with(*changes)
        proposed = ask("ingest", CONSTITUTION, capture)
        applied = ask("ingest", CONSTITUTION, capture, "--apply")

        self.assertIn("Routine changes: 1. To review: 1.", proposed.stdout)
        self.assertIn("routine\t4\t2030-01-11\tnew version", proposed.stdout)
        self.assertRegex(proposed.stdout, "review\t5\t[^\t]*\tannotation without a new version: ley-99999, 2030-01-10")
        self.assertEqual(applied.returncode, 1)
        self.assertIn("1 changes need review", applied.stderr)

    def test_the_annotation_of_a_chapter_is_routine_if_its_articles_have_a_new_version(self):
        proposed = ask("ingest", CONSTITUTION, self.capture_with((NEXT_CHAPTER, CHAPTER_IN_FORCE)))

        self.assertIn("Routine changes: 3. To review: 0.", proposed.stdout)
        self.assertIn("routine\t161\t2030-01-11\tnew version", proposed.stdout)
        self.assertIn("routine\t162\t2030-01-11\tnew version", proposed.stdout)

    def test_a_replaced_chapter_does_not_close_the_one_of_the_same_number_in_another_title(self):
        capture = self.capture_with(("\nCAPITULO I\n", "\nCAPITULO XI\n"), (NEXT_CHAPTER, CHAPTER_IN_FORCE))
        proposed = ask("ingest", CONSTITUTION, capture)

        self.assertEqual(proposed.returncode, 0, proposed.stderr)
        self.assertIn("routine\t161\t2030-01-11\tnew version", proposed.stdout)
        self.assertNotRegex(proposed.stdout, r"(?m)^(routine|review)\t[123]\t2030-01-11\t")

    def test_a_change_in_the_registered_text_needs_review(self):
        capture = self.capture_with((PARAGRAPH, PARAGRAPH.replace("matrimonio", "concubinato")))
        proposed = ask("ingest", CONSTITUTION, capture)
        applied = ask("ingest", CONSTITUTION, capture, "--apply")

        self.assertIn("review\t4\t1993-12-31\tregistered text that changes", proposed.stdout)
        self.assertEqual(applied.returncode, 1)
        self.assertIn("1 changes need review", applied.stderr)

    def test_a_change_of_title_or_attribution_needs_review(self):
        for original, changed, reason in [
            (HEADING, HEADING + " alterado", "registered title that changes"),
            (ATTRIBUTION, ATTRIBUTION.replace("30819", "30818"), "registered act that changes"),
        ]:
            with self.subTest(reason):
                capture = self.capture_with((original, changed), capture=PENAL_CODE)
                proposed = ask("ingest", PENAL_CODE, capture)
                applied = ask("ingest", PENAL_CODE, capture, "--apply")

                self.assertRegex(proposed.stdout, f"review\t108-B\t[^\t]+\t{reason}")
                self.assertEqual(applied.returncode, 1)
                self.assertIn("need review", applied.stderr)


class NewCaptureTest(WithCopy):
    def test_applying_a_capture_saves_the_text_with_its_new_digest(self):
        archived = "fuentes/spij/H1388988.txt"
        capture = self.folder / "capture.txt"
        capture.write_text((ROOT / archived).read_text(encoding="utf-8") + "\n", encoding="utf-8")

        applied = ask("ingest", "H1388988", capture, "--apply", root=self.copy)

        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual((self.copy / archived).read_bytes(), capture.read_bytes())
        self.assertEqual(ask("check", root=self.copy).returncode, 0)
