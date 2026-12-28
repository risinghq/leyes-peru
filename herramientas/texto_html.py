"""Texto de una norma en el HTML de El Peruano, con un párrafo por línea."""

import re
from html.parser import HTMLParser

SEPARAN = {"p", "div", "br", "tr", "li", "table", "h1", "h2", "h3"}
SIN_TEXTO = {"style", "script"}
INVISIBLES = re.compile(r"[\u200b\ufeff]")


class Texto(HTMLParser):
    def __init__(self):
        super().__init__()
        self.trozos = []
        self.ocultos = 0

    def handle_starttag(self, etiqueta, atributos):
        self.ocultos += etiqueta in SIN_TEXTO
        self.separar(etiqueta)

    def handle_endtag(self, etiqueta):
        self.ocultos -= etiqueta in SIN_TEXTO
        self.separar(etiqueta)

    def handle_data(self, dato):
        if not self.ocultos:
            self.trozos.append(re.sub(r"\s+", " ", INVISIBLES.sub("", dato)))

    def separar(self, etiqueta):
        if etiqueta in SEPARAN:
            self.trozos.append("\n")


def extraer(html):
    lector = Texto()
    lector.feed(html)
    lector.close()

    lineas = (linea.strip() for linea in "".join(lector.trozos).split("\n"))
    return "\n".join(filter(None, lineas)) + "\n"
