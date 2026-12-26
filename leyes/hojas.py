"""Las listas de nombres que imprimen las hojas de votación de las leyes que modifican los códigos."""

import csv
from collections import Counter
from hashlib import sha1

from leyes import congresistas, expedientes
from leyes.corpus import ROOT
from leyes.votaciones import SENTIDOS, palabras

CARPETA = ROOT / "votaciones" / "leyes"


def documento(fuente):
    """Identifica el PDF, que puede reunir varias hojas."""
    return sha1(fuente.partition("#")[0].encode()).hexdigest()[:12]


def clave(paso):
    """El nombre del archivo sale de la fecha y de la fuente: las leyes que citan la misma hoja comparten su lista."""
    return f'{paso["fecha"]}-{sha1(paso["fuente"].encode()).hexdigest()[:8]}'


def pasos_con_recuento():
    for ley, registro in expedientes.catalogo().items():
        for paso in registro.get("seguimientos", ()):
            if "votos" in paso:
                yield ley, paso


def pasos_sin_lista():
    """Los recuentos que aún esperan su lista: el Congreso publica nombres desde 2001 y nada explica que falten."""
    for ley, paso in pasos_con_recuento():
        if paso["fecha"] >= congresistas.PRIMERA_FECHA and "sin_lista" not in paso and not tiene_lista(paso):
            yield ley, paso


def ruta(paso):
    return CARPETA / f"{clave(paso)}.csv"


def tiene_lista(paso):
    return "votos" in paso and "fuente" in paso and ruta(paso).is_file()


def lista(paso):
    with ruta(paso).open(encoding="utf-8", newline="") as flujo:
        lector = csv.DictReader(flujo)
        if lector.fieldnames != ["name", "vote"]:
            raise ValueError(f"encabezado nominal inválido: {ruta(paso).name}")
        return [(fila["name"], fila["vote"]) for fila in lector]


def votos_de(congresista):
    buscado = palabras(congresista)
    for ley, paso in pasos_con_recuento():
        if tiene_lista(paso):
            for nombre, voto in lista(paso):
                if buscado <= palabras(nombre):
                    yield ley, paso, nombre, voto


def revisar_lista(ley, paso):
    filas = lista(paso)
    nombres = [nombre for nombre, _ in filas]
    cuentas = Counter(voto for _, voto in filas)
    if "sin_lista" in paso:
        raise ValueError(f"lista de un recuento que se declara sin lista en {ley}, {paso['fecha']}: {ruta(paso).name}")
    if ajenos := set(nombres) - congresistas.miembros(paso["fecha"]).keys():
        raise ValueError(f"nombres fuera de la relación de congresistas en {ruta(paso).name}: {sorted(ajenos)}")
    if len(set(nombres)) != len(nombres):
        raise ValueError(f"nombres duplicados: {ruta(paso).name}")
    if cuentas.keys() - set(SENTIDOS) or any(cuentas[sentido] != paso["votos"].get(sentido, 0) for sentido in SENTIDOS):
        raise ValueError(f"la lista no suma el recuento de {ley}, {paso['fecha']}: {ruta(paso).name}")
    return len(filas)


def revisar():
    citadas = {}
    for ley, paso in pasos_con_recuento():
        if tiene_lista(paso):
            citadas[ruta(paso).name] = revisar_lista(ley, paso)
    if sobrantes := {archivo.name for archivo in CARPETA.glob("*.csv")} - citadas.keys():
        raise ValueError(f"listas que ningún expediente cita: {sorted(sobrantes)}")
    if faltantes := [f"{ley}, {paso['fecha']}" for ley, paso in pasos_sin_lista()]:
        raise ValueError(f"recuentos sin lista de nombres ni motivo: {faltantes}")
    return len(citadas), sum(citadas.values())
