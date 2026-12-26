"""Lectura de los registros de proyectos del archivo histórico del Congreso (www2)."""

import re
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from urllib.request import urlopen

POR_PAGINA = 1000
A_LA_VEZ = 4

ENTRADA = re.compile(r"<viewentry .*?</viewentry>", re.DOTALL)
COLUMNA = re.compile(r"<entrydata [^>]*>\s*<(text|datetime)>(.*?)</\1>", re.DOTALL)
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


def descargar(vista):
    primera = pedir(vista, 1)
    total = int(TOTAL.search(primera)[1])
    with ThreadPoolExecutor(A_LA_VEZ) as grupo:
        resto = list(grupo.map(lambda inicio: pedir(vista, inicio), range(POR_PAGINA + 1, total + 1, POR_PAGINA)))

    filas = [leer_fila(entrada) for pagina in (primera, *resto) for entrada in ENTRADA.findall(pagina)]
    if len(filas) != total or len({fila["proyecto"] for fila in filas}) != total:
        raise ValueError(f"la descarga contiene filas duplicadas o faltantes: {vista}")
    return sorted(filas, key=lambda fila: fila["proyecto"])
