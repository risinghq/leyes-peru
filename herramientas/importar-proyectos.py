import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen


SOURCE = "https://api.congreso.gob.pe/spley-portal-service/proyecto-ley/lista-con-filtro"
PAGE_SIZE = 100
FIELDS = ("proyecto", "presentacion", "estado", "titulo")


def fetch_page(period, page):
    request = Request(
        SOURCE,
        data=json.dumps({
            "perParId": period,
            "pageSize": PAGE_SIZE,
            "page": page,
            "rowStart": (page - 1) * PAGE_SIZE,
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=40) as response:
        payload = json.load(response)
    if payload["code"] != 200:
        raise ValueError(f"SPLEY rechazó la página {page}: {payload['message']}")
    return payload["data"]


def download(period):
    first = fetch_page(period, 1)
    total = first["rowsTotal"]
    last = (total + PAGE_SIZE - 1) // PAGE_SIZE
    rows = list(first["proyectos"])
    with ThreadPoolExecutor(max_workers=3) as pool:
        pages = pool.map(lambda page: fetch_page(period, page), range(2, last + 1))
        for batch in pages:
            if batch["rowsTotal"] != total:
                raise ValueError("El total de SPLEY cambió durante la descarga.")
            rows.extend(batch["proyectos"])

    if len(rows) != total or len({row["proyectoLey"] for row in rows}) != total:
        raise ValueError("La descarga contiene filas duplicadas o faltantes.")
    if any(row["perParId"] != period for row in rows):
        raise ValueError("La descarga incluye filas de otro período.")
    return sorted(rows, key=lambda row: row["pleyNum"])


def write_register(path, rows):
    temporary = path.with_suffix(".csv.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(FIELDS)
        for row in rows:
            writer.writerow((
                row["proyectoLey"],
                datetime.fromisoformat(row["fecPresentacion"]).date().isoformat(),
                row["desEstado"],
                " ".join(row["titulo"].split()),
            ))
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description="Descargar el registro de proyectos de SPLEY.")
    parser.add_argument("periodo", type=int)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    rows = download(args.periodo)
    write_register(args.destino, rows)
    print(f"SPLEY {args.periodo}: {len(rows)} proyectos en {args.destino}")


if __name__ == "__main__":
    main()
