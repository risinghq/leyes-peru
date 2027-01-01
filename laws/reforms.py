"""The reforms of the Constitution: the articles that each one changed, its bills and its votes."""

from collections import Counter
from datetime import date

from laws import bills, compilation, constitution, votes
from laws.corpus import read_json, require_https

ACTIONS = ("modificados", "incorporados", "derogados")


def catalog():
    appendix = read_json("catalogo/reformas.json")
    return {f'ley-{entry["id"]}': {"fuente": appendix["fuente"], **entry} for entry in appendix["reformas"]}


def reform(key):
    if key not in catalog():
        raise ValueError(f"reform outside the coverage: {key}")
    return catalog()[key]


def proceedings():
    return read_json("catalogo/tramites.json")


def proceeding(key):
    return proceedings()[key]


def published(key):
    official = proceeding(key).get("publicacion_oficial", {})
    return {action: official[action] for action in ACTIONS if action in official}


def mentions(article):
    for key, entry in catalog().items():
        official = published(key)
        if not official and article in entry["articulos"]:
            yield "Appendix", entry["publicacion"], key, None, entry["fuente"]
        for action, articles in official.items():
            if article in articles:
                source = proceeding(key)["publicacion_oficial"]["fuente"]
                yield "Publication", entry["publicacion"], key, action, source


def units(key):
    return [unit for unit, _ in constitution.units_of_act(key)]


def ordinary_laws():
    acts = compilation.acts()
    return {vote for key, data in proceedings().items() if acts[key]["clase"] != "reforma" for vote in data["votaciones"]}


def check_scope(key, entry):
    reached = set(units(key))
    printed = set(entry["articulos"])
    if printed - reached:
        raise ValueError(f"articles of the appendix without a version of {key}: {sorted(printed - reached)}")

    official = {article for articles in published(key).values() for article in articles}
    articles = {unit for unit in reached if unit[0].isdigit()}
    if official and official != articles:
        raise ValueError(f"the official publication of {key} differs from the corpus: {sorted(official ^ articles)}")


def check_proceeding(key, entry):
    data = proceeding(key)
    require_https(data["fuente_proyectos"])
    if not data["proyectos"] or not data["votaciones"]:
        raise ValueError(f"reform without a bill or without a vote: {key}")

    records = [votes.vote(vote) for vote in data["votaciones"]]
    dates = [record["fecha"] for record in records]
    if dates != sorted(dates) or dates[-1] >= entry["publicacion"]:
        raise ValueError(f"votes out of order or later than the publication: {key}")

    if lacks_rounds(records) and "referendo" not in data and not data.get("brechas"):
        raise ValueError(f"reform without its two votes and without a declared gap: {key}")
    if "referendo" in data:
        check_referendum(key, data["referendo"])


def lacks_rounds(records):
    """Without a referendum, each chamber approves the reform in two rounds."""
    approved = {
        (record.get("camara"), record["etapa"])
        for record in records
        if record["resultado"] == "aprobado" and record["etapa"] in votes.ROUNDS
    }
    rounds = Counter(chamber for chamber, _ in approved)
    return any(rounds[chamber] < 2 for chamber in votes.chambers_on(records[-1]["fecha"]))


def check_referendum(key, referendum):
    require_https(referendum["fuente"])
    date.fromisoformat(referendum["fecha"])
    if (referendum["resultado"] == "aprobado") != (referendum["si"] > referendum["no"]):
        raise ValueError(f"result of the referendum incompatible with the votes: {key}")


def check_bills(key):
    data = proceeding(key)
    if data["periodo"] != "2021-2026":
        return 0
    register = bills.by_number("2021")
    missing = [number for number in data["proyectos"] if int(number) not in register]
    if missing:
        raise ValueError(f"bills of {key} missing from the register of Congress: {missing}")
    return len(data["proyectos"])


def check():
    if catalog().keys() != proceedings().keys():
        raise ValueError("the catalog of proceedings does not cover the reforms of the appendix")
    for key, entry in catalog().items():
        require_https(entry["fuente"])
        if entry["publicacion"] != compilation.acts()[key]["publicacion"]:
            raise ValueError(f"different publication date in the catalog: {key}")
        check_scope(key, entry)
        check_proceeding(key, entry)
        check_bills(key)

    linked = {vote for data in proceedings().values() for vote in data["votaciones"]}
    linked |= {vote for record in bills.bill_records().values() for vote in record.get("votaciones", ())}
    if linked != votes.catalog().keys():
        raise ValueError(f"votes without a reform or a bill: {sorted(votes.catalog().keys() ^ linked)}")
    return len(catalog())
