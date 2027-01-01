"""Las publicaciones que necesita el contraste de una norma: la suya y la de cada acto que le dio texto."""

import re

from leyes import compilacion, fuentes
from leyes.corpus import ROOT

CLASES = {"ley": "ley", "dleg": "decreto-legislativo", "dl": "decreto-ley", "ds": "decreto-supremo"}
NUMERO = re.compile(r"-(?:(ley|dl|dleg)-(\d+)|(ds)-(\d+-\d+-[a-z]+))\Z")
SIN_NUMERO = ("pe-codigo-comercio-1902",)
"""Normas anteriores a la numeración de las leyes: su clave es también la de su publicación."""
OFICIALES = ("elperuano", "congreso", "tc")
PRIVADOS = ("sweet-maxwell",)
"""Editores que imprimieron una ley cuya publicación oficial no está abierta."""


def acto_propio(clave):
    """El acto que publicó la norma: `pe-ley-canon-ley-27506` salió como `ley-27506`.
    Un texto único ordenado sale con el decreto supremo que lo aprueba."""
    if clave in SIN_NUMERO:
        return clave
    hallado = NUMERO.search(clave)
    if not hallado:
        raise ValueError(f"la clave no termina en ley-N, dl-N, dleg-N o ds-N-AÑO-SECTOR: {clave}")
    clase, numero = filter(None, hallado.groups())
    return f"{CLASES[clase]}-{numero}"


def parrafos_por_acto(clave):
    """Los párrafos que dio cada acto, con el de la propia norma primero."""
    propio, dados = acto_propio(clave), {acto_propio(clave): []}
    for unidad in compilacion.lectura(clave).unidades:
        for parrafo in unidad.parrafos:
            if parrafo.acto:
                dados.setdefault(propio if parrafo.acto == clave else parrafo.acto, []).append(parrafo.texto)
    return {acto: dados[acto] for acto in (propio, *sorted(dados.keys() - {propio}))}


def fechas(clave):
    """El día en que se publicó cada acto, según lo cita la captura de la norma."""
    captura = compilacion.instrumento(clave)["capturas"][0]["id"]
    citadas = {
        cambio.acto.id: cambio.acto.publicacion.isoformat()
        for cambio in compilacion.lectura(clave).cambios
        if cambio.acto and cambio.acto.publicacion
    }
    return citadas | {acto_propio(clave): fuentes.fuente(captura)["publicacion"]}


def archivada(acto):
    """La clave de la fuente archivada del acto. Una sentencia se archiva por su número: `exp-00005-2013`.
    Su aclaración añade `-aclaracion`."""
    expediente = re.match(r"expediente-(\d+)-(\d{4}).*?(-aclaracion)?$", acto)
    archivo = f"exp-{expediente[1]:0>5}-{expediente[2]}{expediente[3] or ''}" if expediente else acto
    for editor in (*OFICIALES, *PRIVADOS):
        if (ROOT / "fuentes" / editor / f"{archivo}.json").exists():
            return f"{editor}-{archivo}"
    return de_la_fuente_declarada(acto)


def de_la_fuente_declarada(acto):
    """Un acto que el diario no publica aparte, como el fin de un decreto temporal, se lee en la fuente que declara."""
    direccion = compilacion.actos().get(acto, {}).get("fuente")
    return next((clave for clave, ficha in fuentes.indice().items() if ficha["url"] == direccion), None)
