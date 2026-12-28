# /// script
# requires-python = ">=3.12"
# dependencies = ["pdfplumber==0.11.11"]
# ///
"""Importa los índices en PDF de los proyectos de 1980 a 1992 que publica el Archivo del Congreso.

Uso: uv run herramientas/importar-indices.py capturas/indices

Descarga en la carpeta los PDF que falten y escribe un registro por índice en
proyectos/. Imprime el total de filas, que se anota en catalogo/proyectos.json,
y lo que el índice deja en duda: números repetidos, fechas imposibles y celdas
vacías.
"""

import argparse
import csv
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import proyectos
from leyes.corpus import ROOT

ESTADO = "El índice no indica resultado"
COLUMNAS = 9
# El hueco mínimo entre dos palabras, en proporción al tamaño de la letra.
PALABRA = 0.15
# Una celda empieza junto a su borde, en puntos, y tras un hueco que las letras seguidas no dejan.
MARGEN = 2.5
EMPALME = 0.03
ENCABEZADOS = ("N°", "Módulo", "ORDENAMIENTO Y DESCRIPCIÓN")
# Las cámaras recibían proyectos desde la víspera de su instalación.
PLAZOS = {
    "1980": (date(1980, 7, 26), date(1985, 7, 27)),
    "1985": (date(1985, 7, 26), date(1990, 7, 27)),
    "1990": (date(1990, 7, 26), date(1992, 4, 5)),
}

FECHA = re.compile(r"(\d{1,2})°?\s*/(\d{1,2})/(\d{4})")
RANGO = re.compile(r"(\d+) al (\d+)")
DE_OFICIO = re.compile(r"\d+(?:-[A-Z])?/\d\d-[A-Za-z.-]+")
CON_PREFIJO =re.compile(r"([A-Z]+)/?(\d+)")
CON_SUFIJO = re.compile(r"(\d+)(?:\s*-\s*(\d+)|\s*-?\s*([A-Z]))?")
SEPARADOR = re.compile(r"\s*[,/]\s*|\s+y\s+", re.IGNORECASE)


def ruta_del_pdf(carpeta, url):
    return carpeta / unquote(Path(urlsplit(url).path).name)


def descargar(url, ruta):
    if ruta.is_file():
        return
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(url, timeout=120) as respuesta:
        contenido = respuesta.read()
    if not contenido.startswith(b"%PDF"):
        raise ValueError(f"la respuesta no es un PDF: {url}")
    ruta.write_bytes(contenido)


def tablas(ruta):
    """Las filas de cada tabla con su página, sin los encabezados."""
    with pdfplumber.open(ruta) as pdf:
        for numero, pagina in enumerate(pdf.pages, start=1):
            for celdas in completar(filas_de(pagina), numero):
                if not es_encabezado(celdas):
                    yield numero, celdas
            pagina.close()


def filas_de(pagina):
    """Lee las celdas en el orden en que el PDF escribe sus letras.

    Un texto largo se sale de su celda e invade la de al lado o la de abajo.
    Leídas por posición, sus últimas letras quedarían dentro de un texto ajeno.
    """
    rejilla = [fila for tabla in pagina.find_tables() for fila in rejilla_de(tabla)]
    textos = {celda: "" for fila in rejilla for celda in fila}
    celda = previa = None
    for letra in pagina.chars:
        hueco = hueco_entre(previa, letra)
        if hueco is None:
            celda = celda_del_renglon(textos, letra, celda)
            separador = "\n"
        elif empieza_celda(propia := celda_de(textos, letra), celda, previa, letra):
            celda = propia
            separador = "\n"
        else:
            separador = " " if hueco > PALABRA else ""
        if celda:
            textos[celda] += (separador if textos[celda] else "") + letra["text"]
        previa = letra
    return [[textos[celda] for celda in fila] for fila in rejilla]


def rejilla_de(tabla):
    """Las celdas de cada fila. La que pdfplumber omite se deduce de su fila y su columna."""
    filas = [fila.cells for fila in tabla.rows]
    columnas = [next(celda for celda in columna if celda) for columna in zip(*filas)]
    for celdas in filas:
        _, arriba, _, abajo = next(celda for celda in celdas if celda)
        yield [
            celda or (izquierda, arriba, derecha, abajo)
            for celda, (izquierda, _, derecha, _) in zip(celdas, columnas)
        ]


def hueco_entre(previa, letra):
    """El espacio entre dos letras en proporción a su tamaño, o None si la segunda empieza otro renglón."""
    if previa is None or abs(letra["top"] - previa["top"]) > letra["size"] / 4:
        return None
    hueco = (letra["x0"] - previa["x1"]) / letra["size"]
    return hueco if -0.5 < hueco < 0.6 else None


def celda_del_renglon(celdas, letra, anterior):
    """La celda donde empieza un renglón, o la anterior si el renglón es suyo y se sale por debajo."""
    propia = celda_de(celdas, letra)
    if anterior is None or propia == anterior:
        return propia
    izquierda, _, derecha, abajo = anterior
    se_sale = izquierda <= letra["x0"] < derecha and abs(letra["top"] - abajo) < letra["size"]
    dentro = propia is not None and letra["top"] >= propia[1]
    return anterior if se_sale and not dentro else propia


def empieza_celda(propia, anterior, previa, letra):
    """Si la letra abre otra celda a la altura del renglón anterior, y no es un texto que se sale."""
    if propia in (None, anterior) or not 0 <= letra["x0"] - propia[0] < MARGEN:
        return False
    return hueco_entre(previa, letra) > EMPALME or previa["text"] in ".)"


def celda_de(celdas, letra):
    x, y = (letra["x0"] + letra["x1"]) / 2, (letra["top"] + letra["bottom"]) / 2
    for celda in celdas:
        izquierda, arriba, derecha, abajo = celda
        if izquierda <= x < derecha and arriba <= y < abajo:
            return celda
    return None


def completar(filas, pagina):
    """Une la fila que pdfplumber parte en dos donde a la tabla le falta la celda del período."""
    trozo = None
    for celdas in filas:
        if len(celdas) == COLUMNAS:
            yield celdas
        elif trozo is None:
            trozo = celdas
        else:
            yield [*trozo, None, *celdas]
            trozo = None
    if trozo is not None:
        raise ValueError(f"fila incompleta en la página {pagina}: {trozo}")


def es_encabezado(celdas):
    return (celdas[0] or "").startswith(ENCABEZADOS) or not any(celdas[:6])


def texto(celda):
    """Une los renglones de una celda. Un guion al final de renglón queda pegado a lo que sigue."""
    return " ".join(re.sub(r"-\n", "-", celda or "").split())


def numeros(celda):
    """Los números de proyecto de una celda: la mayoría trae uno, y algunas una lista o un rango."""
    impreso = texto(celda).strip("./ ")
    if not impreso:
        return ["SN"]
    if DE_OFICIO.fullmatch(oficio := impreso.replace(" ", "")):
        return [oficio]
    if rango := RANGO.fullmatch(impreso):
        return [f"{numero:05d}" for numero in range(int(rango[1]), int(rango[2]) + 1)]
    if prefijado := CON_PREFIJO.fullmatch(impreso):
        return [f"{prefijado[1]}/{prefijado[2]}"]
    return [numero_con_sufijo(parte) for parte in SEPARADOR.split(impreso)]


def numero_con_sufijo(impreso):
    # El Senado de 1980 imprime 10.86 entre el 1085 y el 1087.
    partes = CON_SUFIJO.fullmatch(impreso.replace(".", ""))
    if partes is None:
        raise ValueError(f"número de proyecto ilegible: {impreso}")
    orden, copia, letra = partes.groups()
    return f"{int(orden):05d}" + (f"-{copia}" if copia else letra or "")


def presentacion(impresa, clave):
    """La fecha en ISO, o None si la impresa no existe o cae fuera del período."""
    partes = FECHA.fullmatch(impresa.rstrip(".-"))
    if partes is None:
        return None
    dia, mes, anio = map(int, partes.groups())
    try:
        fecha = date(anio, mes, dia)
    except ValueError:
        return None
    desde, hasta = PLAZOS[clave]
    return fecha.isoformat() if desde <= fecha <= hasta else None


def leer_indice(ruta, clave, camara):
    filas = []
    for pagina, (numero, fecha, _, sede, titulo, autores, *_) in tablas(ruta):
        if not numero and not fecha:
            filas[-1]["titulo"] += " " + texto(titulo)
            filas[-1]["autores"] = f"{filas[-1]['autores']} {texto(autores)}".strip()
            continue

        # El índice de Diputados de 1990 incluye proyectos del Senado con su propia numeración.
        codigo = "S" if texto(sede).startswith("Senado") else camara
        impresa = texto(fecha)
        iso = presentacion(impresa, clave)
        filas.append(
            {
                "proyecto": ",".join(f"{uno}/{clave}-{codigo}" for uno in numeros(numero)),
                "presentacion": iso or "",
                "estado": ESTADO,
                "titulo": texto(titulo),
                "autores": texto(autores),
                "fecha_impresa": "" if iso else impresa,
                "pagina": pagina,
            }
        )
    return filas


def dudas(filas):
    veces = Counter(fila["proyecto"] for fila in filas)

    def donde(condicion):
        return [f"{fila['proyecto']} (p. {fila['pagina']})" for fila in filas if condicion(fila)]

    yield "números repetidos", [proyecto for proyecto, cuantas in veces.items() if cuantas > 1]
    yield "sin número", donde(lambda fila: fila["proyecto"].startswith("SN/"))
    yield "sin fecha válida", donde(lambda fila: not fila["presentacion"])
    yield "sin descripción", donde(lambda fila: not fila["titulo"])
    yield "sin autor", donde(lambda fila: not fila["autores"])


def escribir(ruta, filas):
    with ruta.open("w", encoding="utf-8", newline="") as flujo:
        escritor = csv.DictWriter(flujo, proyectos.CAMPOS_DE_INDICE, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def main():
    analizador = argparse.ArgumentParser(description="Importar los índices de proyectos de 1980 a 1992.")
    analizador.add_argument("carpeta", type=Path, help="carpeta de los PDF; se descargan los que falten")
    carpeta = analizador.parse_args().carpeta

    indices = [
        (clave, camara, registro)
        for clave, periodo in proyectos.periodos().items()
        for camara, registro in periodo["camaras"].items()
        if proyectos.es_indice(registro)
    ]
    for _, _, registro in indices:
        descargar(registro["indice"], ruta_del_pdf(carpeta, registro["indice"]))

    with ProcessPoolExecutor(max_workers=2) as grupo:
        lecturas = [
            grupo.submit(leer_indice, ruta_del_pdf(carpeta, registro["indice"]), clave, camara)
            for clave, camara, registro in indices
        ]

    for (_, _, registro), lectura in zip(indices, lecturas):
        filas = lectura.result()
        escribir(ROOT / registro["archivo"], filas)
        print(f"{registro['archivo']}: {len(filas)} filas")
        for duda, casos in dudas(filas):
            print(f"  {duda}: {', '.join(casos) or 'ninguno'}")


if __name__ == "__main__":
    main()
