"""Save the data of each docket of the portal of Congress, one file per bill."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

from laws import bills
from tools import browser

SERVICE = re.compile(r'https://api\.congreso\.gob\.pe/spley-portal-service/expediente/[^\s"]+')


def request(address):
    with urlopen(address, timeout=60) as response:
        return json.load(response)["data"]


def capture(period, chamber, number):
    # The service is public, but it names each docket with a key that only the page generates.
    page = bills.portal_link(period, chamber, number)
    docket = request(browser.request(page, SERVICE))
    received = docket["general"]["proyectoLey"]
    if (bills.chamber_of(received), bills.number(received)) != (chamber, number):
        raise ValueError(f"the portal gave the bill {received}")
    return docket


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("numbers", type=int, nargs="+", help="number of each bill, such as 1011")
    parser.add_argument("--period", default="2021", help="first year of the parliamentary period")
    parser.add_argument(
        "--chamber", default="C", choices=bills.CHAMBERS, help="since 2026: D, Deputies; S, Senate; C, Congress"
    )
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)

    failed = []
    for number in args.numbers:
        try:
            docket = capture(args.period, args.chamber, number)
        except (browser.PageNotLoaded, OSError, ValueError) as error:
            failed.append(f"{number}: {error}")
            continue
        except subprocess.CalledProcessError as error:
            sys.exit(f"Error: the browser failed: {error.stderr.strip()}")
        path = args.directory / f'{docket["general"]["proyectoLey"].replace("/", "-")}.json'
        path.write_text(json.dumps(docket, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{number}: saved")

    if failed:
        sys.exit("Error: " + "\n".join(failed))


if __name__ == "__main__":
    main()
