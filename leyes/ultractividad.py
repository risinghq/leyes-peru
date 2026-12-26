"""Artículos derogados que se siguen aplicando hasta que otra norma rija en cada distrito judicial.

Las versiones del artículo registran su derogación. Aquí consta hasta cuándo se
aplica su último texto, según el calendario de la norma que lo reemplaza.
"""

from leyes import calendario
from leyes.corpus import exigir_https, leer_json

CATALOGO = "catalogo/ultractividad.json"


def regla(clave, unidad):
    registro = leer_json(CATALOGO).get(clave)
    return registro if registro and unidad in registro["unidades"] else None


def distritos_pendientes(registro, dia):
    distritos = calendario.calendario(registro["reemplazo"])["distritos"]
    return [distrito for distrito in distritos if distrito["desde"] > dia]


def se_aplica(clave, unidad, dia):
    registro = regla(clave, unidad)
    return registro is not None and registro["desde"] <= dia and bool(distritos_pendientes(registro, dia))


def ultimo_texto(versiones, dia):
    return next(version for version in reversed(versiones) if version["desde"] <= dia and version["texto"])


def avisos(clave, unidad, dia, nombre=None):
    registro = regla(clave, unidad)
    yield (
        f'Artículo derogado desde {registro["desde"]} por {registro["acto"]}, que se sigue aplicando: '
        f'«{registro["clausula"]}». Se muestra su último texto. {registro["fuente"]}'
    )
    pendientes = distritos_pendientes(registro, dia)
    if nombre is None:
        total = len(calendario.calendario(registro["reemplazo"])["distritos"])
        yield f"En esta fecha se aplica en {len(pendientes)} de {total} distritos judiciales. Indique uno con --distrito."
        return

    distrito = calendario.buscar_distrito(registro["reemplazo"], nombre)
    estado = "Se aplica" if distrito in pendientes else "Ya no se aplica"
    preposicion = "hasta" if distrito in pendientes else "desde"
    yield f'{estado} en {distrito["nombre"]} {preposicion} {distrito["desde"]}, por {distrito["acto"]}: {distrito["fuente"]}'


def revisar(clave, versiones):
    """Comprueba que cada artículo de la regla exista y esté derogado desde la fecha que la regla indica."""
    registro = leer_json(CATALOGO).get(clave)
    if registro is None:
        return
    exigir_https(registro["fuente"])
    calendario.calendario(registro["reemplazo"])
    for unidad in registro["unidades"]:
        ultima = versiones(unidad)[-1]
        if ultima["texto"] or ultima["desde"] != registro["desde"]:
            raise ValueError(f"artículo ultractivo de {clave} que no se derogó el {registro['desde']}: {unidad}")
