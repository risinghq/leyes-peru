import csv
import re
from collections import Counter
from datetime import date

from leyes.corpus import ROOT, exigir_https, leer_json, registros

CAMPOS = ("proyecto", "presentacion", "estado", "titulo")
IDENTIFICADOR = re.compile(r"(\d{5})(?:/\d{4}|-\d{4}-\d{4})-[A-Z]+")
PORTAL = "https://wb2server.congreso.gob.pe/spley-portal/#/expediente"
CAMARAS = {"C": "Congreso", "S": "Senado", "D": "Cámara de Diputados"}


def catalogo():
    return leer_json("catalogo/proyectos.json")


def periodos():
    return catalogo()["periodos"]


def periodo(clave):
    if clave not in periodos():
        raise ValueError(f"período fuera de la cobertura: {clave}")
    return periodos()[clave]


def leer_registro(ruta):
    with ruta.open(encoding="utf-8", newline="") as flujo:
        lector = csv.DictReader(flujo)
        if tuple(lector.fieldnames or ()) != CAMPOS:
            raise ValueError(f"encabezado de registro inválido: {ruta.name}")
        yield from lector


def filas(clave):
    for codigo, camara in periodo(clave)["camaras"].items():
        for fila in leer_registro(ROOT / camara["archivo"]):
            yield codigo, fila


def disposicion(estado):
    for clase, estados in catalogo()["disposiciones"].items():
        if estado in estados:
            return clase
    raise ValueError(f"estado de proyecto sin clasificar: {estado}")


def numero(proyecto):
    hallazgo = IDENTIFICADOR.fullmatch(proyecto)
    if hallazgo is None:
        raise ValueError(f"número de proyecto inválido: {proyecto}")
    return int(hallazgo[1])


def enlace(clave, proyecto):
    return f"{PORTAL}/{clave}/{numero(proyecto)}" if clave == "2021" else f"{PORTAL}/search"


def buscar(consulta="", estado=None, clase=None, clave=None):
    if clase is not None and clase not in catalogo()["disposiciones"]:
        raise ValueError(f"disposición desconocida: {clase}. Opciones: {', '.join(catalogo()['disposiciones'])}")

    aguja = consulta.casefold()
    for elegido in [clave] if clave else periodos():
        for _, fila in filas(elegido):
            if estado and fila["estado"].casefold() != estado.casefold():
                continue
            if clase and disposicion(fila["estado"]) != clase:
                continue
            if aguja in f'{fila["proyecto"]} {fila["titulo"]}'.casefold():
                yield elegido, fila


def por_numero(clave):
    return {numero(fila["proyecto"]): fila for codigo, fila in filas(clave) if codigo == "C"}


def fichas():
    return registros("proyectos")


def ficha(clave):
    if clave not in fichas():
        raise ValueError(f"expediente fuera de la cobertura: {clave}")
    return fichas()[clave]


def recuento(clave):
    cuentas = {codigo: Counter() for codigo in periodo(clave)["camaras"]}
    for codigo, fila in filas(clave):
        cuentas[codigo][disposicion(fila["estado"])] += 1
    return cuentas


def comparar(anteriores, nuevas):
    viejas = {fila["proyecto"]: fila for fila in anteriores}
    recientes = {fila["proyecto"]: fila for fila in nuevas}
    ausentes = sorted(viejas.keys() - recientes.keys())
    if ausentes:
        raise ValueError(f"la captura omite proyectos ya registrados: {ausentes[:5]}")

    for clave, fila in recientes.items():
        anterior = viejas.get(clave)
        if anterior is None:
            yield clave, "nuevo", "", fila["estado"]
            continue
        for campo in CAMPOS[1:]:
            if anterior[campo] != fila[campo]:
                yield clave, campo, anterior[campo], fila[campo]


def revisar_registros():
    exigir_https(catalogo()["fuente"])
    for clave, captura in periodos().items():
        for codigo, camara in captura["camaras"].items():
            date.fromisoformat(camara["captura"])
            total = revisar_registro(ROOT / camara["archivo"])
            if total != camara["registros"]:
                raise ValueError(f"total de proyectos distinto del publicado para {clave}, {CAMARAS[codigo]}")
            yield clave, CAMARAS[codigo], total


def revisar_registro(ruta):
    vistos = set()
    for fila in leer_registro(ruta):
        proyecto = fila["proyecto"]
        date.fromisoformat(fila["presentacion"])
        disposicion(fila["estado"])
        if not IDENTIFICADOR.fullmatch(proyecto) or proyecto in vistos or not fila["titulo"]:
            raise ValueError(f"registro de proyecto incompleto o duplicado: {proyecto}")
        vistos.add(proyecto)
    return len(vistos)


def revisar_fichas(votaciones):
    for clave, expediente in fichas().items():
        exigir_https(expediente["fuente"])
        for votacion in expediente.get("votaciones", ()):
            if votacion not in votaciones:
                raise ValueError(f"votación sin registro en el proyecto {clave}: {votacion}")
        presentacion, resultado = expediente["presentacion"], expediente["resultado_fecha"]
        if None in (presentacion, resultado) and not expediente.get("brechas"):
            raise ValueError(f"proyecto sin fecha y sin brecha declarada: {clave}")
        if presentacion and resultado and date.fromisoformat(resultado) < date.fromisoformat(presentacion):
            raise ValueError(f"resultado anterior a la presentación del proyecto: {clave}")
    return len(fichas())
