#!/usr/bin/env python3
"""Tablas de infracciones y sanciones de un PDF: cada fila en una línea, con sus celdas separadas por « | ».

Las notas que siguen a una tabla salen con un párrafo por línea.
"""

import argparse
import html
import re
import subprocess
from dataclasses import dataclass, field
from itertools import groupby
from pathlib import Path

PAGINA = re.compile(r"<page [^>]*>(.*?)</page>", re.S)
PALABRA = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
CABECERA = re.compile(r"infracci(ón|ones) referencia sanción")
VIÑETA = re.compile(r"^[-−–•í]$")
RUBRO = re.compile(r"^\d{1,2}\.$")
NOTA_AL_PIE = re.compile(r"^\(\d{3}\)$")
REFERENCIA = re.compile(r"^(Numerales|Numeral|Artículo|\d+°?)$")
LIGADURA = re.compile(r"(?<=f[il]) (?=[a-záéíóúñ])")
"""La fuente del diario separa las letras «fi» y «fl» del resto de la palabra."""
CABECERA_DE_PAGINA = re.compile(r"NORMAS\s+LEGALES|El Peruano /|/ El Peruano")
CIERRE = re.compile(r"”[.;]?$")
"""La cita de la norma modificatoria termina con la tabla."""
TITULO = re.compile(r"^(\(\d+\) )?[“\"]?TABLA I{1,3}$")
TITULO_CENTRADO = re.compile(r"^PERSONAS [^a-z]*$")
"""A quién se aplica la tabla: cada renglón del título empieza en un margen distinto."""
MISMO_RENGLON = 3
"""Puntos de altura entre dos palabras de un mismo renglón."""


@dataclass
class Palabra:
    x: float
    y: float
    fin: float
    texto: str


@dataclass
class Fila:
    infraccion: list = field(default_factory=list)
    referencia: list = field(default_factory=list)
    sancion: list = field(default_factory=list)

    def linea(self):
        return " | ".join(filter(None, (unir(celda) for celda in (self.infraccion, self.referencia, self.sancion))))


def unir(palabras):
    texto = LIGADURA.sub("", " ".join(palabras))
    texto = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", texto)
    return re.sub(r"(?<=[A-ZÁÉÍÓÚÑ]{3})- (?=[A-ZÁÉÍÓÚÑ]{3})", "", texto)


def leer_columna(pdf, pagina, inicio, fin, arriba, abajo):
    salida = subprocess.run(
        ["pdftotext", "-bbox", "-f", str(pagina), "-l", str(pagina), str(pdf), "-"],
        check=True, capture_output=True, text=True,
    ).stdout
    cuerpo = PAGINA.search(salida)[1]
    palabras = [
        Palabra(float(x), (float(y) + float(alto)) / 2, float(fin_x), html.unescape(texto).strip())
        for x, y, fin_x, alto, texto in PALABRA.findall(cuerpo)
    ]
    return [p for p in palabras if p.texto and inicio <= p.x < fin and arriba <= p.y < abajo]


def renglones(palabras):
    """Las palabras de cada renglón, de izquierda a derecha."""
    actual, altura = [], None
    for palabra in sorted(palabras, key=lambda p: p.y):
        if actual and palabra.y - altura > MISMO_RENGLON:
            yield sorted(actual, key=lambda p: p.x)
            actual = []
        if not actual:
            altura = palabra.y
        actual.append(palabra)
    if actual:
        yield sorted(actual, key=lambda p: p.x)


def es_cabecera(renglon):
    return CABECERA.fullmatch(" ".join(p.texto.lower() for p in renglon)) is not None


class Lector:
    def __init__(self):
        self.lineas = []
        self.fila = None
        self.limites = None
        self.parrafo = []
        self.margen = None

    def leer(self, columna):
        self.margen = min((p.x for p in columna), default=0)
        for renglon in renglones(columna):
            if CABECERA_DE_PAGINA.search(" ".join(p.texto for p in renglon)):
                continue
            if es_cabecera(renglon):
                self.abrir_tabla(renglon)
            elif self.limites:
                self.leer_fila(renglon)
            else:
                self.leer_parrafo(renglon)

    def abrir_tabla(self, renglon):
        self.cerrar_parrafo()
        referencia = renglon[1]
        # La sanción va centrada bajo su título: sus palabras empiezan antes que él, casi junto a la referencia.
        self.limites = referencia.x - 8, referencia.fin - 8
        if not self.lineas or not any(" | " in linea for linea in self.lineas[-1:]):
            self.lineas.append("Infracciones | Referencia | Sanción")

    def leer_fila(self, renglon):
        primera = renglon[0].texto
        termina = primera.lower().startswith("notas") or NOTA_AL_PIE.match(primera) and len(renglon) > 1
        if termina or TITULO.match(" ".join(p.texto for p in renglon)):
            self.cerrar_tabla()
            self.leer_parrafo(renglon)
            return
        if VIÑETA.match(primera) or RUBRO.match(primera):
            self.cerrar_fila()
            self.fila = Fila()
            if RUBRO.match(primera):
                self.fila.infraccion.append(primera)
            renglon = renglon[1:]
        if self.fila is None:
            self.fila = Fila()

        referencia, sancion = self.limites
        for palabra in renglon:
            tolerancia = 25 if palabra.texto in ("Numeral", "Artículo") else 0
            if referencia - tolerancia <= palabra.x < sancion + 14 and REFERENCIA.match(palabra.texto):
                self.fila.referencia.append(palabra.texto)
            elif palabra.x >= sancion:
                self.fila.sancion.append(palabra.texto)
            else:
                self.fila.infraccion.append(palabra.texto)
        if CIERRE.search(renglon[-1].texto):
            self.cerrar_tabla()

    def leer_parrafo(self, renglon):
        primera = renglon[0]
        sangrado = primera.x - self.margen > 6
        if VIÑETA.match(primera.texto) or sangrado:
            self.cerrar_parrafo()
        self.parrafo += [p.texto for p in renglon]

    def cerrar_fila(self):
        if self.fila:
            self.lineas.append(self.fila.linea())
        self.fila = None

    def cerrar_tabla(self):
        self.cerrar_fila()
        self.limites = None

    def cerrar_parrafo(self):
        texto = unir(self.parrafo)
        self.parrafo = []
        if self.lineas and texto.isupper() and TITULO_CENTRADO.match(self.lineas[-1]):
            self.lineas[-1] += f" {texto}"
        elif texto:
            self.lineas.append(texto)

    def cerrar(self):
        self.cerrar_fila()
        self.cerrar_parrafo()
        return self.lineas


def leer_opciones():
    lector = argparse.ArgumentParser(description=__doc__)
    lector.add_argument("pdf", type=Path)
    lector.add_argument("--paginas", required=True, help="primera y última, como 74-85")
    lector.add_argument("--columnas", default="0-10000", help="límites horizontales de cada columna, como 0-297,297-600")
    lector.add_argument("--alto", default="0-10000", help="límites verticales, sin la cabecera ni el pie de la página")
    return lector.parse_args()


def tramo(texto):
    inicio, fin = texto.split("-")
    return int(inicio), int(fin)


def main():
    opciones = leer_opciones()
    primera, ultima = tramo(opciones.paginas)
    columnas = [tramo(columna) for columna in opciones.columnas.split(",")]

    lector = Lector()
    for pagina in range(primera, ultima + 1):
        for inicio, fin in columnas:
            lector.leer(leer_columna(opciones.pdf, pagina, inicio, fin, *tramo(opciones.alto)))
    print("\n".join(lector.cerrar()))


if __name__ == "__main__":
    main()
