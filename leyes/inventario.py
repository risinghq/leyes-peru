import csv
from datetime import date

from leyes import compilacion
from leyes.corpus import ROOT, exigir_https, leer_json

CAMPOS = ("id", "titulo", "norma", "materia")
ESTADOS = ("verificado", "en revisión", "pendiente")


def catalogo():
    return leer_json("catalogo/inventario.json")


def filas():
    with (ROOT / catalogo()["archivo"]).open(encoding="utf-8", newline="") as flujo:
        lector = csv.DictReader(flujo)
        if tuple(lector.fieldnames or ()) != CAMPOS:
            raise ValueError("encabezado de inventario inválido")
        return list(lector)


def cubiertas():
    """Los instrumentos de cada fila: el Diario Oficial reúne varios en una sola edición."""
    por_fila = {}
    for clave, registro in compilacion.instrumentos().items():
        if "inventario" in registro:
            por_fila.setdefault(registro["inventario"], {})[clave] = registro["estado"]
    return por_fila


def estados():
    ingeridas = cubiertas()
    for fila in filas():
        propios = ingeridas.get(fila["id"], {})
        estado = max(propios.values(), key=ESTADOS.index, default="pendiente")
        yield fila, estado, ", ".join(propios)


def comparar(anteriores, nuevas):
    viejas = {fila["id"]: fila for fila in anteriores}
    recientes = {fila["id"]: fila for fila in nuevas}
    ausentes = sorted(viejas.keys() - recientes.keys(), key=int)
    if ausentes:
        raise ValueError(f"la captura omite normas ya registradas: {ausentes[:5]}")

    for clave in sorted(recientes, key=int):
        if clave not in viejas:
            yield clave, "nueva", "", recientes[clave]["titulo"]
        else:
            for campo in CAMPOS[1:]:
                if viejas[clave][campo] != recientes[clave][campo]:
                    yield clave, campo, viejas[clave][campo], recientes[clave][campo]


def revisar():
    exigir_https(catalogo()["fuente"])
    date.fromisoformat(catalogo()["captura"])
    registradas = filas()
    claves = {fila["id"] for fila in registradas}
    if len(claves) != len(registradas) or len(registradas) != catalogo()["registros"]:
        raise ValueError("el inventario nacional tiene filas duplicadas o faltantes")
    if any(not fila["id"].isdigit() or not fila["titulo"] or not fila["materia"] for fila in registradas):
        raise ValueError("fila de inventario incompleta")
    if cubiertas().keys() - claves:
        raise ValueError(f"instrumentos ausentes del inventario: {sorted(cubiertas().keys() - claves)}")
    return len(registradas)
