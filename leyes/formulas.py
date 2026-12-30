"""Las fórmulas que rodean a una ley en el diario: su encabezado, la promulgación y las firmas."""

import re

DETALLE = "Fórmula de promulgación y firmas."

CIERRE = re.compile(
    r"(comuniquese (al (señor )?presidente|a la (señora )?presidenta) (constitucional )?de la republica para su promulgacion"
    r"|por tanto mando se publique y cumpla"
    r"|publiquese comuniquese y cumplase dada en el palacio del congreso"
    r"|dado en la casa de gobierno en lima a los)\b"
)
ENCABEZADO = re.compile(
    r"(ley )?n \d+ el presidente de la republica por cuanto "
    r"(el congreso|la comision permanente del congreso) de la republica ha dado la ley siguiente\b"
)
PALABRAS_DEL_CIERRE = 110
PALABRAS_DEL_ENCABEZADO = 50

TEXTO_DE_LA_NORMA = re.compile(r"\b(anexos?|glosario|definicion(es)?|articulos?|disposicion(es)?|formularios?|cuadros?|tablas?|incisos?|numeral(es)?)\b")
"""Lo que las firmas nunca nombran. Si aparece, tras la fórmula sigue algo que hay que leer."""


def es_formula(tramo):
    """Reconoce un tramo ya reducido a palabras sin tildes.

    Uno más largo que la fórmula y sus firmas puede llevar detrás texto de la
    ley, y se decide a mano.
    """
    if TEXTO_DE_LA_NORMA.search(tramo):
        return False
    largo = len(tramo.split())
    return bool(
        largo <= PALABRAS_DEL_CIERRE and CIERRE.match(tramo)
        or largo <= PALABRAS_DEL_ENCABEZADO and ENCABEZADO.match(tramo)
    )
