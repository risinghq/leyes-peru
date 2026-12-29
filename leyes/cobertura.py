from collections import Counter

from leyes import (
    compilacion,
    contraste,
    expedientes,
    hojas,
    inventario,
    normas,
    proyectos,
    reformas,
    spij,
    votaciones,
)
from leyes.compilacion import CONSTITUCION

GOBIERNO_MILITAR = "1968-1980, sin Congreso"
CIERRE_DE_1992 = "1992, sin Congreso"
SIN_CONGRESO = (GOBIERNO_MILITAR, CIERRE_DE_1992)
PERIODOS = (
    (GOBIERNO_MILITAR, "1968-10-03"),
    ("1980-1985", "1980-07-28"),
    ("1985-1990", "1985-07-28"),
    ("1990-1992", "1990-07-28"),
    (CIERRE_DE_1992, "1992-04-06"),
    ("1992-1995", "1992-12-31"),
    ("1995-2000", "1995-07-27"),
    ("2000-2001", "2000-07-27"),
    ("2001-2006", "2001-07-27"),
    ("2006-2011", "2006-07-27"),
    ("2011-2016", "2011-07-27"),
    ("2016-2021", "2016-07-27"),
    ("2021-2026", "2021-07-27"),
    ("2026-2031", "2026-07-27"),
)


def periodo_de(publicacion):
    for nombre, inicio in reversed(PERIODOS):
        if inicio <= publicacion:
            return nombre
    raise ValueError(f"fecha anterior al primer período registrado: {publicacion}")


def proporcion(parte, total):
    return f"{parte}/{total}" + (f" ({parte / total:.1%})" if total else "")


def concordancia(clave):
    if clave == CONSTITUCION:
        return "véase «check»"
    if not contraste.tiene_referencia(clave):
        return "sin referencia"
    iguales, distintos = contraste.acuerdo(clave)
    return proporcion(iguales, iguales + len(distintos))


def diferencias_por_decidir(clave):
    return contraste.por_decidir(clave) if contraste.tiene_referencia(clave) else 0


def instrumentos():
    medidas = ("articulos", "unidades", "versiones", "actos")
    yield "norma", "estado", "desde", *medidas, *normas.ESTADOS_DE_REVISION, "coincidencia", contraste.POR_DECIDIR
    for clave, registro in compilacion.instrumentos().items():
        norma = compilacion.lectura(clave)
        numerados = {str(numero) for numero in range(1, registro["articulos"] + 1)}
        hallados = numerados & {unidad.id for unidad in norma.unidades}
        yield (
            clave,
            registro["estado"],
            registro["desde"],
            proporcion(len(hallados), len(numerados)),
            len(norma.unidades),
            sum(len(spij.versiones(unidad)) for unidad in norma.unidades),
            len(actos_de(clave)),
            *normas.cuenta_de_revision(clave),
            concordancia(clave),
            diferencias_por_decidir(clave),
        )


def actos_de(clave):
    if clave != CONSTITUCION:
        return expedientes.actos_modificatorios(clave)
    return {
        acto: registro["publicacion"]
        for acto, registro in compilacion.actos().items()
        if registro.get("norma", CONSTITUCION) == clave and registro["clase"] != "promulgación"
    }


def procedimiento(ley):
    if ley in reformas.tramites():
        registradas = [votaciones.votacion(clave) for clave in reformas.tramite(ley)["votaciones"]]
        return True, bool(registradas), *(any(campo in registro for registro in registradas) for campo in ("recuentos", "nominal"))
    if ley in expedientes.catalogo():
        aprobaciones = expedientes.aprobaciones(ley)
        con_recuento = any("votos" in paso for paso in aprobaciones)
        con_lista = any(hojas.tiene_lista(paso) for paso in aprobaciones)
        return "proyecto" in expedientes.expediente(ley), bool(aprobaciones), con_recuento, con_lista
    return False, False, False, False


def periodos():
    yield "norma", "periodo", "actos", "leyes", "con_proyecto", "con_votacion_fechada", "con_recuento", "con_lista_nominal"
    for clave in compilacion.instrumentos():
        por_periodo = {}
        for acto, publicacion in actos_de(clave).items():
            por_periodo.setdefault(periodo_de(publicacion), []).append(acto)
        for nombre, _ in PERIODOS:
            if nombre in por_periodo:
                yield clave, nombre, *cuentas_del_periodo(por_periodo[nombre])


def cuentas_del_periodo(actos):
    leyes = [acto for acto in actos if acto.startswith("ley-")]
    enlaces = [procedimiento(ley) for ley in leyes]
    cumplidos = (sum(enlace[posicion] for enlace in enlaces) for posicion in range(4))
    return len(actos), len(leyes), *(proporcion(total, len(leyes)) for total in cumplidos)


def rondas():
    yield "periodo", "organo", "reformas", "votaciones", "rondas", "con_lista_nominal", "votos_individuales", "brechas"
    grupos = {}
    for ley, datos in reformas.tramites().items():
        for clave in datos["votaciones"]:
            grupos.setdefault((datos["periodo"], votaciones.votacion(clave)["organo"]), []).append((ley, clave))
    for (periodo, organo), enlaces in sorted(grupos.items()):
        claves = sorted({clave for _, clave in enlaces})
        registros = [votaciones.votacion(clave) for clave in claves]
        nominales = [clave for clave, registro in zip(claves, registros) if "nominal" in registro]
        yield (
            periodo,
            organo,
            len({ley for ley, _ in enlaces}),
            len(registros),
            sum(registro["etapa"] in votaciones.RONDAS for registro in registros),
            proporcion(len(nominales), len(registros)),
            sum(len(votaciones.lista(clave)) for clave in nominales),
            sum("brecha" in registro for registro in registros),
        )


def registros():
    clases = list(proyectos.catalogo()["disposiciones"])
    yield "periodo", "camara", "proyectos", *clases
    for nombre, _ in PERIODOS:
        if nombre in SIN_CONGRESO:
            continue
        if nombre[:4] not in proyectos.periodos():
            yield nombre, "todas", "sin registro", *("" for _ in clases)
            continue
        for codigo, cuentas in proyectos.recuento(nombre[:4]).items():
            yield nombre, proyectos.CAMARAS[codigo], sum(cuentas.values()), *(cuentas[clase] for clase in clases)


def nacional():
    yield "materia", "normas", *inventario.ESTADOS
    por_materia = {}
    for fila, estado, _ in inventario.estados():
        por_materia.setdefault(fila["materia"], Counter())[estado] += 1
    for materia, cuentas in sorted(por_materia.items(), key=lambda par: (-sum(par[1].values()), par[0])):
        yield materia, sum(cuentas.values()), *(cuentas[estado] for estado in inventario.ESTADOS)
    total = sum(por_materia.values(), Counter())
    yield "Total", sum(total.values()), *(total[estado] for estado in inventario.ESTADOS)


SECCIONES = {
    "Instrumentos": instrumentos,
    "Actos modificatorios por norma y período de publicación": periodos,
    "Votaciones de las 36 reformas por período y órgano": rondas,
    "Registros de proyectos por período y cámara": registros,
    "Inventario nacional por materia": nacional,
}
