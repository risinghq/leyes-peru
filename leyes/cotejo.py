import re

from leyes import compilacion, ediciones, expedientes, fuentes,gramatica, spij
from leyes.compilacion import CONSTITUCION
from leyes.corpus import exigir_https, leer_json

PALABRA = re.compile(r"\w+")
LIGADURAS = str.maketrans({"ﬁ": "fi", "ﬂ": "fl"})
CORTE_DE_LINEA = re.compile(r"(\w)-\n\s*(?:>\s*)?(\w)")
NUMERO_ABREVIADO = re.compile(r"\bN[oO]\.?\s*(?=\d)")
ORDINAL_CON_LETRA = re.compile(r"(?<=\d)[oO]\b")
ARTICULO_ABREVIADO = re.compile(r"\b(art)(s?)\b\.?(?=\s*\d)", re.IGNORECASE)
INCISO_ABREVIADO = re.compile(r"\b(inc)(s?)\b\.?(?=\s*[\"“«]?\w{1,2}\b[\"”»]?\))", re.IGNORECASE)
"""Solo ante un número o una letra: un PDF parte a veces «Art ículo» en dos."""
ELE_POR_I = re.compile(r"\bl(?=n|rr)")
"""La capa de texto de muchos impresos toma la I mayúscula por ele. Ninguna palabra castellana empieza por «ln» o «lrr»."""
ARTICULO_ORIGINAL = re.compile(r"^Artículo (\d+)\.-", re.MULTILINE)
SIGUIENTE_NIVEL = re.compile(r"^(?:T[IÍ]TULO|CAP[IÍ]TULO|DISPOSICIONES)\b", re.MULTILINE)
EDICIONES = {"2023-12-31": ("2023-12-31",), "2026-05": ("2026-04-11", "2026-04-12")}


def palabras(texto):
    """Las palabras que compara un cotejo, sin tildes ni la forma de imprimir los números: «No. 5» es «Nº 5», y «28o.», «28º».

    Tampoco distingue «Art. 5» de «Artículo 5» ni «inc. b)» de «inciso b)».
    """
    unido = CORTE_DE_LINEA.sub(r"\1\2", texto.translate(LIGADURAS))
    unido = INCISO_ABREVIADO.sub(r"\1iso\2", ARTICULO_ABREVIADO.sub(r"\1iculo\2", unido))
    unido = ORDINAL_CON_LETRA.sub("", NUMERO_ABREVIADO.sub("N ", ELE_POR_I.sub("I", unido)))
    return PALABRA.findall(unido.replace("º", "").translate(gramatica.SIN_TILDE).lower())


def contiene(fuente, parrafo):
    return f" {' '.join(palabras(parrafo))} " in f" {' '.join(palabras(fuente))} "


def parrafos_vigentes(unidad, dia):
    version = compilacion.version_en(spij.versiones(unidad), dia)
    return version["texto"].split("\n\n") if version and version["texto"] else []


def con_las_leyes():
    actos = compilacion.actos()
    for unidad in compilacion.lectura(CONSTITUCION).unidades:
        for parrafo in unidad.parrafos:
            acto = actos[parrafo.acto]
            if parrafo.es_sumilla or acto.get("captura", "H682678") == "H682678":
                continue
            yield f"ley:{parrafo.acto}", unidad.id, contiene(fuentes.texto(acto["captura"]), parrafo.texto)


def con_las_ediciones():
    unidades = {unidad.id: unidad for unidad in compilacion.lectura(CONSTITUCION).unidades}
    for edicion, dias in EDICIONES.items():
        for articulo, impreso in ediciones.articulos(ediciones.texto(edicion)).items():
            for dia in dias:
                for parrafo in parrafos_vigentes(unidades[articulo], dia):
                    yield f"edicion:{edicion}@{dia}", articulo, contiene(impreso, parrafo)


def con_el_texto_original():
    partes = ARTICULO_ORIGINAL.split(fuentes.texto("pdba-per93"))
    original = {numero: SIGUIENTE_NIVEL.split(cuerpo)[0] for numero, cuerpo in zip(partes[1::2], partes[2::2])}
    for unidad in compilacion.lectura(CONSTITUCION).unidades:
        if unidad.id not in original or ("capitulo", "xiv") in unidad.ruta:
            continue
        cuerpo = " ".join(parrafos_vigentes(unidad, "1993-12-31"))
        yield "original:pdba-per93", unidad.id, palabras(cuerpo) == palabras(original[unidad.id])


def resultados():
    recuento = {}
    distintos = {}
    for cotejo in (con_las_leyes, con_las_ediciones, con_el_texto_original):
        for clave, unidad, coincide in cotejo():
            iguales, total = recuento.get(clave, (0, 0))
            recuento[clave] = (iguales + coincide, total + 1)
            if not coincide:
                distintos.setdefault((clave, unidad), 0)
                distintos[clave, unidad] += 1
    return recuento, distintos


def registro():
    return leer_json("catalogo/discrepancias.json")


def revisar():
    recuento, distintos = resultados()
    registradas = {(entrada["cotejo"], entrada["unidad"]) for entrada in registro() if "cotejo" in entrada}
    if registradas != distintos.keys():
        raise ValueError(f"discrepancias sin registrar o ya resueltas: {sorted(registradas ^ distintos.keys())[:5]}")
    revisar_metadatos()
    return recuento, len(distintos)


def metadatos():
    return [entrada for entrada in registro() if "cotejo" not in entrada]


def revisar_metadatos():
    unidades = {unidad.id for unidad in compilacion.lectura(CONSTITUCION).unidades}
    conocidos = unidades | compilacion.actos().keys() | expedientes.catalogo().keys()
    for entrada in metadatos():
        if entrada["unidad"] not in conocidos or not entrada["fuentes"]:
            raise ValueError(f"discrepancia sin norma o sin fuente: {entrada['unidad']}")
        for fuente in entrada["fuentes"]:
            exigir_https(fuente)
