"""El proyecto que el archivo histórico del Congreso publica como origen de cada ley."""

import csv
from functools import cache

from leyes import proyectos
from leyes.corpus import ROOT, exigir_https

ARCHIVO = "proyectos/leyes-1995-2021.csv"
CAMPOS = ("periodo", "expediente", "proyecto", "ley")


@cache
def por_ley():
    leyes = {}
    with (ROOT / ARCHIVO).open(encoding="utf-8", newline="") as flujo:
        lector = csv.DictReader(flujo)
        if tuple(lector.fieldnames or ()) != CAMPOS:
            raise ValueError(f"encabezado de vínculos inválido: {ARCHIVO}")
        for fila in lector:
            leyes.setdefault(f"ley-{fila['ley']}", []).append(fila)
    return leyes


def vistas():
    """La vista de expedientes digitales de cada período del archivo histórico."""
    return {clave: datos["expedientes"] for clave, datos in proyectos.periodos().items() if "expedientes" in datos}


def paginas(ley):
    return [f"{vistas()[fila['periodo']]}/{fila['expediente']}" for fila in por_ley().get(ley, ())]


def verificar(ley, registrados):
    """Exige que el registro de una ley incluya el proyecto que el Congreso le atribuye."""
    propios = {(proyectos.periodo_de(proyectos.anio_de(proyecto)), proyectos.numero(proyecto)) for proyecto in registrados}
    for fila in por_ley().get(ley, ()):
        if (fila["periodo"], int(fila["proyecto"])) not in propios:
            raise ValueError(f"proyecto {fila['proyecto']} del período {fila['periodo']} ausente del registro de {ley}")


def revisar():
    for vista in vistas().values():
        exigir_https(vista)
    return len(por_ley())
