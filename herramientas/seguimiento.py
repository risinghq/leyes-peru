"""Lectura de las fichas de seguimiento del archivo histórico del Congreso (www2).

La ficha da el proponente, la legislatura y la fecha de cada paso de un proyecto. Los registros antiguos
imprimen el número sin su sufijo, y las actas a veces lo citan mal: el 02949 de 2001 es del Poder Ejecutivo.
"""

import re

# Cada proponente que imprimen las fichas, con el sufijo que lleva el número de sus proyectos.
SUFIJOS = {
    "congreso": "CR",
    "congreso de la republica": "CR",
    "poder ejecutivo": "PE",
    "corte suprema de justicia": "PJ",
    "gobiernos locales": "GL",
    "municipalidades": "GL",
    "colegios profesionales": "CP",
}

UNID = re.compile(r'<viewentry [^>]*\bunid="(\w+)"')
# La entrada de un proyecto también imprime su sumilla, que puede citar el número de una ley.
LISTADO = re.compile(r"(?:>|&gt;)(\d{5})(?=[/<])")
CAMPO = re.compile(r"(Proponente|Legislatura)\s*:[\s.]*([^:]+?)\s*(?=$|\w+\s*:)")
AGRUPADAS = re.compile(r"^Iniciativas? Agrupadas?\s*:(.*)$")
PASO = re.compile(r"^(?:Seguimiento\s*:[\s.]*)?(\d\d)/(\d\d)/(\d{4})\s+(.+)$")

APROBACIONES = (
    (re.compile(r"^Aprobad[oa]\b.*insistencia", re.IGNORECASE), "APROBADA LA INSISTENCIA"),
    (re.compile(r"^Aprobado\b\W*Com\w*\.?\s*Permanente", re.IGNORECASE), "APROBADO EN LA COMISIÓN PERMANENTE"),
    (re.compile(r"^Aprobado\b.*\b1ra\b", re.IGNORECASE), "APROBADO EN PRIMERA VOTACIÓN"),
    (re.compile(r"^Aprobado\b.*\b2da\b", re.IGNORECASE), "APROBADO EN SEGUNDA VOTACIÓN"),
    (re.compile(r"^Aprobado\b\W*Pleno\b", re.IGNORECASE), "APROBADO EN EL PLENO"),
    (re.compile(r"^Aprobado(?=$|\s+-)", re.IGNORECASE), "APROBADO"),
    (re.compile(r"^(?:Dispensado|Exonerado)\b.*\b2da\b", re.IGNORECASE), "EXONERADO DE SEGUNDA VOTACIÓN"),
)


def ubicar(vista, numero, pedir):
    """La dirección de la ficha, o None si el registro no tiene el número."""
    respuesta = pedir(f"{vista}?ReadViewEntries&StartKey={numero:05d}&Count=1").decode("utf-8")
    hallada, impreso = UNID.search(respuesta), LISTADO.search(respuesta)
    if not hallada or not impreso or int(impreso[1]) != numero:
        return None
    return f"{vista}/{hallada[1]}"


def leer(renglones):
    campos, agrupados, aprobaciones = {}, [], []
    for renglon in renglones:
        for campo, valor in CAMPO.findall(renglon):
            campos.setdefault(campo, valor)
        if hallada := AGRUPADAS.match(renglon):
            agrupados.extend(int(numero) for numero in re.findall(r"\d+", hallada[1]))
        if hallado := PASO.match(renglon):
            dia, mes, anio, paso = hallado.groups()
            estado = next((estado for forma, estado in APROBACIONES if forma.search(paso)), None)
            if estado:
                aprobaciones.append({"fecha": f"{anio}-{mes}-{dia}", "estado": estado, "impreso": paso})

    anio = re.search(r"\b\d{4}\b", campos.get("Legislatura", ""))
    return {
        "sufijo": SUFIJOS.get(campos.get("Proponente", "").casefold()),
        "anio": int(anio[0]) if anio else None,
        "agrupados": agrupados,
        "aprobaciones": aprobaciones,
    }
