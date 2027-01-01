"""Add to the catalogue the bill files written by hand, one per law."""

import argparse
import json
import sys
from pathlib import Path

from laws import bill_files
from laws.corpus import save_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="folder with one file ley-NNNNN.json per law")
    directory = parser.parse_args().directory

    read = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in sorted(directory.glob("ley-*.json"))}
    joined = bill_files.catalog() | read
    try:
        bill_files.check(joined)
    except (KeyError, ValueError) as error:
        sys.exit(f"Error: {error}")

    changed = save_records(bill_files.DIRECTORY, read)
    print(f"Linked laws: {len(joined)}. Changes: {changed}.", file=sys.stderr)


if __name__ == "__main__":
    main()
