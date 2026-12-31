#!/usr/bin/env python3
"""Contrasta una norma con la publicación de cada acto que le dio texto, y la da por verificada si nada queda por decidir.

La lista de publicaciones sale de los actos que cita la norma. Si falta archivar una, no escribe nada:
`registrar-fuente.py publicacion` la archiva. Lo que queda por decidir se imprime con su unidad.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import carpeta, compilacion, contraste, fuentes
from leyes.corpus import ROOT, a_json

CLASES = {"ley": "ley", "dleg": "decreto-legislativo", "dl": "decreto-ley"}
OFICIALES = ("elperuano", "congreso", "tc")


def acto_propio(clave):
    """El acto que publicó la norma: `pe-ley-canon-ley-27506` salió como `ley-27506`."""
    clase, numero = re.search(r"-(ley|dleg|dl)-(\d+)$", clave).groups()
    return f"{CLASES[clase]}-{numero}"


def actos_que_dan_texto(clave):
    dan = {parrafo.acto for unidad in compilacion.lectura(clave).unidades for parrafo in unidad.parrafos if parrafo.acto}
    return [acto_propio(clave), *sorted(dan - {clave, acto_propio(clave)})]


def publicacion(acto):
    """La clave de la fuente archivada del acto. Una sentencia se archiva por su número: `exp-00005-2013`."""
    expediente = re.match(r"expediente-(\d+)-(\d{4})", acto)
    archivo = f"exp-{expediente[1]:0>5}-{expediente[2]}" if expediente else acto
    for editor in OFICIALES:
        if (ROOT / "fuentes" / editor / f"{archivo}.json").exists():
            return f"{editor}-{archivo}"
    return publicacion_de_la_fuente(acto)


def publicacion_de_la_fuente(acto):
    """Un acto que el diario no publica aparte, como el fin de un decreto temporal, se lee en la fuente que declara."""
    direccion = compilacion.actos().get(acto, {}).get("fuente")
    return next((clave for clave, ficha in fuentes.indice().items() if ficha["url"] == direccion), None)


def verificar(clave):
    """Escribe la ficha con su contraste y devuelve las diferencias por decidir y las anotaciones por revisar."""
    publicaciones = {acto: publicacion(acto) for acto in actos_que_dan_texto(clave)}
    faltan = [acto for acto, archivada in publicaciones.items() if not archivada]
    if faltan:
        raise ValueError(f"{clave}: falta archivar {', '.join(faltan)}")

    ficha = compilacion.instrumento(clave)
    fes_de_erratas = filter(None, (publicacion(f"fe-de-erratas-{acto}") for acto in publicaciones))
    ficha["contraste"] = {"publicaciones": [*publicaciones.values(), *fes_de_erratas]}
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
