#!/usr/bin/env python3
"""Retira de contraste.json las decisiones que ya no hacen falta.

Sobran cuando el lector mejora y la diferencia desaparece, o cuando una regla la decide.
Muestra cada una antes de retirarla: si la diferencia cambió de texto, hay que decidirla de nuevo.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import carpeta, contraste
from leyes.corpus import ROOT, a_json


def hace_falta(decision, pendientes):
    return any(
        unidad == decision["unidad"] and texto.startswith(decision["empieza"])
        for unidad, texto in pendientes
    )


def pendientes(clave):
    """Las diferencias que esperan una decisión registrada."""
    distintos = contraste.diferencias(clave)
    por_regla = contraste.decididas_por_regla(clave, distintos)
    return [diferencia for lugar, diferencia in enumerate(distintos) if lugar not in por_regla]


def podar(clave):
    """Guarda las decisiones que hacen falta y devuelve las demás."""
    decisiones = carpeta.lista(clave, "contraste")
    if not decisiones:
        return []
    esperan = pendientes(clave)
    utiles = [decision for decision in decisiones if hace_falta(decision, esperan)]
    sobrantes = [decision for decision in decisiones if decision not in utiles]
    if not sobrantes:
        return []

    archivo = ROOT / carpeta.ruta(clave, "contraste")
    if utiles:
        archivo.write_text(a_json(utiles), encoding="utf-8")
    else:
        archivo.unlink()
    return sobrantes


def main():
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("claves", nargs="+", metavar="CLAVE")

    for clave in analizador.parse_args().claves:
        for decision in podar(clave):
            print(f"{clave}: {decision['unidad']}, {decision['clase']}, «{decision['empieza']}»")


if __name__ == "__main__":
    main()
