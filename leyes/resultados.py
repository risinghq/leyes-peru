"""Lo que el archivo entero necesita de cada norma: sus medidas, sus actos y sus archivos derivados.

Cada norma se lee y se contrasta por separado, en varios procesos. El resultado
se guarda fuera de Git y vale mientras no cambie nada de lo que la norma lee.
"""

import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from functools import cache

from leyes import carpeta, compilacion, contraste, fuentes, normas, spij
from leyes.corpus import ROOT, a_json

GUARDADOS = ROOT / ".cache/normas"


@dataclass(frozen=True)
class Resultado:
    medidas: dict
    actos: dict
    """La publicación de cada acto que modifica la norma y las unidades que cambia."""
    derivados: dict
    fallo: str | None
    """La primera regla que la norma incumple."""


def medir(clave):
    norma = compilacion.lectura(clave)
    numeros = {str(numero) for numero in range(1, compilacion.instrumento(clave)["articulos"] + 1)}
    medidas = {
        "articulos": len({unidad.id for unidad in norma.unidades if unidad.clase == "articulo"}),
        "numerados": len(numeros & {unidad.id for unidad in norma.unidades}),
        "unidades": len(norma.unidades),
        "versiones": sum(len(spij.versiones(unidad)) for unidad in norma.unidades),
        "revision": normas.cuenta_de_revision(clave),
    }
    if contraste.tiene_referencia(clave):
        iguales, distintos = contraste.acuerdo(clave)
        medidas["contraste"] = {
            "iguales": iguales,
            "distintos": len(distintos),
            "ausentes": len(contraste.ausentes(clave)),
            "por_decidir": contraste.por_decidir(clave),
        }
    return medidas


def actos_que_modifican(clave):
    actos = {}
    for cambio in compilacion.lectura(clave).cambios:
        acto = actos.setdefault(cambio.acto.id, {"publicacion": cambio.acto.publicacion.isoformat(), "unidades": []})
        if cambio.unidad not in acto["unidades"]:
            acto["unidades"].append(cambio.unidad)
    return actos


def primer_fallo(clave):
    try:
        normas.revisar_codigo(clave)
    except ValueError as error:
        return str(error)
    return None


def calcular(clave):
    return Resultado(medir(clave), actos_que_modifican(clave), normas.derivados(clave), primer_fallo(clave))


def cadenas(dato):
    if isinstance(dato, str):
        yield dato
    elif isinstance(dato, dict):
        for nombre, valor in dato.items():
            yield nombre
            yield from cadenas(valor)
    elif isinstance(dato, list):
        for valor in dato:
            yield from cadenas(valor)


def citas(clave):
    """Todo lo que nombra la carpeta de la norma, y lo que nombran los registros de los actos que cita."""
    propias = {cadena for pieza in carpeta.PIEZAS for cadena in cadenas(carpeta.leer(clave, pieza))}
    actos = compilacion.actos()
    return propias.union(*(cadenas(actos[cadena]) for cadena in propias & actos.keys()))


def archivos_leidos(clave):
    """Los archivos de la norma y los que cita: capturas, publicaciones, compilaciones y otras normas."""
    leidos = set((ROOT / carpeta.NORMAS / clave).iterdir())
    for cadena in citas(clave):
        captura = cadena.partition(":")[0]
        if captura in fuentes.indice():
            texto = ROOT / fuentes.fuente(captura)["archivo"]
            leidos |= {texto, texto.with_suffix(".json")}
        if cadena in contraste.compilaciones():
            leidos.add(ROOT / contraste.COMPILACIONES / f"{cadena}.txt")
        if cadena in carpeta.fichas():
            leidos.update((ROOT / carpeta.NORMAS / cadena).iterdir())
    return leidos


def huella_de(archivos):
    renglones = (f"{ruta.relative_to(ROOT)} {fuentes.resumen(ruta.read_bytes())}" for ruta in sorted(archivos))
    return fuentes.resumen("\n".join(renglones).encode("utf-8"))


@cache
def huella_comun():
    """El programa y los actos, que el lector consulta para cualquier norma."""
    archivos = [*(ROOT / "leyes").glob("*.py"), *(ROOT / "catalogo/actos").glob("*.json")]
    return f"{sys.version} {huella_de(archivos)}"


def huella(clave):
    return hashlib.sha256(f"{huella_comun()} {huella_de(archivos_leidos(clave))}".encode()).hexdigest()


def guardado(clave, vigente):
    ruta = GUARDADOS / f"{clave}.json"
    if not ruta.is_file():
        return None
    registro = json.loads(ruta.read_text(encoding="utf-8"))
    return Resultado(**registro["resultado"]) if registro["huella"] == vigente else None


def guardar(clave, vigente, resultado):
    """Reemplaza el archivo de una vez, porque otra orden puede estar leyéndolo."""
    GUARDADOS.mkdir(parents=True, exist_ok=True)
    provisional = GUARDADOS / f"{clave}.{os.getpid()}.tmp"
    provisional.write_text(a_json({"huella": vigente, "resultado": asdict(resultado)}), encoding="utf-8")
    provisional.replace(GUARDADOS / f"{clave}.json")


def calcular_varias(claves):
    if len(claves) < 2:
        yield from map(calcular, claves)
        return
    with ProcessPoolExecutor(min(len(claves), os.cpu_count())) as procesos:
        yield from procesos.map(calcular, claves)


@cache
def todos():
    huellas = {clave: huella(clave) for clave in normas.codigos()}
    hallados = {clave: guardado(clave, vigente) for clave, vigente in huellas.items()}

    pendientes = [clave for clave, resultado in hallados.items() if resultado is None]
    for clave, resultado in zip(pendientes, calcular_varias(pendientes)):
        guardar(clave, huellas[clave], resultado)
        hallados[clave] = resultado
    return hallados


def olvidar():
    todos.cache_clear()
    huella_comun.cache_clear()


def al_dia(nombre, contenido):
    ruta = ROOT / nombre
    return ruta.is_file() and ruta.read_text(encoding="utf-8") == contenido


def construir():
    derivados = {nombre: texto for resultado in todos().values() for nombre, texto in resultado.derivados.items()}
    cambiados = [nombre for nombre, contenido in derivados.items() if not al_dia(nombre, contenido)]
    for nombre in cambiados:
        (ROOT / nombre).write_text(derivados[nombre], encoding="utf-8")
    return len(derivados), len(cambiados)


def revisar():
    """Comprueba cada norma y devuelve su número de artículos."""
    for clave, resultado in todos().items():
        if resultado.fallo:
            raise ValueError(resultado.fallo)
        for nombre, contenido in resultado.derivados.items():
            if not al_dia(nombre, contenido):
                raise ValueError(f"{nombre} no se reproduce desde la captura: ejecute «construir»")
        yield clave, resultado.medidas["articulos"]
