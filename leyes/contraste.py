"""Contraste de cada ley con su edición de referencia y decisión sobre cada diferencia."""

import re
from datetime import date
from functools import cache

from leyes import compilacion, fuentes, spij
from leyes.corpus import ROOT, exigir_https, leer_json, leer_lista
from leyes.impreso import Corrido, tramos_sin_cubrir

IDENTIFICADOR = re.compile(r"[a-z0-9-]+")
CAMPOS = ("unidad", "clase", "detalle", "parrafo")
POR_DECIDIR = "por decidir"
SOLO_EN_LA_REFERENCIA = "referencia"
CLASES = {
    "ajeno a la ley": False,
    "errata de la publicación": True,
    "errata de la referencia": False,
    "errata sin publicación": False,
    "extracción": False,
    "variante": False,
    "otra versión": True,
    "fondo": True,
}
"""Clases de diferencia. El valor dice si la decisión exige una fuente.

Una errata de la captura que la publicación desmiente no se decide aquí: se
corrige en `catalogo/correcciones` y la diferencia desaparece.
"""


def compilaciones():
    registros = leer_json("catalogo/fundacionales.json")["records"]
    indice = {registro["id"]: registro for registro in registros}
    if not indice or len(indice) != len(registros):
        raise ValueError("catálogo de normas vacío o con identificadores duplicados")
    return indice


def compilada(clave):
    if clave not in compilaciones():
        raise ValueError(f"norma fuera de la cobertura: {clave}")
    return compilaciones()[clave]


def texto_compilado(clave):
    registro = compilada(clave)
    ubicacion = f"ediciones/fundacionales/{clave}.txt"
    if registro["location"] != ubicacion:
        raise ValueError(f"ubicación inválida: {clave}")
    return (ROOT / ubicacion).read_text(encoding="utf-8")


def sin_cabeceras(impreso, patrones):
    for patron in patrones:
        impreso = re.sub(patron, "", impreso, flags=re.MULTILINE)
    return impreso


def tiene_referencia(clave):
    return "contraste" in compilacion.instrumento(clave)


def impresos(clave):
    """Los textos de referencia, con el de la propia ley primero.

    Son una sola edición, o la publicación de la ley y las de los actos que le dieron texto.
    """
    contraste = compilacion.instrumento(clave)["contraste"]
    if "compilacion" in contraste:
        textos = [texto_compilado(contraste["compilacion"])]
    else:
        textos = map(fuentes.texto, contraste.get("publicaciones") or [contraste["fuente"]])
    return [sin_cabeceras(texto, contraste.get("cabeceras", ())) for texto in textos]


def versiones_cotejadas(clave, unidad):
    """La versión del día de la edición. Las publicaciones no tienen un día: responden por todas las versiones."""
    contraste = compilacion.instrumento(clave)["contraste"]
    versiones = spij.versiones(unidad)
    if "publicaciones" in contraste:
        return versiones
    version = compilacion.version_en(versiones, contraste["fecha"])
    return [version] if version else []


def parrafos_cotejados(clave, unidad):
    versiones = [version["texto"].split("\n\n") for version in versiones_cotejadas(clave, unidad) if version["texto"]]
    if len(versiones) == 1:
        return versiones[0]
    return list(dict.fromkeys(parrafo for parrafos in versiones for parrafo in parrafos))


@cache
def acuerdo(clave):
    impreso = Corrido("\n\n".join(impresos(clave)))

    iguales, distintos = 0, []
    for unidad in compilacion.lectura(clave).unidades:
        for parrafo in parrafos_cotejados(clave, unidad):
            if impreso.contiene(parrafo):
                iguales += 1
            else:
                distintos.append((unidad.id, " ".join(parrafo.split())))
    return iguales, distintos


def piezas_cotejadas(clave):
    """Cada párrafo y sumilla, y ambos unidos: la referencia puede imprimirlos en una sola línea."""
    for unidad in compilacion.lectura(clave).unidades:
        for version in versiones_cotejadas(clave, unidad):
            sumilla, parrafos = version["sumilla"] or "", version["texto"].split("\n\n")
            yield from (sumilla, *parrafos, f"{sumilla} {parrafos[0]}")


@cache
def ausentes(clave):
    """Lo que imprime la edición, o la publicación de la ley, y ningún párrafo cotejado contiene.

    La publicación de otro acto no se revisa en este sentido, porque también cambia otras leyes.
    """
    parecidos = [parrafo for _, parrafo in acuerdo(clave)[1]]
    return [
        (SOLO_EN_LA_REFERENCIA, tramo) for tramo in tramos_sin_cubrir(impresos(clave)[0], piezas_cotejadas(clave), parecidos)
    ]


def diferencias(clave):
    return acuerdo(clave)[1] + ausentes(clave)


def registro(clave):
    return leer_lista(f"catalogo/contrastes/{clave}.json")


def revisar_decision(clave, decision):
    lugar = f"{clave}, {decision['unidad']}"
    if decision["clase"] not in CLASES:
        raise ValueError(f"clase de diferencia desconocida en {lugar}: {decision['clase']}")
    if not decision["detalle"].strip():
        raise ValueError(f"decisión sin detalle en {lugar}")
    if CLASES[decision["clase"]] and not decision.get("fuentes"):
        raise ValueError(f"decisión sin fuente en {lugar}")
    for fuente in decision.get("fuentes", ()):
        exigir_https(fuente)


def decidir(clave, distintos, decisiones):
    """La decisión de cada diferencia.

    Una decisión sobre un párrafo corresponde a una sola diferencia, o a las de
    un párrafo que el artículo repite con el mismo texto. Una sobre la referencia
    puede cubrir varias, porque la edición repite sus propias notas.
    """
    halladas = {}
    for decision in decisiones:
        revisar_decision(clave, decision)
        lugares = [
            lugar
            for lugar, (unidad, parrafo) in enumerate(distintos)
            if unidad == decision["unidad"] and parrafo.startswith(decision["empieza"])
        ]
        textos = {distintos[lugar][1] for lugar in lugares}
        ambigua = len(textos) > 1 and decision["unidad"] != SOLO_EN_LA_REFERENCIA
        if not lugares or ambigua or halladas.keys() & set(lugares):
            raise ValueError(
                f"la decisión no corresponde a una sola diferencia de {clave}: {decision['unidad']} «{decision['empieza']}»"
            )
        halladas |= dict.fromkeys(lugares, decision)
    return [halladas.get(lugar) for lugar in range(len(distintos))]


def decisiones(clave):
    return decidir(clave, diferencias(clave), registro(clave))


def por_decidir(clave):
    return decisiones(clave).count(None)


def tabla(clave):
    filas = ["\t".join(CAMPOS)]
    for (unidad, parrafo), decision in zip(diferencias(clave), decisiones(clave)):
        clase, detalle = (decision["clase"], decision["detalle"]) if decision else (POR_DECIDIR, "")
        filas.append("\t".join((unidad, clase, detalle, parrafo)))
    return "\n".join(filas) + "\n"


def revisar_compilaciones():
    for clave, compilado in compilaciones().items():
        if not IDENTIFICADOR.fullmatch(clave):
            raise ValueError(f"identificador de norma inválido: {clave}")
        exigir_https(compilado["source"]["url"])
        date.fromisoformat(compilado["source"]["text_cutoff_date"])
        cuerpo = texto_compilado(clave)
        if not cuerpo.strip() or "\ufffd" in cuerpo:
            raise ValueError(f"transcripción ilegible: {clave}")
        if fuentes.resumen(cuerpo.encode("utf-8")) != compilado["sha256"]:
            raise ValueError(f"la transcripción no coincide con su huella: {clave}")
    return len(compilaciones())
