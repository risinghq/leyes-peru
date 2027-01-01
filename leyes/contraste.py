"""Contraste de cada ley con su edición de referencia y decisión sobre cada diferencia."""

import re
from datetime import date
from functools import cache

from leyes import carpeta, compilacion, cotejo, formulas, fuentes, spij
from leyes.corpus import ROOT, exigir_https, registros
from leyes.columnas import en_filas
from leyes.impreso import Corrido, tramos_sin_cubrir

COMPILACIONES = "ediciones/fundacionales"
IDENTIFICADOR = re.compile(r"[a-z0-9-]+")
CAMPOS = ("unidad", "clase", "detalle", "parrafo")
POR_DECIDIR = "por decidir"
SOLO_EN_LA_REFERENCIA = "referencia"
AJENO = "ajeno a la ley"
CLASES = {
    AJENO: False,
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
corrige en `correcciones.json` y la diferencia desaparece.
"""


def compilaciones():
    return registros(COMPILACIONES)


def compilada(clave):
    if clave not in compilaciones():
        raise ValueError(f"norma fuera de la cobertura: {clave}")
    return compilaciones()[clave]


def texto_compilado(clave):
    compilada(clave)
    return (ROOT / COMPILACIONES / f"{clave}.txt").read_text(encoding="utf-8")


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
        cuadros = [fuentes.texto(contraste["cuadros"])] if "cuadros" in contraste else []
        textos = ["\n\n".join([texto_compilado(contraste["compilacion"]), *cuadros])]
    else:
        textos = map(fuentes.texto, contraste.get("publicaciones") or [contraste["fuente"]])
    textos = [sin_cabeceras(texto, contraste.get("cabeceras", ())) for texto in textos]
    if "columna" in contraste:
        textos = [en_filas(texto, contraste["columna"]) for texto in textos]
    return textos


def actos_sin_publicacion(clave):
    """Los actos cuya publicación se buscó y no apareció, con lo que se buscó. Su texto es el de SPIJ y no se contrasta."""
    return compilacion.instrumento(clave).get("contraste", {}).get("sin_publicacion", {})


def parrafos_sin_publicacion(clave, unidad):
    actos = actos_sin_publicacion(clave)
    return {parrafo.texto for parrafo in unidad.parrafos if parrafo.acto in actos}


def versiones_cotejadas(clave, unidad):
    """La versión del día de la edición. Las publicaciones no tienen un día: responden por todas las versiones."""
    contraste = compilacion.instrumento(clave)["contraste"]
    versiones = spij.versiones(unidad)
    if "publicaciones" in contraste:
        return versiones + spij.sin_regir(unidad)
    version = compilacion.version_en(versiones, contraste["fecha"])
    return [version] if version else []


def parrafos_cotejados(clave, unidad):
    versiones = [version["texto"].split("\n\n") for version in versiones_cotejadas(clave, unidad) if version["texto"]]
    if len(versiones) == 1:
        parrafos = versiones[0]
    else:
        parrafos = list(dict.fromkeys(parrafo for parrafos in versiones for parrafo in parrafos))

    ajenos = parrafos_sin_publicacion(clave, unidad)
    return [parrafo for parrafo in parrafos if parrafo not in ajenos]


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
    """Cada párrafo y sumilla, y ambos unidos: la referencia puede imprimirlos en una sola línea.

    De un anexo también su encabezado, que la referencia imprime a continuación de las firmas.
    """
    for unidad in compilacion.lectura(clave).unidades:
        for version in versiones_cotejadas(clave, unidad):
            sumilla, parrafos = version["sumilla"] or "", version["texto"].split("\n\n")
            yield from (sumilla, *parrafos, f"{sumilla} {parrafos[0]}")
            if unidad.clase == "anexo":
                yield f"{unidad.encabezado} {sumilla}"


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


def decididas_por_regla(clave, distintos):
    """La decisión de cada fórmula de promulgación, por su lugar entre las diferencias."""
    decision = {"clase": AJENO, "detalle": formulas.DETALLE}
    instrumento = compilacion.instrumento(clave)
    titulo = " ".join(cotejo.palabras(instrumento["titulo"]))
    publicado = "publicaciones" in instrumento["contraste"]
    preambulo = formulas.preambulo_de(" ".join(cotejo.palabras(impresos(clave)[0]))) if publicado else ""
    return {
        lugar: decision
        for lugar, (unidad, tramo) in enumerate(distintos)
        if unidad == SOLO_EN_LA_REFERENCIA and formulas.es_formula(tramo, titulo, preambulo)
    }


def decidir(clave, distintos, decisiones):
    """La decisión de cada diferencia.

    Una decisión sobre un párrafo corresponde a una sola diferencia, o a las de
    un párrafo que el artículo repite con el mismo texto. Si `empieza` es un
    párrafo entero, gana sobre los que solo empiezan igual. Una sobre la referencia
    puede cubrir varias, porque la edición repite sus propias notas.
    Decidir a mano lo que ya decide la regla es un error:
    `podar-decisiones.py` retira esa decisión.
    """
    halladas = decididas_por_regla(clave, distintos)
    for decision in decisiones:
        revisar_decision(clave, decision)
        lugares = [
            lugar
            for lugar, (unidad, parrafo) in enumerate(distintos)
            if unidad == decision["unidad"] and parrafo.startswith(decision["empieza"])
        ]
        if decision["unidad"] != SOLO_EN_LA_REFERENCIA:
            exactos = [lugar for lugar in lugares if distintos[lugar][1] == decision["empieza"]]
            lugares = exactos or lugares
        textos = {distintos[lugar][1] for lugar in lugares}
        ambigua = len(textos) > 1 and decision["unidad"] != SOLO_EN_LA_REFERENCIA
        if not lugares or ambigua or halladas.keys() & set(lugares):
            raise ValueError(
                f"la decisión no corresponde a una sola diferencia de {clave}: {decision['unidad']} «{decision['empieza']}»"
            )
        halladas |= dict.fromkeys(lugares, decision)
    return [halladas.get(lugar) for lugar in range(len(distintos))]


def decisiones(clave):
    return decidir(clave, diferencias(clave), carpeta.lista(clave, "contraste"))


def por_decidir(clave):
    return decisiones(clave).count(None)


def tabla(clave):
    filas = ["\t".join(CAMPOS)]
    for (unidad, parrafo), decision in zip(diferencias(clave), decisiones(clave)):
        clase, detalle = (decision["clase"], decision["detalle"]) if decision else (POR_DECIDIR, "")
        filas.append("\t".join((unidad, clase, detalle, parrafo)))
    return "\n".join(filas) + "\n"


def revisar_compilaciones():
    archivadas = {ruta.stem for ruta in (ROOT / COMPILACIONES).glob("*.txt")}
    if archivadas != compilaciones().keys():
        raise ValueError(f"compilaciones sin su texto o sin sus datos: {sorted(archivadas ^ compilaciones().keys())}")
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
