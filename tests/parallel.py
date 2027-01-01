"""Run the tests in several processes at once.

Usage: python -m tests.parallel [PROCESSES]

The tests that change the repository work on their own copy, so they do not get in each other's way.
"""

import os
import re
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

BATCH = 4


def names(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from names(test)
        else:
            yield test.id()


def run(batch):
    done = subprocess.run([sys.executable, "-m", "unittest", *batch], capture_output=True, text=True, check=False)
    ran = re.search(r"^Ran (\d+) test", done.stderr, re.MULTILINE)
    return done.returncode, int(ran[1]) if ran else 0, done.stderr


def read_the_archive():
    """Without the saved results, each batch would read every law at the same time and use up the memory."""
    subprocess.run([sys.executable, "-c", "from laws import results; results.results()"], check=True)


def main():
    processes = int(sys.argv[1]) if len(sys.argv) > 1 else os.cpu_count()
    start = time.monotonic()
    read_the_archive()

    tests = list(names(unittest.defaultTestLoader.discover("tests", top_level_dir=".")))
    batches = [tests[first : first + BATCH] for first in range(0, len(tests), BATCH)]
    with ThreadPoolExecutor(processes) as runners:
        outcomes = list(runners.map(run, batches))

    for code, _, output in outcomes:
        if code:
            print(output)
    ran = sum(count for _, count, _ in outcomes)
    failed = sum(code != 0 for code, _, _ in outcomes)
    print(f"{ran} of {len(tests)} tests in {time.monotonic() - start:.0f} s; batches with failures: {failed}")
    return 1 if failed or ran != len(tests) else 0


if __name__ == "__main__":
    raise SystemExit(main())
