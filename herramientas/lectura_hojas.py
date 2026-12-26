"""Lee la tabla de nombres y votos de una hoja de votación a partir de las palabras que halló tesseract.

La hoja imprime tres columnas de «grupo, apellidos y nombres, voto», igual desde 2004.
"""

import csv
import re
from itertools import groupby
from statistics import median
from typing import NamedTuple

from leyes.votaciones import plano

COLUMNAS = 3
FILAS_MINIMAS = 5
SEPARACION = 60
MARGEN = 30
ANCHO_DEL_VOTO = 150
PRIMERAS_DISTINTAS = 0.7
VOTO_CLARO = re.compile(r"S[Il1]\+{2,3}|S[IÍ]|NO-{2,3}|NO|Abst\.?|aus|LO|LE|LP|lic|Rep|Sus|sus|Si?nRes")
PIE = re.compile(r"Resultados\s+de|Grupo\s+Parlament")

# Las formas en que el lector óptico deforma cada voto. El orden importa: «SinRes» empieza como «SI».
SIN_RESPUESTA = re.compile(r"\W*S\w{0,5}[EF][S5]")
AUSENTE = re.compile(r"\W*\d?[ÁA2-4QDJ1][UY4]?[US5]?[S5%]")
ABSTENCION = re.compile(r"[AÁ4M][BDLSE]{1,2}[S5YI]*T|A[BD][S5]|A[AE]?BS|AB|A[SG][IT]$")
OTRO_ESTADO = re.compile(r"AUS|SUS|[L1][O0EPR]\b|LIC|REP|COM|[S5$][I1Í]{0,2}NK?R[EAO]|PRES|\*|LO|JP|BAN")
CONTRA = re.compile(r"[NMHRK][O0QD9GÓU]|(MM?|N|O|W|A)?[O0D]?[-=—_]{2,}")
FAVOR = re.compile(r"[S5$]|.*\+")
FAVOR_BORROSO = re.compile(r"(3[1L]|L[LI]|%L|DL)(\W|4|$)")


class Palabra(NamedTuple):
    izquierda: int
    arriba: int
    texto: str


class Fila(NamedTuple):
    nombre: str
    voto: str | None
    leido: str


def renglones(tsv):
    palabras = [fila for fila in csv.DictReader(tsv, delimiter="\t", quoting=csv.QUOTE_NONE) if fila["level"] == "5"]
    for _, renglon in groupby(palabras, key=lambda fila: (fila["block_num"], fila["par_num"], fila["line_num"])):
        leidas = [Palabra(int(p["left"]), int(p["top"]), p["text"]) for p in renglon if p["text"].strip()]
        if leidas:
            yield sorted(leidas)


def agrupar(posiciones):
    grupos = []
    for posicion in sorted(posiciones):
        if grupos and posicion - grupos[-1][-1] <= SEPARACION:
            grupos[-1].append(posicion)
        else:
            grupos.append([posicion])
    return grupos


def bordes_de_votos(tabla):
    """El borde izquierdo del voto en cada columna: las tres posiciones donde más se repite un voto claro."""
    claros = [palabra.izquierda for renglon in tabla for palabra in renglon if VOTO_CLARO.fullmatch(palabra.texto)]
    grupos = sorted(agrupar(claros), key=len, reverse=True)[:COLUMNAS]
    return sorted(median(grupo) for grupo in grupos if len(grupo) >= FILAS_MINIMAS)


def tiene_voto(renglon, borde):
    return any(abs(p.izquierda - borde) <= MARGEN and VOTO_CLARO.fullmatch(p.texto) for p in renglon)


def bordes_de_grupos(tabla, votos):
    """El borde izquierdo de cada columna: la primera palabra del renglón, o la que sigue al voto anterior."""
    yield median(renglon[0].izquierda for renglon in tabla)
    for voto, siguiente in zip(votos, votos[1:]):
        primeras = [
            next((p.izquierda for p in renglon if voto + 40 < p.izquierda < siguiente and re.search(r"\w{2}", p.texto)), None)
            for renglon in tabla
            if tiene_voto(renglon, voto)
        ]
        halladas = [borde for borde in primeras if borde is not None]
        yield median(halladas) if halladas else voto + ANCHO_DEL_VOTO


def sentido(leido):
    """El voto que imprime la celda, «ninguno» si el congresista no votó o None si no se puede leer."""
    texto = re.sub(r"[\s.:'\"|”“»«]", "", leido).upper()
    if SIN_RESPUESTA.fullmatch(texto) or AUSENTE.fullmatch(texto):
        return "ninguno"
    if ABSTENCION.match(texto):
        return "abstencion"
    if OTRO_ESTADO.match(texto):
        return "ninguno"
    if CONTRA.match(texto):
        return "contra"
    if FAVOR.match(texto) or (FAVOR_BORROSO.match(texto) and "." in leido):
        return "favor"
    return None


def cuerpo(tsv):
    """Los renglones entre el título y los totales. La hoja de asistencia tiene la misma tabla y no cuenta."""
    hallados = list(renglones(tsv))
    textos = [" ".join(palabra.texto for palabra in renglon) for renglon in hallados]
    titulo = " ".join(textos[:9])
    if "ASISTENCIA" in titulo and not re.search(r"VOTACI[OÓ]N\s*:", titulo):
        return []
    fin = next((posicion for posicion, texto in enumerate(textos) if PIE.search(texto)), len(hallados))
    return hallados[:fin]


def borde_de_nombres(tabla, grupo, voto):
    """Donde empiezan los apellidos: la posición más común de la segunda palabra, así un grupo ilegible no los recorta.

    Las hojas de 2001 y 2002 no imprimen el grupo: la primera palabra casi nunca se repite y ya es un apellido.
    """
    celdas = [[p for p in renglon if grupo - MARGEN <= p.izquierda < voto - MARGEN] for renglon in tabla]
    celdas = [palabras for palabras in celdas if len(palabras) >= 2]
    if not celdas or len({palabras[0].texto for palabras in celdas}) > PRIMERAS_DISTINTAS * len(celdas):
        return grupo
    return max(agrupar([palabras[1].izquierda for palabras in celdas]), key=len)[0]


def leer(tsv):
    renglones_leidos = cuerpo(tsv)
    votos = bordes_de_votos(renglones_leidos)
    if len(votos) < COLUMNAS:
        return []
    primero = next(i for i, renglon in enumerate(renglones_leidos) if any(tiene_voto(renglon, borde) for borde in votos))
    tabla = renglones_leidos[primero:]
    grupos = [*bordes_de_grupos(tabla, votos), float("inf")]

    filas = []
    for grupo, voto, siguiente in zip(grupos, votos, grupos[1:]):
        nombres = borde_de_nombres(tabla, grupo, voto)
        for renglon in tabla:
            nombre = unir(renglon, nombres - MARGEN / 2, voto - MARGEN / 2)
            leido = unir(renglon, voto - MARGEN / 2, siguiente - MARGEN)
            if re.search(r"\w{3}", nombre):
                filas.append(Fila(limpiar(nombre), sentido(leido), leido))
    return filas


def unir(renglon, desde, hasta):
    return " ".join(palabra.texto for palabra in renglon if desde <= palabra.izquierda < hasta)


def limpiar(nombre):
    """Quita los trazos sueltos y repara las iniciales que el lector confunde: «y.» es J., «$.» es S., «|.» es I."""
    nombre = nombre.strip(" -—–_|*:;,").strip()
    for leida, inicial in (("y.", "J."), ("$.", "S."), ("|.", "I."), ("1.", "I."), ("4.", "J.")):
        if nombre.endswith(f", {leida}"):
            nombre = nombre[: -len(leida)] + inicial
    return " ".join(escribir(palabra, posicion) for posicion, palabra in enumerate(nombre.split()))


def escribir(palabra, posicion):
    if posicion and plano(palabra) in {"de", "del", "la", "las", "los", "y"}:
        return palabra.lower()
    return "-".join(parte[:1].upper() + parte[1:].lower() for parte in palabra.split("-"))
