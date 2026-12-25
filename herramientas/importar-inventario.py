import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import inventario
from leyes.corpus import ROOT, a_json


def descargar():
    with urlopen(inventario.catalogo()["fuente"], timeout=180) as respuesta:
        return json.load(respuesta)


def normalizar(fila):
    return {
        "id": str(fila["IdNorma"]),
        "titulo": " ".join(fila["Titulo"].split()),
        "norma": " ".join(fila["NroNorma"].split()),
        "materia": " ".join(fila["Materia"].split()),
    }


def escribir(ruta, filas):
    with ruta.open("w", encoding="utf-8", newline="") as flujo:
        escritor = csv.DictWriter(flujo, inventario.CAMPOS, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def main():
    analizador = argparse.ArgumentParser(description="Actualizar el inventario de normas del Diario Oficial.")
    analizador.add_argument("--captura", type=Path, help="Leer la respuesta del Diario Oficial desde un archivo.")
    captura = analizador.parse_args().captura

    recibidas = json.loads(captura.read_text(encoding="utf-8")) if captura else descargar()
    filas = sorted(map(normalizar, recibidas), key=lambda fila: int(fila["id"]))
    catalogo = inventario.catalogo()
    ruta = ROOT / catalogo["archivo"]
    cambios = list(inventario.comparar(inventario.filas() if ruta.is_file() else [], filas))
    if not filas:
        raise ValueError("el Diario Oficial devolvió un inventario vacío")

    escribir(ruta, filas)
    nuevo = catalogo | {"captura": date.today().isoformat(), "registros": len(filas)}
    (ROOT / "catalogo/inventario.json").write_text(a_json(nuevo), encoding="utf-8")
    for cambio in cambios:
        print("\t".join(cambio))
    print(f"Normas: {len(filas)}. Cambios: {len(cambios)}.", file=sys.stderr)


if __name__ == "__main__":
    main()
