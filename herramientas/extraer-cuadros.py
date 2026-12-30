#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["pdfplumber==0.11.11"]
# ///
"""Cuadros con líneas de un PDF: cada fila en una línea, con sus celdas separadas por « | ».

Una celda vacía queda entre dos barras. Una fila que sigue en otra página sale partida en dos líneas.
"""

import argparse
import re
from pathlib import Path

import pdfplumber

LIGADURA = re.compile(r"(?<=f[il]) (?=[a-záéíóúñ])")
"""La fuente del diario separa las letras «fi» y «fl» del resto de la palabra."""
CORTE = re.compile(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])")


def limpiar(celda):
    texto = " ".join((celda or "").split())
    return CORTE.sub("", LIGADURA.sub("", texto))


def filas(ruta, primera, ultima):
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages[primera - 1:ultima]:
            for cuadro in pagina.extract_tables():
                for celdas in cuadro:
                    yield " | ".join(map(limpiar, celdas)).strip()
            pagina.close()


def leer_opciones():
    lector = argparse.ArgumentParser(description=__doc__)
    lector.add_argument("pdf", type=Path)
    lector.add_argument("--paginas", required=True, help="primera y última, como 74-85")
    return lector.parse_args()


def main():
    opciones = leer_opciones()
    primera, ultima = map(int, opciones.paginas.split("-"))
    print("\n".join(filas(opciones.pdf, primera, ultima)))


if __name__ == "__main__":
    main()
