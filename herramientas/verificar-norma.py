#!/usr/bin/env python3
"""Contrasta una norma con la publicación de cada acto que le dio texto, y la da por verificada si nada queda por decidir.

La lista de publicaciones sale de los actos que cita la norma. Si falta archivar una, no escribe nada:
`reunir-publicaciones.py` la archiva. Lo que queda por decidir se imprime con su unidad.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import carpeta, compilacion, contraste, publicaciones
from leyes.corpus import ROOT, a_json


def verificar(clave):
    """Escribe la ficha con su contraste y devuelve las diferencias por decidir y las anotaciones por revisar."""
    archivadas = {acto: publicaciones.archivada(acto) for acto in publicaciones.parrafos_por_acto(clave)}
    faltan = [acto for acto, archivada in archivadas.items() if not archivada]
    if faltan:
        raise ValueError(f"{clave}: falta archivar {', '.join(faltan)}")

    ficha = compilacion.instrumento(clave)
    fes_de_erratas = filter(None, (publicaciones.archivada(f"fe-de-erratas-{acto}") for acto in archivadas))
    ficha["contraste"] = {"publicaciones": [*archivadas.values(), *fes_de_erratas]}
    decididas = contraste.decisiones(clave)
    pendientes = [diferencia for diferencia, decision in zip(contraste.diferencias(clave), decididas) if not decision]
    pendientes += [(anotacion.unidad, f"{anotacion.motivo}: {anotacion.anotacion}") for anotacion in compilacion.lectura(clave).por_revisar]

    ficha["estado"] = "en revisión" if pendientes else "verificado"
    orden = ("titulo", "estado", "desde", "contraste")
    ordenada = {campo: ficha[campo] for campo in (*orden, *(campo for campo in ficha if campo not in orden)) if campo in ficha}
    (ROOT / carpeta.ruta(clave, "ficha")).write_text(a_json(ordenada), encoding="utf-8")
    return pendientes


def main():
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("claves", nargs="+", metavar="CLAVE")

    for clave in analizador.parse_args().claves:
        pendientes = verificar(clave)
        print(f"{clave}: {f'{len(pendientes)} por decidir' if pendientes else 'verificada'}")
        for unidad, texto in pendientes:
            print(f"  {unidad} | {texto}")


if __name__ == "__main__":
    main()
