import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import expedientes
from leyes.corpus import ROOT, a_json


def main():
    analizador = argparse.ArgumentParser(description="Incorporar al catálogo los expedientes escritos a mano, uno por ley.")
    analizador.add_argument("directorio", type=Path, help="Carpeta con un archivo ley-NNNNN.json por ley.")
    directorio = analizador.parse_args().directorio

    leidos = {ruta.stem: json.loads(ruta.read_text(encoding="utf-8")) for ruta in sorted(directorio.glob("ley-*.json"))}
    anteriores = expedientes.catalogo()
    unidos = dict(sorted((anteriores | leidos).items()))
    try:
        expedientes.revisar(unidos)
    except (KeyError, ValueError) as error:
        sys.exit(f"Error: {error}")

    (ROOT / expedientes.ARCHIVO).write_text(a_json(unidos), encoding="utf-8")
    cambiados = sum(anteriores.get(ley) != registro for ley, registro in leidos.items())
    print(f"Leyes vinculadas: {len(unidos)}. Cambios: {cambiados}.", file=sys.stderr)


if __name__ == "__main__":
    main()
