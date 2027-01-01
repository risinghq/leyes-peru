import subprocess

from tests.support import WithFolder, ask


def git(repository, *arguments):
    return subprocess.run(
        ["git", "-C", repository, *arguments], capture_output=True, text=True, check=True
    ).stdout


class HistoryTest(WithFolder):
    def export(self, name):
        result = ask("export-history", self.folder / name)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.split("\t")[1]

    def test_two_exports_are_identical(self):
        self.assertEqual(self.export("one"), self.export("other"))

    def test_blame_leads_to_the_evidence_of_the_law(self):
        self.export("history")
        repository = self.folder / "history"

        lines = git(repository, "blame", "--line-porcelain", "constitucion/articulos/89.md").splitlines()
        printed = next(i for i, line in enumerate(lines) if line.startswith("\t") and "Pueblo Afroperuano" in line)
        previous = max(i for i, line in enumerate(lines[:printed]) if line.startswith("\t"))
        message = git(repository, "show", "--no-patch", "--format=%B", lines[previous + 1].split()[0])

        self.assertIn("Norma: ley-32189\n", message)
        self.assertIn("Publicacion: 2024-12-11\n", message)
        self.assertIn("Votacion: 32189-2024-11-20 · segunda votación · aprobado\n", message)
        self.assertIn("Captura: H682678 sha256:", message)

    def test_it_does_not_write_over_a_target_with_files(self):
        (self.folder / "own.txt").write_text("foreign", encoding="utf-8")
        result = ask("export-history", self.folder)

        self.assertEqual(result.returncode, 1)
        self.assertIn("the target is not empty", result.stderr)
