"""The Constitution as a git repository: one commit for each day and group of acts that changed it."""

import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from laws import compilation, constitution, reforms, sources, votes
from laws.corpus import ROOT

BRANCH = "main"
IDENTITY = "Leyes del Perú <corpus@leyes-peru.invalid>"
LIMA_TIME = timezone(timedelta(hours=-5))


def changes():
    for unit in constitution.order():
        record = constitution.history(unit)
        path = f'constitution/{constitution.FOLDERS[record["kind"]]}/{unit}.md'
        for entry in record["versions"]:
            _, text = constitution.text_on(unit, entry["start"])
            yield entry["start"], frozenset(entry["acts"]), path, text, entry["evidence"]


def revisions():
    by_day = {}
    for start, acts, path, text, evidence in changes():
        groups = by_day.setdefault(start, [])
        joined = [group for group in groups if group["acts"] & acts]
        for group in joined:
            groups.remove(group)
        groups.append({
            "start": start,
            "acts": acts.union(*(group["acts"] for group in joined)),
            "files": {path: text} | {p: t for group in joined for p, t in group["files"].items()},
            "evidence": [line for group in joined for line in group["evidence"]] + evidence,
        })
    for start in sorted(by_day):
        yield from sorted(by_day[start], key=lambda group: in_order_of_publication(group["acts"]))


def in_order_of_publication(keys):
    return sorted((compilation.acts()[key]["publication"], key) for key in keys)


def act_data(key):
    act = compilation.acts()[key]
    yield "Act", key
    yield "Publication", act["publication"]
    yield "Source", compilation.act_source(key, compilation.CONSTITUTION)
    if "commencement" in act:
        yield "Start-source", act["commencement"]["source"]
    if key in reforms.proceedings():
        yield from proceeding_data(reforms.proceeding(key))


def proceeding_data(proceeding):
    for bill in proceeding["bills"]:
        yield "Bill", f'{bill} ({proceeding["period"]})'
    for vote in proceeding["votes"]:
        record = votes.vote(vote)
        yield "Vote", f'{vote} · {record["stage"]} · {record["result"]}'
        if "roll_call" in record:
            yield "Roll-call", f'votes/{vote}.csv {record["roll_call"]["source"]}'
    if "referendum" in proceeding:
        referendum = proceeding["referendum"]
        yield "Referendum", f'{referendum["date"]} · yes {referendum["yes"]}, no {referendum["no"]} · {referendum["source"]}'


def message(revision):
    keys = [key for _, key in in_order_of_publication(revision["acts"])]
    subject = " and ".join(keys) + f': text in force since {revision["start"]}'
    titles = "\n".join(compilation.acts()[key]["title"] for key in keys)

    lines = [f"{field}: {value}" for key in keys for field, value in act_data(key)]
    lines.append(f'Start: {revision["start"]}')
    for locator in sorted(set(revision["evidence"]), key=line_order):
        lines.append(f"Evidence: {locator}")
    for capture in sorted(captures(revision)):
        lines.append(f'Capture: {capture} sha256:{sources.source(capture)["sha256"]}')
    return f"{subject}\n\n{titles}\n\n" + "\n".join(lines) + "\n"


def captures(revision):
    cited = {locator.partition(":")[0] for locator in revision["evidence"]}
    own = {compilation.acts()[key].get("capture") for key in revision["acts"]}
    return cited | (own - {None})


def line_order(locator):
    capture, _, number = locator.partition(":")
    return capture, int(number)


def block(text):
    content = text.encode("utf-8")
    return b"data %d\n%s\n" % (len(content), content)


def stream():
    for revision in revisions():
        day = datetime.fromisoformat(revision["start"]).replace(tzinfo=LIMA_TIME)
        signature = f"{IDENTITY} {int(day.timestamp())} -0500"
        yield f"commit refs/heads/{BRANCH}\nauthor {signature}\ncommitter {signature}\n".encode()
        yield block(message(revision))
        for path in sorted(revision["files"]):
            yield f"M 100644 inline {path}\n".encode()
            yield block(revision["files"][path])
        yield b"\n"


def git(target, *arguments, stdin=None):
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    process = subprocess.run(
        ["git", "-C", str(target), *arguments], input=stdin, capture_output=True, env=environment, check=False
    )
    if process.returncode:
        raise ValueError(f'git {arguments[0]} failed: {process.stderr.decode("utf-8", "replace").strip()}')
    return process.stdout.decode("utf-8").strip()


def prepare(path):
    target = Path(path).resolve()
    if target == ROOT or ROOT in target.parents or target in ROOT.parents:
        raise ValueError("the history is written to a separate repository, outside this one")
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise ValueError(f"the target is not empty: {target}")
    target.mkdir(parents=True, exist_ok=True)
    return target


def export(path):
    target = prepare(path)
    git(target, "init", "--quiet", "--template=", "--object-format=sha1", f"--initial-branch={BRANCH}")
    git(target, "fast-import", "--quiet", "--date-format=raw", stdin=b"".join(stream()))
    git(target, "reset", "--quiet", "--hard", BRANCH)
    return git(target, "rev-parse", BRANCH), int(git(target, "rev-list", "--count", BRANCH))
