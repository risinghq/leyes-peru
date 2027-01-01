"""Las líneas de un texto único ordenado que dicen de qué artículo antiguo viene cada texto.

El decreto que ordenó la ley imprime «(Art. 20, inc. a), Dec. Leg. Nº 708)» bajo
cada artículo. Es un dato del ordenador, no un párrafo de la ley.
"""

import re

from leyes import gramatica as g

UNIDAD_DE_ORIGEN = r"(?:Arts?\.|Artí\.|Artículos?|Definiciones,|Tit\.\s*Prel\.|(?:\w+\s+){1,2}Disposición)"
NORMA_DE_ORIGEN = r"(?:Dec\.\s*Leg\.|Decreto\s+Legislativo|Ley)"
PROCEDENCIA = re.compile(rf"^\({UNIDAD_DE_ORIGEN}.*?{NORMA_DE_ORIGEN}\s+[N\d]")


def quitar(lineas):
    """La marca «(*)» que sigue a la procedencia pertenece al párrafo anterior."""
    limpias = []
    for numero, renglon in lineas:
        texto = g.compactar(renglon)
        if not PROCEDENCIA.match(texto):
            limpias.append((numero, renglon))
            continue

        _, marcas = g.separar_marcas(g.sin_rectificacion(texto).strip())
        if marcas:
            pasar_marcas(limpias, marcas)
    return limpias


def pasar_marcas(lineas, marcas):
    posicion = next(i for i in range(len(lineas) - 1, -1, -1) if g.compactar(lineas[i][1]))
    numero, renglon = lineas[posicion]
    lineas[posicion] = numero, f"{renglon.rstrip()} {' '.join(marcas)}"
