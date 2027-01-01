"""The reforms of the Constitution: the articles that each one changed, its bills and its votes."""

from collections import Counter
from datetime import date

from laws import bills, compilation, constitution, votes
from laws.corpus import read_json, require_https

ACTIONS = ("amended", "added", "repealed")


def catalog():
    appendix = read_json("catalog/reforms.json")
    return {f'ley-{entry["id"]}': {"source": appendix["source"], **entry} for entry in appendix["reforms"]}


def reform(key):
    if key not in catalog():
        raise ValueError(f"reform outside the coverage: {key}")
    return catalog()[key]


def proceedings():
    return read_json("catalog/reform-procedures.json")


def proceeding(key):
    return proceedings()[key]


def published(key):
    official = proceeding(key).get("official_publication", {})
    return {action: official[action] for action in ACTIONS if action in official}


def mentions(article):
    for key, entry in catalog().items():
        official = published(key)
        if not official and article in entry["articles"]:
            yield "Appendix", entry["publication"], key, None, entry["source"]
        for action, articles in official.items():
            if article in articles:
                source = proceeding(key)["official_publication"]["source"]
                yield "Publication", entry["publication"], key, action, source


def units(key):
    return [unit for unit, _ in constitution.units_of_act(key)]


def ordinary_laws():
    acts = compilation.acts()
    return {vote for key, data in proceedings().items() if acts[key]["kind"] != "reform" for vote in data["votes"]}


def check_scope(key, entry):
    reached = set(units(key))
    printed = set(entry["articles"])
    if printed - reached:
        raise ValueError(f"articles of the appendix without a version of {key}: {sorted(printed - reached)}")

    official = {article for articles in published(key).values() for article in articles}
    articles = {unit for unit in reached if unit[0].isdigit()}
    if official and official != articles:
        raise ValueError(f"the official publication of {key} differs from the corpus: {sorted(official ^ articles)}")


def check_proceeding(key, entry):
    data = proceeding(key)
    require_https(data["bills_source"])
    if not data["bills"] or not data["votes"]:
        raise ValueError(f"reform without a bill or without a vote: {key}")

    records = [votes.vote(vote) for vote in data["votes"]]
    dates = [record["date"] for record in records]
    if dates != sorted(dates) or dates[-1] >= entry["publication"]:
        raise ValueError(f"votes out of order or later than the publication: {key}")

    if lacks_rounds(records) and "referendum" not in data and not data.get("gaps"):
        raise ValueError(f"reform without its two votes and without a declared gap: {key}")
    if "referendum" in data:
        check_referendum(key, data["referendum"])


def lacks_rounds(records):
    """Without a referendum, each chamber approves the reform in two rounds."""
    approved = {
        (record.get("chamber"), record["stage"])
        for record in records
        if record["result"] == "approved" and record["stage"] in votes.ROUNDS
    }
    rounds = Counter(chamber for chamber, _ in approved)
    return any(rounds[chamber] < 2 for chamber in votes.chambers_on(records[-1]["date"]))


def check_referendum(key, referendum):
    require_https(referendum["source"])
    date.fromisoformat(referendum["date"])
    if (referendum["result"] == "approved") != (referendum["yes"] > referendum["no"]):
        raise ValueError(f"result of the referendum incompatible with the votes: {key}")


def check_bills(key):
    data = proceeding(key)
    if data["period"] != "2021-2026":
        return 0
    register = bills.by_number("2021")
    missing = [number for number in data["bills"] if int(number) not in register]
    if missing:
        raise ValueError(f"bills of {key} missing from the register of Congress: {missing}")
    return len(data["bills"])


def check():
    if catalog().keys() != proceedings().keys():
        raise ValueError("the catalog of proceedings does not cover the reforms of the appendix")
    for key, entry in catalog().items():
        require_https(entry["source"])
        if entry["publication"] != compilation.acts()[key]["publication"]:
            raise ValueError(f"different publication date in the catalog: {key}")
        check_scope(key, entry)
        check_proceeding(key, entry)
        check_bills(key)

    linked = {vote for data in proceedings().values() for vote in data["votes"]}
    linked |= {vote for record in bills.bill_records().values() for vote in record.get("votes", ())}
    if linked != votes.catalog().keys():
        raise ValueError(f"votes without a reform or a bill: {sorted(votes.catalog().keys() ^ linked)}")
    return len(catalog())
