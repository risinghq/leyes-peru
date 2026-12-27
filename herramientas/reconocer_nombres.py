"""Halla a qué congresista corresponde cada nombre que se leyó en una lista de votos."""

import re
from difflib import SequenceMatcher
from itertools import groupby

from leyes.votaciones import identidad

PARECIDO = 0.75
PARECIDO_EN_SU_LUGAR = 0.4
INICIAL = re.compile(r", \w?\W*$")


def reconocer(leidos, miembros):
    """A qué congresista corresponde cada nombre leído, del más al menos parecido y sin repetir ninguno."""
    grafias = {identidad(grafia): nombre for nombre, otras in miembros.items() for grafia in (nombre, *otras)}
    reconocidos = {}
    for posicion, leido in enumerate(leidos):
        nombre = grafias.get(identidad(leido))
        if nombre and nombre not in reconocidos.values():
            reconocidos[posicion] = nombre

    pares = sorted(
        (
            (parecido(leido, grafia), posicion, nombre)
            for posicion, leido in enumerate(leidos)
            if posicion not in reconocidos
            for nombre, otras in miembros.items()
            for grafia in (nombre, *otras)
        ),
        reverse=True,
    )
    for semejanza, posicion, nombre in pares:
        if semejanza < PARECIDO:
            break
        if posicion not in reconocidos and nombre not in reconocidos.values():
            reconocidos[posicion] = nombre
    nombres = [reconocidos.get(posicion) for posicion in range(len(leidos))]
    return completar_por_orden(leidos, nombres, sorted(miembros, key=identidad))


def completar_por_orden(leidos, nombres, orden):
    """La hoja sigue el orden alfabético: un nombre muy borroso solo puede ser de quien falta entre sus dos vecinos."""
    completos, anterior = [], -1
    for sin_nombre, grupo in groupby(enumerate(nombres), key=lambda par: par[1] is None):
        posiciones = [posicion for posicion, _ in grupo]
        if not sin_nombre:
            completos += [nombres[posicion] for posicion in posiciones]
            anterior = orden.index(completos[-1])
            continue
        siguiente = posiciones[-1] + 1
        hasta = orden.index(nombres[siguiente]) if siguiente < len(nombres) else len(orden)
        faltan = [nombre for nombre in orden[anterior + 1 : hasta] if nombre not in nombres]
        completos += ubicar([leidos[posicion] for posicion in posiciones], faltan)
    return completos


def ubicar(leidos, faltan):
    """La asignación en orden más parecida, o ninguna si algún nombre no se parece a nadie."""
    # mejores[n]: la mejor asignación de los primeros n leídos con los nombres vistos hasta ahora.
    mejores = [(0, [])] + [None] * len(leidos)
    for nombre in faltan:
        for cuantos in range(len(leidos), 0, -1):
            nota = semejanza_directa(leidos[cuantos - 1], nombre) if mejores[cuantos - 1] else 0
            if nota >= PARECIDO_EN_SU_LUGAR:
                suma, elegidos = mejores[cuantos - 1]
                opciones = [mejores[cuantos], (suma + nota, [*elegidos, nombre])]
                mejores[cuantos] = max(filter(None, opciones))
    return mejores[-1][1] if mejores[-1] else [None] * len(leidos)


def semejanza_directa(leido, nombre):
    return SequenceMatcher(None, identidad(leido), identidad(nombre), autojunk=False).ratio()


def parecido(leido, nombre):
    if INICIAL.search(leido) and not INICIAL.search(nombre):
        nombre = nombre[: nombre.find(",") + 3] + "."
    uno, otro = identidad(leido), identidad(nombre)
    comparacion = SequenceMatcher(None, uno, otro, autojunk=False)
    return comparacion.ratio() if comparacion.real_quick_ratio() >= PARECIDO <= comparacion.quick_ratio() else 0
