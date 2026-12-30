import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import expedientes
from leyes.corpus import guardar_registros


def main():
    analizador = argparse.ArgumentParser(description="Incorporar al catálogo los expedientes escritos a mano, uno por ley.")
    analizador.add_argument("directorio", type=Path, help="Carpeta con un archivo ley-NNNNN.json por ley.")
    directorio = analizador.parse_args().directorio

    leidos = {ruta.stem: json.loads(ruta.read_text(encoding="utf-8")) for ruta in sorted(directorio.glob("ley-*.json"))}
    unidos = expedientes.catalogo() | leidos
    try:
        expedientes.revisar(unidos)
    except (KeyError, ValueError) as error:
        sys.exit(f"Error: {error}")

    cambiados = guardar_registros(expedientes.DIRECTORIO, leidos)
    print(f"Leyes vinculadas: {len(unidos)}. Cambios: {cambiados}.", file=sys.stderr)


if __name__ == "__main__":
    main()
