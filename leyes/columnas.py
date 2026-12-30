"""Lectura de un cuadro que la edición imprime en columnas: cada renglón trae un trozo de varias celdas."""

import re

HUECO = re.compile(r"\s{3,}")
VIÑETA = re.compile(r"^([\"“]?(?:-|\d+\.))\s+")
NOTA = re.compile(r"\(\*\)[\s\S]*")
CELDA_COMPLETA = re.compile(r"[.”]$")


def leer_fila(renglones):
    """La primera celda, la de referencia y la última, cada una con sus trozos en orden.

    La extracción quita la sangría: un trozo suelto es de la última celda si la primera ya terminó.
    """
    primera, referencia, *ultima = HUECO.split(VIÑETA.sub(r"\1 ", renglones[0]))
    descripcion = [primera]
    for renglon in renglones[1:]:
        trozo, *otros = HUECO.split(renglon)
        if otros or trozo.startswith("(*)") or not CELDA_COMPLETA.search(descripcion[-1]):
            descripcion.append(trozo)
            ultima += otros
        else:
            ultima.append(trozo)
    return [NOTA.sub("", "\n".join(descripcion)), referencia, "\n".join(ultima)]


def en_filas(impreso, referencia):
    """El impreso con cada fila en un párrafo de celdas separadas por barras.

    `referencia` es la expresión de la columna del medio, que solo figura en el primer renglón de una fila.
    """
    inicio = re.compile(rf"\S\s{{3,}}(?:{referencia})[”\"]?(?:\s{{3,}}|$)")
    parrafos, fila = [], []

    def cerrar():
        if fila:
            parrafos.append("\n" + " | ".join(leer_fila(fila)) + "\n")
            fila.clear()

    for renglon in impreso.split("\n"):
        if inicio.search(renglon):
            cerrar()
            fila.append(renglon)
        elif fila and renglon.strip():
            fila.append(renglon)
        else:
            cerrar()
            parrafos.append(renglon)
    cerrar()
    return "\n".join(parrafos)
