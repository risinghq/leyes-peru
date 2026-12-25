import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import date
from difflib import unified_diff
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTICLE_ID = re.compile(r"[0-9]+(?:-[A-Z]+)?")
ARTICLE_HEADING = re.compile(r"^## Artículo ([0-9]+(?:-[A-Z]+)?)\s*$")
PROPOSAL_FIELDS = ("proyecto", "presentacion", "estado", "titulo")
PROPOSAL_ID = re.compile(r"([0-9]+)[/-]")
PROPOSAL_PORTAL = "https://wb2server.congreso.gob.pe/spley-portal/#/expediente"


def records(directory):
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((ROOT / directory).glob("*.json"))
    }


def source_url(record):
    url = record["fuente"]
    if not url.startswith("https://"):
        raise ValueError(f"fuente sin URL HTTPS: {url}")
    return url


def article_versions(article):
    if not ARTICLE_ID.fullmatch(article):
        raise ValueError(f"identificador de artículo inválido: {article}")

    directory = ROOT / "versiones" / "constitucion" / "1993" / article
    index = directory / "indice.json"
    if not index.is_file():
        raise ValueError(f"artículo fuera de la cobertura: {article}")

    versions = json.loads(index.read_text(encoding="utf-8"))
    dates = [date.fromisoformat(version["desde"]) for version in versions]
    if not dates or dates != sorted(set(dates)):
        raise ValueError(f"fechas vacías, duplicadas o fuera de orden: {article}")

    for version in versions:
        source_url(version)
        if version.get("estado") == "derogado":
            version["texto"] = None
            continue

        filename = f'{version["desde"]}.md'
        version["texto"] = (directory / filename).read_text(encoding="utf-8")
        if not version["texto"].startswith(f"# Artículo {article}\n"):
            raise ValueError(f"encabezado de artículo inválido: {filename}")

    return versions


def version_at(versions, day):
    for version in reversed(versions):
        if date.fromisoformat(version["desde"]) <= day:
            return version
    return None


def display_text(article, version):
    if version["texto"] is not None:
        return version["texto"]

    return (
        f'# Artículo {article}\n\n'
        f'Derogado desde {version["desde"]} por '
        f'[{version["reforma"]}]({version["fuente"]}).\n'
    )


def article_paths():
    return sorted((ROOT / "versiones/constitucion/1993").glob("*/indice.json"))


def dated_texts(day):
    for index in article_paths():
        article = index.parent.name
        version = version_at(article_versions(article), day)
        if version is not None and version["texto"] is not None:
            yield article, version["texto"]


def edition_text(edition):
    if edition not in records("ediciones"):
        raise ValueError(f"edición fuera de la cobertura: {edition}")
    return (ROOT / "ediciones" / f"{edition}.md").read_text(encoding="utf-8")


def edition_articles(document):
    articles = {}
    article = None
    for line in document.splitlines(keepends=True):
        if line.startswith(("## ", "# ")):
            heading = ARTICLE_HEADING.fullmatch(line)
            article = heading[1] if heading else None
            if article is not None:
                if article in articles:
                    raise ValueError(f"artículo duplicado en la edición: {article}")
                articles[article] = []
        elif article is not None:
            articles[article].append(line)

    return {article: "".join(lines).strip() for article, lines in articles.items()}


def validate_editions():
    editions = records("ediciones")
    if not editions:
        raise ValueError("el corpus no contiene ediciones constitucionales")
    for identifier, edition in editions.items():
        source_url(edition)
        document = edition_text(identifier)
        articles = edition_articles(document)
        expected = {str(i) for i in range(1, 207)} | set(edition["articulos_adicionales"])
        if articles.keys() != expected or not all(articles.values()):
            missing = sorted(expected - articles.keys())
            extra = sorted(articles.keys() - expected)
            raise ValueError(f"artículos incompletos en {identifier}: faltan {missing}, sobran {extra}")
        for section in edition["secciones"]:
            if section not in document.splitlines():
                raise ValueError(f"sección ausente en {identifier}: {section}")
        print(f"Edición {identifier}. Artículos: {len(articles)}.")


def compare_editions(article, before, after):
    old = edition_articles(edition_text(before))
    new = edition_articles(edition_text(after))
    if article not in old and article not in new:
        raise ValueError(f"artículo ausente de ambas ediciones: {article}")
    differences = unified_diff(
        old.get(article, "").splitlines(),
        new.get(article, "").splitlines(),
        fromfile=f"{before}/{article}",
        tofile=f"{after}/{article}",
        lineterm="",
    )
    for line in differences:
        print(line)


def foundational_catalog():
    path = ROOT / "catalogo/fundacionales.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    items = {record["id"]: record for record in catalog["records"]}
    if not items or len(items) != len(catalog["records"]):
        raise ValueError("catálogo de normas vacío o con identificadores duplicados")
    return items


def foundational_text(record):
    expected = f'ediciones/fundacionales/{record["id"]}.txt'
    if record["location"] != expected:
        raise ValueError(f'ubicación inválida: {record["id"]}')
    return (ROOT / expected).read_text(encoding="utf-8")


def show_foundational(identifier, query):
    catalog = foundational_catalog()
    if identifier is None:
        if query is not None:
            search(query, ((key, foundational_text(record)) for key, record in catalog.items()))
            return
        for key, record in catalog.items():
            print(f'{key}\t{record["title"]}\t{record["source"]["text_cutoff_date"]}')
        return

    if identifier not in catalog:
        raise ValueError(f"norma fuera de la cobertura: {identifier}")
    record = catalog[identifier]
    source = record["source"]
    print(f'{record["title"]} · {source["text_cutoff_date"]} · {source["url"]}')
    body = foundational_text(record)
    if query is None:
        print(body, end="")
    else:
        search(query, [(identifier, body)])


def validate_foundational():
    for identifier, record in foundational_catalog().items():
        if not re.fullmatch(r"[a-z0-9-]+", identifier):
            raise ValueError(f"identificador de norma inválido: {identifier}")
        source = record["source"]
        source_url({"fuente": source["url"]})
        date.fromisoformat(source["text_cutoff_date"])
        body = foundational_text(record)
        if not body.strip() or "\ufffd" in body:
            raise ValueError(f"transcripción ilegible: {identifier}")


def search(query, texts):
    needle = query.casefold()
    for article, body in texts:
        for line in body.splitlines():
            if needle in line.casefold():
                print(f"{article}\t{line}")


def proposal_rows(period):
    path = ROOT / "proyectos" / f"registro-{period}.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != PROPOSAL_FIELDS:
            raise ValueError(f"encabezado de registro inválido: {path.name}")
        yield from reader


def proposal_periods():
    path = ROOT / "catalogo/proyectos.json"
    return json.loads(path.read_text(encoding="utf-8"))["periodos"]


def show_proposals(query, state, period):
    periods = proposal_periods()
    selected = [str(period)] if period is not None else periods
    for year in selected:
        if year not in periods:
            raise ValueError(f"período fuera de la cobertura: {year}")
        for row in proposal_rows(year):
            if state and row["estado"].casefold() != state.casefold():
                continue
            project = row["proyecto"]
            if query.casefold() not in f'{project} {row["titulo"]}'.casefold():
                continue
            number = int(PROPOSAL_ID.match(project)[1])
            link = f"{PROPOSAL_PORTAL}/{year}/{number}" if year == "2021" else f"{PROPOSAL_PORTAL}/search"
            print(f'{project}\t{row["presentacion"]}\t{row["estado"]}\t{row["titulo"]}\t{link}')


def validate_proposal_registers():
    for period, snapshot in proposal_periods().items():
        date.fromisoformat(snapshot["captura"])
        proposals = set()
        for row in proposal_rows(period):
            identifier = row["proyecto"]
            date.fromisoformat(row["presentacion"])
            if not PROPOSAL_ID.match(identifier) or identifier in proposals or not row["estado"] or not row["titulo"]:
                raise ValueError(f"registro de proyecto incompleto o duplicado: {identifier}")
            proposals.add(identifier)
        if len(proposals) != snapshot["registros"]:
            raise ValueError(f"total de proyectos distinto del publicado para {period}")
        print(f"Registro de proyectos {period}. Expedientes: {len(proposals)}.")


def show_vote(vote_id, vote):
    print(f'\n{vote["fecha"]} · {vote["organo"]} · {vote["etapa"]} · {vote["resultado"]}')
    print(vote["texto"])
    print(source_url(vote))
    for tally in vote["recuentos"]:
        counts = ", ".join(
            f"{label.replace('_', ' ')} {count}"
            for label, count in tally.items()
            if label not in {"alcance", "fuente"}
        )
        print(f'  {tally["alcance"]} · {counts}')
        print(f'  {source_url(tally)}')

    if "nominal" in vote:
        print(f'  Registro nominal transcrito · votaciones/{vote_id}.csv')
        print(f'  {source_url(vote["nominal"])}')
    elif "fuente_nominal" in vote:
        print(f'  Registro nominal en PDF · {vote["fuente_nominal"]}')

    if "constancias" in vote:
        confirmations = vote["constancias"]
        print(f'  Constancias a favor · {", ".join(confirmations["favor"])}')
        print(f'  {source_url(confirmations)}')


def reform_catalog():
    catalog = json.loads((ROOT / "catalogo/reformas.json").read_text(encoding="utf-8"))
    return {
        f'ley-{entry["id"]}': {"fuente": source_url(catalog), **entry}
        for entry in catalog["reformas"]
    }


def list_reforms(article):
    detailed = records("reformas")
    for identifier, entry in reform_catalog().items():
        if article and article not in entry["articulos"]:
            continue
        evidence = "votaciones registradas" if identifier in detailed else "apéndice"
        print(f'{entry["publicacion"]}\t{identifier}\t{entry["titulo"]}\t{evidence}')


def show_reform(reform_id):
    reform = records("reformas").get(reform_id)
    if reform is None:
        entry = reform_catalog().get(reform_id)
        if entry is None:
            raise ValueError(f"reforma fuera de la cobertura: {reform_id}")
        print(entry["titulo"])
        print(f'Publicación · {entry["publicacion"]} · {source_url(entry)}')
        if entry["articulos"]:
            print(f'Artículos que menciona el apéndice · {", ".join(entry["articulos"])}')
        if "nota" in entry:
            print(entry["nota"])
        return

    print(reform["titulo"])
    print(f'Publicación · {reform["publicacion"]} · {source_url(reform)}')
    if "articulos_afectados" in reform:
        print("\nArtículos afectados según la publicación")
        for action, articles in reform["articulos_afectados"].items():
            print(f'  {action}: {", ".join(articles)}')
        print(reform["alcance"])
    print("\nArtículos cubiertos por el corpus")
    for index in article_paths():
        article = index.parent.name
        for version in article_versions(article):
            if version.get("reforma") == reform_id:
                status = version.get("estado", "modificado")
                print(f'  {article} · {status} · {version["desde"]}')

    votes = records("votaciones")
    for vote_id in reform["votaciones"]:
        show_vote(vote_id, votes[vote_id])


def show_history(article):
    if not ARTICLE_ID.fullmatch(article):
        raise ValueError(f"identificador de artículo inválido: {article}")

    seen = False
    for identifier, edition in records("ediciones").items():
        if article in edition_articles(edition_text(identifier)):
            print(f'Edición\t{identifier}\t{source_url(edition)}')
            seen = True

    detailed = records("reformas")
    for identifier, entry in reform_catalog().items():
        if identifier not in detailed and article in entry["articulos"]:
            print(f'Apéndice\t{entry["publicacion"]}\t{identifier}\t{source_url(entry)}')
            seen = True

    for reform_id, reform in detailed.items():
        for action, affected in reform.get("articulos_afectados", {}).items():
            if article in affected:
                print(f'Publicación\t{reform["publicacion"]}\t{reform_id}\t{action}\t{source_url(reform)}')
                seen = True

    if any(index.parent.name == article for index in article_paths()):
        for version in article_versions(article):
            status = f'\t{version["estado"]}' if "estado" in version else ""
            print(f'{version["desde"]}\t{version.get("reforma", "base")}\t{version["fuente"]}{status}')
        seen = True

    if not seen:
        raise ValueError(f"artículo fuera de la cobertura: {article}")


def validate_vote(vote_id, vote):
    source_url(vote)
    date.fromisoformat(vote["fecha"])
    for tally in vote["recuentos"]:
        source_url(tally)
    if "constancias" in vote:
        source_url(vote["constancias"])

    nominal = vote.get("nominal")
    if nominal is None:
        return

    source_url(nominal)
    path = ROOT / "votaciones" / f"{vote_id}.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["name", "vote"]:
            raise ValueError(f"encabezado nominal inválido: {path.name}")
        rows = list(reader)

    names = {row["name"].strip().casefold() for row in rows}
    if "" in names or len(names) != len(rows):
        raise ValueError(f"nombres vacíos o duplicados: {path.name}")

    tally = Counter(row["vote"] for row in rows)
    if tally != Counter(nominal["recuento"]):
        raise ValueError(f"el recuento nominal no coincide: {path.name}")


def validate():
    validate_editions()
    validate_foundational()
    validate_proposal_registers()
    reforms = records("reformas")
    votes = records("votaciones")
    catalog = reform_catalog()

    for identifier, entry in catalog.items():
        source_url(entry)
        date.fromisoformat(entry["publicacion"])
        if any(not ARTICLE_ID.fullmatch(article) for article in entry["articulos"]):
            raise ValueError(f"artículos inválidos en el catálogo: {identifier}")
        if identifier in reforms and entry["publicacion"] != reforms[identifier]["publicacion"]:
            raise ValueError(f"fecha de publicación distinta en el catálogo: {identifier}")
    print(f"Apéndice constitucional. Reformas: {len(catalog)}.")

    for reform in reforms.values():
        source_url(reform)
        date.fromisoformat(reform["publicacion"])
        affected = [
            article
            for articles in reform.get("articulos_afectados", {}).values()
            for article in articles
        ]
        if len(set(affected)) != len(affected) or any(
            not ARTICLE_ID.fullmatch(article) for article in affected
        ):
            raise ValueError(f'artículos afectados inválidos: {reform["id"]}')
        for vote in reform["votaciones"]:
            if vote not in votes:
                raise ValueError(f"votación sin registro: {vote}")

    for vote_id, vote in votes.items():
        validate_vote(vote_id, vote)

    for proposal in records("proyectos").values():
        source_url(proposal)
        if date.fromisoformat(proposal["resultado_fecha"]) < date.fromisoformat(proposal["presentacion"]):
            raise ValueError("resultado anterior a la presentación del proyecto")

    articles = article_paths()
    if not articles:
        raise ValueError("el corpus no contiene artículos")

    for index in articles:
        article = index.parent.name
        versions = article_versions(article)
        if versions[0]["texto"] is None:
            raise ValueError(f"derogación sin texto anterior: {article}")
        for position, version in enumerate(versions):
            if version.get("estado") == "incorporado" and position:
                raise ValueError(f"incorporación posterior a la primera versión: {article}")
            if position == 0 and version.get("estado") != "incorporado":
                continue

            reform = reforms[version["reforma"]]
            if version["desde"] < reform["publicacion"]:
                raise ValueError(f"vigencia anterior a la publicación: {article}")

        current = ROOT / "normas/constitucion/1993/articulos" / f"{article}.md"
        if current.read_text(encoding="utf-8") != display_text(article, versions[-1]):
            raise ValueError(f"texto consolidado distinto de su última versión: {article}")

    print(f"Corpus válido. Artículos: {len(articles)}. Reformas: {len(reforms)}. Votaciones: {len(votes)}.")


def main():
    parser = argparse.ArgumentParser(description="Consultar el corpus constitucional del Perú.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="Validar el corpus y sus referencias.")

    edition = commands.add_parser("edicion", help="Listar ediciones o leer una edición completa.")
    edition.add_argument("identificador", nargs="?")

    comparison = commands.add_parser("comparar", help="Comparar un artículo entre dos ediciones.")
    comparison.add_argument("articulo")
    comparison.add_argument("anterior")
    comparison.add_argument("posterior")

    foundational = commands.add_parser("norma", help="Consultar las compilaciones fundacionales.")
    foundational.add_argument("identificador", nargs="?")
    foundational.add_argument("--buscar")

    proposals = commands.add_parser("proyectos", help="Buscar proyectos en los registros del Congreso.")
    proposals.add_argument("consulta", nargs="?", default="")
    proposals.add_argument("--estado")
    proposals.add_argument("--periodo", type=int)

    for command, argument in [("ver", "articulo"), ("buscar", "consulta")]:
        subparser = commands.add_parser(command)
        subparser.add_argument(argument)
        selection = subparser.add_mutually_exclusive_group()
        selection.add_argument("--fecha", type=date.fromisoformat)
        selection.add_argument("--edicion")
    history = commands.add_parser("historial")
    history.add_argument("articulo")
    catalog = commands.add_parser("reformas", help="Listar reformas del apéndice del Congreso.")
    catalog.add_argument("--articulo")
    reform = commands.add_parser("reforma", help="Consultar la publicación, los artículos y las votaciones.")
    reform.add_argument("identificador")

    args = parser.parse_args()
    try:
        if args.command == "check":
            validate()
        elif args.command == "edicion":
            if args.identificador:
                print(edition_text(args.identificador), end="")
            else:
                for identifier, record in records("ediciones").items():
                    print(f'{identifier}\t{record["titulo"]}\t{source_url(record)}')
        elif args.command == "comparar":
            compare_editions(args.articulo, args.anterior, args.posterior)
        elif args.command == "norma":
            show_foundational(args.identificador, args.buscar)
        elif args.command == "proyectos":
            show_proposals(args.consulta, args.estado, args.periodo)
        elif args.command in {"ver", "buscar"} and args.edicion:
            articles = edition_articles(edition_text(args.edicion))
            if args.command == "buscar":
                search(args.consulta, articles.items())
            else:
                if args.articulo not in articles:
                    raise ValueError(f"artículo ausente de la edición: {args.articulo}")
                print(f"# Artículo {args.articulo}\n\n{articles[args.articulo]}")
        elif args.command == "ver":
            versions = article_versions(args.articulo)
            version = version_at(versions, args.fecha or date.today())
            if version is not None:
                print(display_text(args.articulo, version), end="")
            elif versions[0].get("estado") == "incorporado":
                first = versions[0]
                print(f'Artículo {args.articulo} incorporado desde {first["desde"]} por {first["reforma"]}.')
            else:
                raise ValueError(f"fecha anterior a la cobertura del artículo {args.articulo}")
        elif args.command == "buscar":
            search(args.consulta, dated_texts(args.fecha or date.today()))
        elif args.command == "reforma":
            show_reform(args.identificador)
        elif args.command == "reformas":
            list_reforms(args.articulo)
        else:
            show_history(args.articulo)
    except (KeyError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
