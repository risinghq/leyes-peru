import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import archivo

from leyes import vinculos
from leyes.corpus import ROOT


def main():
    argparse.ArgumentParser(
        description="Descargar qué proyecto publicó el Congreso como cada ley, según su archivo histórico."
    ).parse_args()

    filas = [
        (clave, *vinculo)
        for clave, vista in vinculos.vistas().items()
        for vinculo in archivo.descargar_vinculos(vista)
    ]
    with (ROOT / vinculos.ARCHIVO).open("w", encoding="utf-8", newline="") as flujo:
        escritor = csv.writer(flujo, lineterminator="\n")
        escritor.writerow(vinculos.CAMPOS)
        escritor.writerows(filas)
    print(f"Proyectos publicados como ley: {len(filas)}")


if __name__ == "__main__":
    main()
