"""Reading of pages that draw their text with JavaScript, through an external browser."""

import os
import shlex
import subprocess
import time

OPENING_WRAPPER = "--- AGENT_BROWSER_PAGE_CONTENT"
CLOSING_WRAPPER = "--- END_AGENT_BROWSER_PAGE_CONTENT"
OUTPUT_LIMIT = "20000000"
REQUESTS = "performance.getEntriesByType('resource').map(resource => resource.name).join(' ')"
ATTEMPTS = 40


class PageNotLoaded(Exception):
    pass


def run(*order):
    browser = shlex.split(os.environ.get("LAWS_BROWSER", "agent-browser"))
    return subprocess.run([*browser, *order], check=True, capture_output=True, text=True).stdout


def visible_text():
    page = run("get", "text", "body", "--max-output", OUTPUT_LIMIT)
    lines = [line.rstrip() for line in page.split("\n")]
    return "\n".join(line for line in lines if not line.startswith((OPENING_WRAPPER, CLOSING_WRAPPER)))


def readings(address, read):
    """Open the page and give one reading per second, until the caller finds what it wants."""
    run("open", address)
    run("reload")

    for _ in range(ATTEMPTS):
        time.sleep(1)
        yield read()
    raise PageNotLoaded(f"{address} did not finish loading in {ATTEMPTS} attempts")


def capture(address, extract, read=visible_text):
    """What `extract` finds in the page, once two readings in a row give the same."""
    previous = None
    for page in readings(address, read):
        recent = extract(page)
        if recent and recent == previous:
            return recent
        previous = recent


def request(address, pattern):
    """The address that matches the pattern, among those that the page requests while it loads."""
    for requested in readings(address, lambda: run("eval", REQUESTS)):
        if found := pattern.search(requested):
            return found[0]
