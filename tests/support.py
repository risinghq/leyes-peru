"""What the tests share: running the command line and working on a copy of the archive."""

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess

from laws.__main__ import main

ROOT = Path(__file__).resolve().parents[1]


def run_module(module, *arguments, root=ROOT):
    command = [sys.executable, "-m", module, *map(str, arguments)]
    return subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)


def ask(*arguments, root=ROOT):
    """Run a command of `python -m laws`. The archive of this repository is read in this process, which is faster."""
    if root != ROOT:
        return run_module("laws", *arguments, root=root)

    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        try:
            code = main([*map(str, arguments)])
        except SystemExit as stop:
            code = stop.code
    return CompletedProcess(arguments, code, output.getvalue(), errors.getvalue())


class LawTest(unittest.TestCase):
    """Reads units of the laws as they were on a date."""

    def show(self, law, unit, day=None, *options):
        date = ("--date", day) if day else ()
        result = ask("show", unit, "--law", law, *date, *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def text(self, law, unit, day=None):
        return self.show(law, unit, day).stdout

    def notices(self, law, unit, day=None, *options):
        return self.show(law, unit, day, *options).stderr

    def history(self, law, unit):
        result = ask("history", unit, "--law", law)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def difference(self, law, unit, start, end):
        result = ask("diff", unit, start, end, "--law", law)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def check_texts(self, law, cases):
        """Each case is (unit, day, what the text has or None, what it does not have or None)."""
        for unit, day, present, absent in cases:
            with self.subTest(law=law, unit=unit, day=day):
                text = self.text(law, unit, day)
                if present:
                    self.assertIn(present, text)
                if absent:
                    self.assertNotIn(absent, text)


class WithFolder(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)


class WithCopy(WithFolder):
    """Works on a copy of the archive, so the test can change any file of it."""

    def setUp(self):
        super().setUp()
        self.copy = self.folder / "copy"
        ignored = shutil.ignore_patterns(".git", "__pycache__", "capturas", "*.tmp")
        shutil.copytree(ROOT, self.copy, ignore=ignored)

    def read(self, file):
        return json.loads((self.copy / file).read_text(encoding="utf-8"))

    def write(self, file, data):
        (self.copy / file).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
