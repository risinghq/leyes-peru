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
    r"((ley|decreto legislativo|decreto ley) )?n \d+ (el presidente|la presidenta)( del congreso)? de la republica por cuanto "
    r".*\bha dado (la ley siguiente|el siguiente decreto legislativo|el decreto legislativo siguiente)\b"
    r"(?P<titulo>.*?)( articulo (1|unico))?"
)
"""Hasta el título de la ley. Un decreto legislativo expone antes la delegación del Congreso."""
BASE_DE_LA_PROMULGACION = re.compile(r"\barticulos? 108 de la constitucion politica( del (peru|estado))?( y 80 del reglamento del congreso)?\b")
"""Lo que el Congreso cita cuando promulga una ley que el presidente observó o no firmó."""
PALABRAS_DEL_CIERRE = 120
PALABRAS_DEL_TITULO = 50

TEXTO_DE_LA_NORMA = re.compile(r"\b(anexos?|glosario|definicion(es)?|articulos?|disposicion(es)?|formularios?|cuadros?|tablas?|incisos?|numeral(es)?)\b")
"""Lo que las firmas nunca nombran. Si aparece, tras la fórmula sigue algo que hay que leer."""


def es_formula(tramo):
    """Reconoce un tramo ya reducido a palabras sin tildes.

    Uno más largo que la fórmula y sus firmas puede llevar detrás texto de la
    ley, y se decide a mano.
    """
    if encabezado := ENCABEZADO.fullmatch(tramo):
        resto, maximo = encabezado["titulo"], PALABRAS_DEL_TITULO
    elif CIERRE.match(tramo):
        resto, maximo = BASE_DE_LA_PROMULGACION.sub("", tramo), PALABRAS_DEL_CIERRE
    else:
        return False
    return len(resto.split()) <= maximo and not TEXTO_DE_LA_NORMA.search(resto)
