"""Notas al pie numeradas de un texto único ordenado.

Un TUO numera sus propias notas: imprime la llamada «(11)» antes del párrafo y,
más abajo, la nota «(11) Párrafo modificado por…». La nota cuenta un cambio que
el TUO ya recoge en su texto, así que no abre una versión nueva.
"""

import re

from leyes import gramatica as g

LLAMADA = re.compile(r"^\(\d{1,3}\)\s*(?=\S)")


def separar(lineas, base, vigencias):
    """Quita las llamadas y las notas sobre cambios anteriores a la fecha de base.

    Una nota sobre un acto posterior no es del TUO: la agregó el SPIJ y se conserva.
    """
    for numero, renglon in lineas:
        texto = g.compactar(renglon)
        llamada = LLAMADA.match(texto)
        if llamada is None:
            yield numero, renglon
            continue

        resto = texto[llamada.end():]
        acto = g.leer_acto(resto, vigencias)
        if acto is None:
            yield numero, resto
        elif acto.publicacion.isoformat() >= base:
            yield numero, renglon
