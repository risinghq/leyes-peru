import re
from difflib import unified_diff

from leyes.corpus import ROOT, exigir_https, registros

ARTICULO = re.compile(r"^## Artículo ([0-9]+(?:-[A-Z]+)?)\s*$")


def texto(edicion):
    if edicion not in registros("ediciones"):
        raise ValueError(f"edición fuera de la cobertura: {edicion}")
    return (ROOT / "ediciones" / f"{edicion}.md").read_text(encoding="utf-8")


def articulos(documento):
    hallados = {}
    actual = None
    for linea in documento.splitlines(keepends=True):
        if linea.startswith(("## ", "# ")):
            encabezado = ARTICULO.fullmatch(linea)
            actual = encabezado[1] if encabezado else None
            if actual in hallados:
                raise ValueError(f"artículo duplicado en la edición: {actual}")
            if actual is not None:
                hallados[actual] = []
        elif actual is not None:
            hallados[actual].append(linea)
    return {articulo: "".join(lineas).strip() for articulo, lineas in hallados.items()}


def articulo(edicion, numero):
    hallados = articulos(texto(edicion))
    if numero not in hallados:
        raise ValueError(f"artículo ausente de la edición: {numero}")
    return hallados[numero]


def comparar(numero, anterior, posterior):
    viejo = articulos(texto(anterior))
    nuevo = articulos(texto(posterior))
    if numero not in viejo and numero not in nuevo:
        raise ValueError(f"artículo ausente de ambas ediciones: {numero}")
    return diferencia(
        viejo.get(numero, ""), nuevo.get(numero, ""), f"{anterior}/{numero}", f"{posterior}/{numero}"
    )


def diferencia(viejo, nuevo, desde, hasta):
    return unified_diff(viejo.splitlines(), nuevo.splitlines(), fromfile=desde, tofile=hasta, lineterm="")


def revisar():
    ediciones = registros("ediciones")
    if not ediciones:
        raise ValueError("el corpus no contiene ediciones constitucionales")
    for clave, edicion in ediciones.items():
        exigir_https(edicion["fuente"])
        documento = texto(clave)
        hallados = articulos(documento)
        previstos = {str(i) for i in range(1, 207)} | set(edicion["articulos_adicionales"])
        if hallados.keys() != previstos or not all(hallados.values()):
            faltan, sobran = sorted(previstos - hallados.keys()), sorted(hallados.keys() - previstos)
            raise ValueError(f"artículos incompletos en {clave}: faltan {faltan}, sobran {sobran}")
        for seccion in edicion["secciones"]:
            if seccion not in documento.splitlines():
                raise ValueError(f"sección ausente en {clave}: {seccion}")
        yield clave, len(hallados)
