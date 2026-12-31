"""Las fórmulas que rodean a una ley en el diario: su encabezado, la promulgación y las firmas."""

import re

DETALLE = "Fórmula de promulgación y firmas."

CIERRE = re.compile(
    r"(comuniquese (al (señor )?presidente|a la (señora )?presidenta) (constitucional )?de la republica para su promulgacion"
    r"|por tanto mando (que )?se publique y cumpla"
    r"|por tanto (no )?habiendo sido (reconsiderada la ley por el congreso|promulgada)"
    r"|publiquese comuniquese y cumplase dada en el palacio del congreso"
    r"|dado en la casa de gobierno en lima a los)\b"
)
ENCABEZADO = re.compile(
    r"(?P<antes>.*?)\bpor cuanto\b.*\bha dado (la ley siguiente|el siguiente decreto legislativo|el decreto legislativo siguiente)\b"
    r"(?P<titulo>.*?)(?P<rotulo> articulo (1|l|unico))?"
)
"""Hasta el título de la ley. Un decreto legislativo expone antes la delegación del Congreso.

La lectura óptica toma a veces el 1 del rótulo por una ele.
"""
ROTULO_FINAL = re.compile(r" articulo (1|l|unico)$")
QUIEN_PROMULGA = re.compile(r"\bpresident[ea]\b")
BASE_DE_LA_PROMULGACION = re.compile(r"\barticulos? 108 de la constitucion politica( del (peru|estado))?( y 80 del reglamento del congreso)?\b")
"""Lo que el Congreso cita cuando promulga una ley que el presidente observó o no firmó."""
SEGUNDA_FORMULA = re.compile(r"\bpor tanto\b")
"""La que sigue a las firmas del Congreso, con las suyas."""
PALABRAS_DEL_CIERRE = 120
PALABRAS_DE_DOS_CIERRES = 170
PALABRAS_DEL_TITULO = 50

TEXTO_DE_LA_NORMA = re.compile(r"\b(anexos?|glosario|definicion(es)?|articulos?|disposicion(es)?|formularios?|cuadros?|tablas?|incisos?|numeral(es)?)\b")
"""Lo que las firmas nunca nombran. Si aparece, tras la fórmula sigue algo que hay que leer."""


def cabe(texto, maximo):
    return len(texto.split()) <= maximo and not TEXTO_DE_LA_NORMA.search(texto)


def sin_espacios(texto):
    """La extracción de un PDF une y separa palabras."""
    return texto.replace(" ", "")


def es_del_titulo(tramo, titulo):
    """Un trozo seguido del título, que el diario a veces parte entre dos columnas."""
    return sin_espacios(ROTULO_FINAL.sub("", tramo)) in sin_espacios(titulo)


def es_encabezado(encabezado, titulo):
    antes, impreso = encabezado["antes"], encabezado["titulo"]
    if not QUIEN_PROMULGA.search(antes) or len(antes.split()) > PALABRAS_DEL_TITULO:
        return False
    return sin_espacios(impreso) in sin_espacios(titulo) or cabe(impreso, PALABRAS_DEL_TITULO)


def es_cierre(tramo):
    maximo = PALABRAS_DE_DOS_CIERRES if SEGUNDA_FORMULA.search(tramo) else PALABRAS_DEL_CIERRE
    return cabe(BASE_DE_LA_PROMULGACION.sub("", tramo), maximo)


def es_formula(tramo, titulo):
    """Reconoce un tramo de la ley que lleva ese título. Ambos llegan reducidos a palabras sin tildes.

    Uno más largo que la fórmula y sus firmas puede llevar detrás texto de la
    ley, y se decide a mano.
    """
    if es_del_titulo(tramo, titulo):
        return True
    encabezado = ENCABEZADO.fullmatch(tramo)
    if encabezado and es_encabezado(encabezado, titulo):
        return True
    return bool(CIERRE.match(tramo)) and es_cierre(tramo)
