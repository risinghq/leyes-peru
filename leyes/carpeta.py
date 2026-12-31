"""La carpeta de cada norma en `catalogo/normas`: su ficha y todo lo que se decidió sobre ella."""

import os
from functools import cache

from leyes.corpus import ROOT, a_json, leer_json

NORMAS = "catalogo/normas"
FICHA = "ficha"
PIEZAS = {
    FICHA: "título, estado, vigencia y capturas",
    "correcciones": "líneas que la captura copió mal",
    "resoluciones": "decisiones sobre las anotaciones que el lector no resuelve",
    "enmiendas": "cambios que la captura anuncia sin su texto, o posteriores a ella",
    "tablas": "tablas anexas que la captura solo enlaza, y sus cambios",
    "contraste": "decisión sobre cada diferencia con la publicación",
    "suspensiones": "periodos en que un artículo no se aplicó",
    "ultractividad": "artículos derogados que se siguen aplicando",
    "calendario": "comienzo de la norma en cada distrito judicial",
}


def ruta(clave, pieza):
    return f"{NORMAS}/{clave}/{pieza}.json"


@cache
def fichas():
    return {
        archivo.parent.name: leer_json(archivo.relative_to(ROOT))
        for archivo in sorted((ROOT / NORMAS).glob(f"*/{FICHA}.json"))
    }


def leer(clave, pieza):
    """La pieza de la norma, o None: solo tiene archivo la que registra algo."""
    archivo = ruta(clave, pieza)
    return leer_json(archivo) if (ROOT / archivo).is_file() else None


def lista(clave, pieza):
    return leer(clave, pieza) or []


def guardar_ficha(clave, ficha):
    """Reemplaza el archivo de una vez, porque otra orden puede estar leyéndolo."""
    archivo = ROOT / ruta(clave, FICHA)
    archivo.parent.mkdir(exist_ok=True)

    provisional = archivo.with_suffix(f".{os.getpid()}.tmp")
    provisional.write_text(a_json(ficha), encoding="utf-8")
    provisional.replace(archivo)


def revisar():
    """Un archivo con el nombre equivocado no se leería, y sus decisiones faltarían sin aviso."""
    archivos = [archivo.relative_to(ROOT / NORMAS) for archivo in sorted((ROOT / NORMAS).rglob("*")) if archivo.is_file()]
    conocidos = {f"{clave}/{pieza}.json" for clave in fichas() for pieza in PIEZAS}
    if ajenos := [str(archivo) for archivo in archivos if archivo.as_posix() not in conocidos]:
        raise ValueError(f"archivos sin su ficha o con un nombre desconocido en {NORMAS}: {ajenos}")

    for clave, ficha in fichas().items():
        capturas = {parte["id"] for parte in ficha["capturas"]}
        if ajenas := {captura_de(correccion) for correccion in lista(clave, "correcciones")} - capturas:
            raise ValueError(f"correcciones de {clave} sobre una captura que no es suya: {sorted(ajenas)}")
    return len(archivos) - len(fichas())


def captura_de(correccion):
    """La corrección señala su línea o, si vale para cualquiera que empiece igual, solo su captura."""
    return correccion["linea"].partition(":")[0] if "linea" in correccion else correccion["captura"]
