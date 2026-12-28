"""Artículos cuya aplicación una ley suspendió por un tiempo.

La suspensión no cambia el texto ni lo deroga, así que las versiones del
artículo no la muestran. Aquí consta qué ley la dispuso, desde cuándo y hasta
cuándo.
"""

from leyes import gramatica
from leyes.corpus import exigir_https, leer_json

CATALOGO = "catalogo/suspensiones.json"
SIN_CESE = "9999-12-31"
"""Un texto temporal que ninguna norma prorrogó, o una suspensión a la que la ley no puso término."""


def periodos(clave):
    return leer_json(CATALOGO).get(clave, [])


def avisos(clave, unidad, dia):
    for periodo in periodos(clave):
        if unidad not in periodo["unidades"] or not periodo["desde"] <= dia < periodo.get("hasta", SIN_CESE):
            continue
        alcance = periodo.get("partes", {}).get(unidad, "Artículo")
        efecto, texto = ("sin vigencia", "vencido") if periodo.get("vencimiento") else ("en suspenso", "suspendido")
        yield (
            f'{alcance} {efecto} desde {periodo["desde"]} por {periodo["acto"]}: '
            f'«{periodo["clausula"]}». Se muestra el texto {texto}. {periodo["fuente"]}'
        )
        if "hasta" in periodo:
            cese = periodo["cese"]
            yield f'Rige así hasta {periodo["hasta"]}, por {cese["acto"]}: «{cese["clausula"]}». {cese["fuente"]}'
        if "nota" in periodo:
            yield periodo["nota"]


def revisar(clave, unidades):
    """Comprueba que cada periodo caiga sobre un texto y que cada suspensión anotada tenga su periodo."""
    con_texto = {unidad.id: unidad for unidad in unidades if unidad.parrafos}
    for periodo in periodos(clave):
        exigir_https(periodo["fuente"])
        if "hasta" in periodo:
            exigir_https(periodo["cese"]["fuente"])
        elif not periodo.keys() & {"vencimiento", "indefinida"}:
            raise ValueError(f"suspensión de {clave} sin fecha de cese: {periodo['acto']}")
        if periodo["desde"] >= periodo.get("hasta", SIN_CESE):
            raise ValueError(f"suspensión de {clave} que termina antes de empezar: {periodo['acto']}")
        if ajenas := set(periodo.get("partes", {})) - set(periodo["unidades"]):
            raise ValueError(f"parte suspendida de un artículo que {periodo['acto']} no suspende: {sorted(ajenas)}")
        for unidad in periodo["unidades"]:
            if unidad not in con_texto:
                raise ValueError(f"suspensión de un artículo que no existe en {clave}: {unidad}")

    registradas = {(unidad, periodo["acto"]) for periodo in periodos(clave) for unidad in periodo["unidades"]}
    for unidad in con_texto.values():
        for nota in unidad.notas:
            if gramatica.SUSPENSION.search(nota.texto) and (unidad.id, nota.acto) not in registradas:
                raise ValueError(f"suspensión sin registro en {CATALOGO}: {clave}, {unidad.id}, {nota.linea}")
