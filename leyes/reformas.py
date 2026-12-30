from collections import Counter
from datetime import date

from leyes import compilacion, constitucion, proyectos, votaciones
from leyes.corpus import exigir_https, leer_json

ACCIONES = ("modificados", "incorporados", "derogados")


def catalogo():
    apendice = leer_json("catalogo/reformas.json")
    return {f'ley-{entrada["id"]}': {"fuente": apendice["fuente"], **entrada} for entrada in apendice["reformas"]}


def reforma(clave):
    if clave not in catalogo():
        raise ValueError(f"reforma fuera de la cobertura: {clave}")
    return catalogo()[clave]


def tramites():
    return leer_json("catalogo/tramites.json")


def tramite(clave):
    return tramites()[clave]


def publicadas(clave):
    oficial = tramite(clave).get("publicacion_oficial", {})
    return {accion: oficial[accion] for accion in ACCIONES if accion in oficial}


def menciones(articulo):
    for clave, entrada in catalogo().items():
        oficiales = publicadas(clave)
        if not oficiales and articulo in entrada["articulos"]:
            yield "Apéndice", entrada["publicacion"], clave, None, entrada["fuente"]
        for accion, articulos in oficiales.items():
            if articulo in articulos:
                fuente = tramite(clave)["publicacion_oficial"]["fuente"]
                yield "Publicación", entrada["publicacion"], clave, accion, fuente


def unidades(clave):
    return [unidad for unidad, _ in constitucion.unidades_del_acto(clave)]


def leyes_ordinarias():
    actos = compilacion.actos()
    return {votacion for clave, datos in tramites().items() if actos[clave]["clase"] != "reforma" for votacion in datos["votaciones"]}


def revisar_alcance(clave, entrada):
    alcanzadas = set(unidades(clave))
    impresas = set(entrada["articulos"])
    if impresas - alcanzadas:
        raise ValueError(f"artículos del apéndice sin versión de {clave}: {sorted(impresas - alcanzadas)}")

    oficiales = {articulo for articulos in publicadas(clave).values() for articulo in articulos}
    articulos = {unidad for unidad in alcanzadas if unidad[0].isdigit()}
    if oficiales and oficiales != articulos:
        raise ValueError(f"la publicación oficial de {clave} difiere del corpus: {sorted(oficiales ^ articulos)}")


def revisar_tramite(clave, entrada):
    datos = tramite(clave)
    exigir_https(datos["fuente_proyectos"])
    if not datos["proyectos"] or not datos["votaciones"]:
        raise ValueError(f"reforma sin proyecto o sin votación: {clave}")

    registros = [votaciones.votacion(votacion) for votacion in datos["votaciones"]]
    fechas = [registro["fecha"] for registro in registros]
    if fechas != sorted(fechas) or fechas[-1] >= entrada["publicacion"]:
        raise ValueError(f"votaciones fuera de orden o posteriores a la publicación: {clave}")

    if faltan_rondas(registros) and "referendo" not in datos and not datos.get("brechas"):
        raise ValueError(f"reforma sin sus dos votaciones y sin brecha declarada: {clave}")
    if "referendo" in datos:
        revisar_referendo(clave, datos["referendo"])


def faltan_rondas(registros):
    """Sin referéndum, cada cámara aprueba la reforma en dos rondas."""
    aprobadas = {
        (registro.get("camara"), registro["etapa"])
        for registro in registros
        if registro["resultado"] == "aprobado" and registro["etapa"] in votaciones.RONDAS
    }
    rondas = Counter(camara for camara, _ in aprobadas)
    return any(rondas[camara] < 2 for camara in votaciones.camaras_en(registros[-1]["fecha"]))


def revisar_referendo(clave, referendo):
    exigir_https(referendo["fuente"])
    date.fromisoformat(referendo["fecha"])
    if (referendo["resultado"] == "aprobado") != (referendo["si"] > referendo["no"]):
        raise ValueError(f"resultado del referéndum incompatible con los votos: {clave}")


def revisar_proyectos(clave):
    datos = tramite(clave)
    if datos["periodo"] != "2021-2026":
        return 0
    registro = proyectos.por_numero("2021")
    ausentes = [numero for numero in datos["proyectos"] if int(numero) not in registro]
    if ausentes:
        raise ValueError(f"proyectos de {clave} ausentes del registro del Congreso: {ausentes}")
    return len(datos["proyectos"])


def revisar():
    if catalogo().keys() != tramites().keys():
        raise ValueError("el catálogo de trámites no cubre las reformas del apéndice")
    for clave, entrada in catalogo().items():
        exigir_https(entrada["fuente"])
        if entrada["publicacion"] != compilacion.actos()[clave]["publicacion"]:
            raise ValueError(f"fecha de publicación distinta en el catálogo: {clave}")
        revisar_alcance(clave, entrada)
        revisar_tramite(clave, entrada)
        revisar_proyectos(clave)

    enlazadas = {votacion for datos in tramites().values() for votacion in datos["votaciones"]}
    enlazadas |= {votacion for ficha in proyectos.fichas().values() for votacion in ficha.get("votaciones", ())}
    if enlazadas != votaciones.catalogo().keys():
        raise ValueError(f"votaciones sin reforma ni proyecto: {sorted(votaciones.catalogo().keys() ^ enlazadas)}")
    return len(catalogo())
