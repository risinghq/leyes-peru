#!/usr/bin/env python3
"""Contrasta una norma con la publicación de cada acto que le dio texto, y la da por verificada si nada queda por decidir.

La lista de publicaciones sale de los actos que cita la norma, más las de `otras_publicaciones`. Si falta archivar una, no escribe nada:
`reunir-publicaciones.py` la archiva. Lo que queda por decidir se imprime con su unidad.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import carpeta, compilacion, contraste, publicaciones


def verificar(clave):
    """Escribe la ficha con su contraste y devuelve las diferencias por decidir y las anotaciones por revisar."""
    archivadas = {acto: publicaciones.archivada(acto) for acto in publicaciones.parrafos_por_acto(clave)}
    sin_publicacion = contraste.actos_sin_publicacion(clave)
    faltan = [acto for acto, archivada in archivadas.items() if not archivada and acto not in sin_publicacion]
    if faltan:
        raise ValueError(f"{clave}: falta archivar {', '.join(faltan)}")

    ficha = compilacion.instrumento(clave)
    fes_de_erratas = filter(None, (publicaciones.archivada(f"fe-de-erratas-{acto}") for acto in archivadas))
    otras = ficha.get("contraste", {}).get("otras_publicaciones", [])
    ficha["contraste"] = {"publicaciones": [*filter(None, archivadas.values()), *fes_de_erratas, *otras]}
    if otras:
        ficha["contraste"]["otras_publicaciones"] = otras
    if sin_publicacion:
        ficha["contraste"]["sin_publicacion"] = sin_publicacion
    decididas = contraste.decisiones(clave)
    pendientes = [diferencia for diferencia, decision in zip(contraste.diferencias(clave), decididas) if not decision]
    pendientes += [(anotacion.unidad, f"{anotacion.motivo}: {anotacion.anotacion}") for anotacion in compilacion.lectura(clave).por_revisar]

    ficha["estado"] = "en revisión" if pendientes else "verificado"
    orden = ("titulo", "estado", "desde", "contraste")
    ordenada = {campo: ficha[campo] for campo in (*orden, *(campo for campo in ficha if campo not in orden)) if campo in ficha}
    carpeta.guardar_ficha(clave, ordenada)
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
