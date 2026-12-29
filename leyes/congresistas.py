from leyes.corpus import leer_json
from leyes.votaciones import identidad

ARCHIVO = "catalogo/congresistas.json"
# El Congreso elegido en 2016 se disolvió en 2019; el de 2020 completó su período con otros miembros.
PERIODOS = (
    ("2001-2006", "2001-07-27"),
    ("2006-2011", "2006-07-27"),
    ("2011-2016", "2011-07-27"),
    ("2016-2019", "2016-07-27"),
    ("2020-2021", "2020-03-16"),
    ("2021-2026", "2021-07-27"),
    ("2026-2031", "2026-07-27"),
)
PRIMERA_FECHA = PERIODOS[0][1]


def catalogo():
    return leer_json(ARCHIVO)


def periodo_de(fecha):
    for periodo, inicio in reversed(PERIODOS):
        if inicio <= fecha:
            return periodo
    raise ValueError(f"fecha anterior a la primera relación de congresistas: {fecha}")


def relacion(fecha, camara=None):
    """El nombre de la relación en el catálogo: desde 2026 hay una por cámara, como `2026-2031-S`."""
    return f"{periodo_de(fecha)}-{camara}" if camara else periodo_de(fecha)


def miembros(paso):
    """Los miembros que podían votar en el paso y las otras formas en que las hojas escriben su nombre."""
    return catalogo()[relacion(paso["fecha"], paso.get("camara"))]


def revisar():
    for periodo, nombres in catalogo().items():
        if periodo.removesuffix("-S").removesuffix("-D") not in dict(PERIODOS):
            raise ValueError(f"período sin fecha de inicio: {periodo}")
        grafias = [identidad(grafia) for nombre, otras in nombres.items() for grafia in (nombre, *otras)]
        if len(set(grafias)) != len(grafias):
            raise ValueError(f"congresista repetido en la relación de {periodo}")
    return sum(map(len, catalogo().values()))
