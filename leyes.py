import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTICLE_ID = re.compile(r"[0-9]+(?:-[A-Z]+)?")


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


def search(query, day):
    needle = query.casefold()
    for index in article_paths():
        article = index.parent.name
        version = version_at(article_versions(article), day)
        if version is None or version["texto"] is None:
            continue

        for line in version["texto"].splitlines():
            if needle in line.casefold():
                print(f"{article}\t{line}")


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


def show_reform(reform_id):
    reform = records("reformas").get(reform_id)
    if reform is None:
        raise ValueError(f"reforma fuera de la cobertura: {reform_id}")

    print(reform["titulo"])
    print(f'Publicación · {reform["publicacion"]} · {source_url(reform)}')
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
    reforms = records("reformas")
    votes = records("votaciones")

    for reform in reforms.values():
        source_url(reform)
        date.fromisoformat(reform["publicacion"])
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
    for command, argument in [("ver", "articulo"), ("buscar", "consulta")]:
        subparser = commands.add_parser(command)
        subparser.add_argument(argument)
        subparser.add_argument("--fecha", type=date.fromisoformat, default=date.today())
    history = commands.add_parser("historial")
    history.add_argument("articulo")
    reform = commands.add_parser("reforma", help="Consultar la publicación, los artículos y las votaciones.")
    reform.add_argument("identificador")

    args = parser.parse_args()
    try:
        if args.command == "check":
            validate()
        elif args.command == "ver":
            versions = article_versions(args.articulo)
            version = version_at(versions, args.fecha)
            if version is not None:
                print(display_text(args.articulo, version), end="")
            elif versions[0].get("estado") == "incorporado":
                first = versions[0]
                print(f'Artículo {args.articulo} incorporado desde {first["desde"]} por {first["reforma"]}.')
            else:
                raise ValueError(f"fecha anterior a la cobertura del artículo {args.articulo}")
        elif args.command == "buscar":
            search(args.consulta, args.fecha)
        elif args.command == "reforma":
            show_reform(args.identificador)
        else:
            for version in article_versions(args.articulo):
                status = f'\t{version["estado"]}' if "estado" in version else ""
                print(f'{version["desde"]}\t{version.get("reforma", "base")}\t{version["fuente"]}{status}')
    except (KeyError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
