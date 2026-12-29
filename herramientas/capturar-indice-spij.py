import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

import navegador

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import indice
from leyes.corpus import ROOT, a_json

PORTAL = "https://spij.minjus.gob.pe/spij-ext-web/#/detallenorma/"
ENLACES = (
    "JSON.stringify([...document.querySelectorAll('a[href*=detallenorma]')]"
    ".map(enlace => [enlace.getAttribute('href').replace(/\\/$/, '').split('/').pop(), enlace.textContent]))"
)


def enlaces_visibles():
    return json.loads(json.loads(navegador.navegar("eval", ENLACES)))


def capturar(materia, archivo):
    if not archivo.is_file():
        enlaces = navegador.capturar(PORTAL + materia, lambda lectura: lectura, enlaces_visibles)
        archivo.write_text(a_json(enlaces), encoding="utf-8")
    return json.loads(archivo.read_text(encoding="utf-8"))


def escribir(ruta, filas):
    with ruta.open("w", encoding="utf-8", newline="") as flujo:
        escritor = csv.DictWriter(flujo, indice.CAMPOS, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def main():
    analizador = argparse.ArgumentParser(description="Actualizar el índice de legislación por materia del SPIJ.")
    analizador.add_argument("capturas", type=Path, help="directorio con un archivo por materia; no relee los que ya están")
    capturas = analizador.parse_args().capturas
    capturas.mkdir(parents=True, exist_ok=True)

    catalogo = indice.catalogo()
    por_materia = {clave: capturar(clave, capturas / f"{clave}.json") for clave in catalogo["materias"]}
    filas = list(indice.reunir(por_materia))

    escribir(ROOT / catalogo["archivo"], filas)
    nuevo = catalogo | {"captura": date.today().isoformat(), "registros": len(filas)}
    (ROOT / "catalogo/indice-spij.json").write_text(a_json(nuevo), encoding="utf-8")
    print(f"Materias: {len(por_materia)}. Normas: {len(filas)}.", file=sys.stderr)


if __name__ == "__main__":
    main()
