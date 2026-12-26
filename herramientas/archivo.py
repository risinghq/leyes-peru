"""Lectura de los registros de proyectos del archivo histórico del Congreso (www2)."""

import re
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from urllib.request import urlopen

POR_PAGINA = 1000
A_LA_VEZ = 4

ENTRADA = re.compile(r"<viewentry .*?</viewentry>", re.DOTALL)
COLUMNA = re.compile(r"<entrydata [^>]*>\s*<(text|datetime)>(.*?)</\1>", re.DOTALL)
CAMPO = re.compile(r'<entrydata [^>]*name="(\w+)"[^>]*>\s*<text>(.*?)</text>', re.DOTALL)
PROYECTO = re.compile(r"\d{5}\b")
TOTAL = re.compile(r'toplevelentries="(\d+)"')


def pedir(vista, inicio):
    with urlopen(f"{vista}?ReadViewEntries&Start={inicio}&Count={POR_PAGINA}", timeout=60) as respuesta:
        return respuesta.read().decode("utf-8")


def plano(crudo):
    # El servidor guarda HTML dentro del XML, por eso el texto viene escapado dos veces.
    sin_marcas = re.sub(r"<[^>]*>", " ", unescape(unescape(crudo)))
    return " ".join(sin_marcas.strip(" []").split())


def leer_fila(entrada):
    columnas = COLUMNA.findall(entrada)
    textos = [texto for tipo, valor in columnas if tipo == "text" and (texto := plano(valor))]
    # Algunas vistas dan antes la fecha de actualización. La presentación es siempre la última.
    dia = [valor for tipo, valor in columnas if tipo == "datetime"][-1]
    return {
        "proyecto": textos[0],
        "presentacion": f"{dia[:4]}-{dia[4:6]}-{dia[6:8]}",
        "estado": textos[1],
        "titulo": " ".join(textos[2:]),
    }


def entradas(vista):
    primera = pedir(vista, 1)
    total = int(TOTAL.search(primera)[1])
    with ThreadPoolExecutor(A_LA_VEZ) as grupo:
        resto = list(grupo.map(lambda inicio: pedir(vista, inicio), range(POR_PAGINA + 1, total + 1, POR_PAGINA)))

    halladas = [entrada for pagina in (primera, *resto) for entrada in ENTRADA.findall(pagina)]
    # Una vista puede dar más filas que las que anuncia, nunca menos.
    if len(halladas) < total:
        raise ValueError(f"la descarga contiene {len(halladas)} filas y la vista anuncia {total}: {vista}")
    return halladas


def descargar(vista):
    filas = [leer_fila(entrada) for entrada in entradas(vista)]
    if len({fila["proyecto"] for fila in filas}) != len(filas):
        raise ValueError(f"la descarga contiene filas duplicadas: {vista}")
    return sorted(filas, key=lambda fila: fila["proyecto"])


def leer_vinculo(entrada):
    """El expediente, su proyecto y su ley, o None si la fila no es de un proyecto publicado como ley."""
    campos = {nombre: plano(valor) for nombre, valor in CAMPO.findall(entrada)}
    expediente = PROYECTO.match(campos.get("numexp", ""))
    # El expediente puede llevar un número errado: el 00692 de 2001 es del proyecto 00629.
    proyecto = PROYECTO.match(campos.get("num", "")) or expediente
    # La misma columna guarda resoluciones legislativas, como "006-2016-2017-CR".
    ley = re.fullmatch(r"\d{5}", campos.get("numley", ""))
    return (expediente[0], proyecto[0], ley[0]) if expediente and ley else None


def descargar_vinculos(vista):
    return sorted({vinculo for entrada in entradas(vista) if (vinculo := leer_vinculo(entrada))})
