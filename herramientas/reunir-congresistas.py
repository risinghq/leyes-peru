"""Propone en catalogo/congresistas.json los miembros de cada período que aún no los tiene, según las hojas leídas."""

import argparse
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import lectura_hojas

from leyes import congresistas, hojas
from leyes.corpus import ROOT, a_json
from leyes.votaciones import identidad

PARECIDO = 0.84
APARICIONES = 3
INICIAL = re.compile(r", \w\.?$")


def parecido(uno, otro):
    return SequenceMatcher(None, identidad(uno), identidad(otro), autojunk=False).ratio()


def lecturas(directorio):
    """Los nombres de cada página que trae una tabla completa, por período."""
    pasos = {hojas.documento(paso["fuente"]): paso for _, paso in hojas.pasos_con_recuento()}
    for ruta in sorted(directorio.glob("*.tsv")):
        paso = pasos.get(ruta.stem.rsplit("-", 1)[0])
        with ruta.open(encoding="utf-8", newline="") as flujo:
            nombres = {fila.nombre for fila in lectura_hojas.leer(flujo)}
        if paso and len(nombres) >= 110:
            yield congresistas.relacion(paso["fecha"], paso.get("camara")), nombres


def reunir(paginas):
    """Un nombre por congresista: la escritura más repetida. Dos parecidos en una misma hoja son dos personas.

    Las hojas de 2006 y 2007 solo imprimen la inicial: vale el nombre completo que otras hojas dan a esos apellidos.
    """
    apariciones = Counter(nombre for nombres in paginas for nombre in nombres)
    juntos = Counter(
        par for nombres in paginas for par in combinations(sorted(n for n in nombres if apariciones[n] >= APARICIONES), 2)
    )
    elegidos = []
    for nombre, veces in sorted(apariciones.items(), key=lambda par: (-par[1], par[0])):
        if veces < APARICIONES:
            break
        misma = [
            otro for otro in elegidos if parecido(nombre, otro) >= PARECIDO and juntos[tuple(sorted((nombre, otro)))] < 2
        ]
        if not misma:
            elegidos.append(nombre)
    completos = Counter(identidad(nombre.partition(",")[0]) for nombre in elegidos if not INICIAL.search(nombre))
    return sorted(
        (n for n in elegidos if not INICIAL.search(n) or completos[identidad(n.partition(",")[0])] != 1), key=identidad
    )


def main():
    analizador = argparse.ArgumentParser(description="Proponer la relación de congresistas de los períodos que aún no la tienen.")
    analizador.add_argument("directorio", type=Path, help="Carpeta con las lecturas de tesseract, en TSV.")
    paginas = defaultdict(list)
    for periodo, nombres in lecturas(analizador.parse_args().directorio):
        paginas[periodo].append(nombres)

    nuevos = sorted(paginas.keys() - congresistas.catalogo().keys())
    propuestos = {periodo: {nombre: [] for nombre in reunir(paginas[periodo])} for periodo in nuevos}
    (ROOT / congresistas.ARCHIVO).write_text(a_json(congresistas.catalogo() | propuestos), encoding="utf-8")
    for periodo, nombres in propuestos.items():
        print(f"{periodo}: {len(nombres)} congresistas en {len(paginas[periodo])} páginas.", file=sys.stderr)


if __name__ == "__main__":
    main()
