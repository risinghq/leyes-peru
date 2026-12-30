#!/usr/bin/env python3
"""Busca las palabras pegadas o partidas y los puntos finales que la captura perdió.

El contraste compara letras y no ve estas erratas. Aquí se compara cada lugar sospechoso con la impresión.
Escribe las correcciones propuestas en la salida de `--guardar`; hay que leerlas antes de incorporarlas.
"""

import argparse
import re
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import chain, pairwise
from operator import itemgetter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import carpeta, compilacion, contraste, fuentes, gramatica, spij
from leyes.corpus import a_json

PALABRA = re.compile(r"[^\W_]+")
GUION_DE_CORTE = re.compile(r"(?<=\w)-[ \t]*\n\s*(?=[a-záéíóúñ])")
ROMANO = re.compile(r"[ivxlc]+")
MARCA_IMPRESA = re.compile(r"[)\"”%]*\s?([.;:,])")
SIN_MARCA = re.compile(r"[\w)%]$")
CIERRE = re.compile(r"[\s\"”»]*(?:\(\*+\)[\s\"”»]*)*$")
"""Las comillas del texto que otra norma cita y las llamadas del SPIJ, que siguen al signo final."""
SEPARADORES = frozenset((" ", "-"))
UNA_LETRA = frozenset("aeouyivx")

VECES_DE_UNA_PALABRA_COMUN = 20
VECES_DE_UNA_PALABRA_RARA = 20
LETRAS_DE_CONTEXTO = 14
LETRAS_DEL_FINAL = 28
"""Bastan para que el final de un párrafo figure una sola vez en la impresión."""


class Impresion:
    """Un texto oficial sin espacios, con el lugar donde empieza cada palabra."""

    def __init__(self, texto):
        self.texto = GUION_DE_CORTE.sub("", texto)
        palabras = list(PALABRA.finditer(self.texto))
        self.letras = "".join(palabra[0].lower() for palabra in palabras)
        self.lugares = [lugar for palabra in palabras for lugar in range(*palabra.span())]
        self.inicios = set()
        letras = 0
        for palabra in palabras:
            self.inicios.add(letras)
            letras += len(palabra[0])

    def ocurrencias(self, buscado):
        lugar = self.letras.find(buscado)
        while lugar >= 0:
            yield lugar
            lugar = self.letras.find(buscado, lugar + 1)

    def cortes(self, antes, palabra, despues):
        """Dónde separa la impresión esa palabra y con qué, en cada lugar donde figura con su contexto."""
        for lugar in self.ocurrencias(antes + palabra + despues):
            inicio = lugar + len(antes)
            yield {corte: self.separador(inicio + corte) for corte in range(1, len(palabra)) if inicio + corte in self.inicios}

    def separador(self, inicio):
        return " ".join(self.texto[self.lugares[inicio - 1] + 1:self.lugares[inicio]].split()) or " "

    def marca_final(self, final):
        """El signo que sigue a esas letras, si figuran una sola vez."""
        halladas = list(self.ocurrencias(final))
        if len(halladas) != 1:
            return None
        ultima = self.lugares[halladas[0] + len(final) - 1]
        marca = MARCA_IMPRESA.match(self.texto, ultima + 1)
        return marca and marca[1]


def renglones(clave):
    """Los renglones que lee el archivo, con las correcciones ya registradas."""
    leidos = compilacion.renglones(clave, compilacion.instrumento(clave))
    return [(linea, gramatica.compactar(renglon)) for linea, renglon in leidos]


def contar(clave):
    palabras = [PALABRA.findall(renglon.lower()) for _, renglon in renglones(clave)]
    return Counter(chain.from_iterable(palabras)), Counter(chain.from_iterable(map(pairwise, palabras)))


def impresiones(clave):
    """Cada impresión de la ley con la dirección que la prueba."""
    referencia = compilacion.instrumento(clave)["contraste"]
    if "compilacion" in referencia:
        direcciones = [contraste.compilada(referencia["compilacion"])["source"]["url"]]
    else:
        direcciones = [fuentes.fuente(fuente)["url"] for fuente in referencia.get("publicaciones") or [referencia["fuente"]]]
    return [(Impresion(texto), direccion) for texto, direccion in zip(contraste.impresos(clave), direcciones, strict=True)]


def es_comun(parte, cuenta):
    if len(parte) == 1 and parte.isalpha():
        return parte in UNA_LETRA
    return parte.isdigit() or bool(ROMANO.fullmatch(parte)) or cuenta[parte] >= VECES_DE_UNA_PALABRA_COMUN


def partir(palabra, cortes):
    return [palabra[inicio:fin] for inicio, fin in pairwise([0, *cortes, len(palabra)])]


def fragmento_unico(renglon, inicio, fin):
    """Amplía el fragmento, palabra por palabra, hasta que el renglón lo tenga una sola vez."""
    while renglon.count(renglon[inicio:fin]) > 1 and inicio > 0:
        inicio = renglon.rfind(" ", 0, inicio - 1) + 1
    return inicio


def suelen_separarse(partes, cuenta, pares):
    """La extracción del impreso también parte palabras: el corte vale si las partes son palabras que se escriben separadas."""
    junta = cuenta["".join(partes)]
    if junta > VECES_DE_UNA_PALABRA_RARA and pares[tuple(partes)] < VECES_DE_UNA_PALABRA_COMUN * junta:
        return False
    return all(es_comun(parte, cuenta) for parte in partes)


def sospechosas(propias, cuenta, pares):
    """Las palabras de la ley que son raras, o que juntan dos que casi siempre van separadas."""
    def junta_dos(palabra):
        return any(suelen_separarse([palabra[:corte], palabra[corte:]], cuenta, pares) for corte in range(1, len(palabra)))

    return {
        palabra for palabra in propias
        if len(palabra) > 1 and not palabra.isdigit() and (cuenta[palabra] <= VECES_DE_UNA_PALABRA_RARA or junta_dos(palabra))
    }


def pegadas(renglon, textos, cuenta, pares, dudosas):
    palabras = list(PALABRA.finditer(renglon))
    corrido = "".join(palabra[0].lower() for palabra in palabras)
    lugar = 0

    for palabra in palabras:
        buscada, inicio = palabra[0].lower(), lugar
        lugar += len(buscada)
        if buscada not in dudosas:
            continue

        antes = corrido[max(0, inicio - LETRAS_DE_CONTEXTO):inicio]
        despues = corrido[lugar:lugar + LETRAS_DE_CONTEXTO]

        for texto, direccion in textos:
            cortes = next((cortes for cortes in texto.cortes(antes, buscada, despues) if cortes), None)
            if cortes and SEPARADORES.issuperset(cortes.values()) and suelen_separarse(partir(buscada, cortes), cuenta, pares):
                separadas = zip(partir(palabra[0], cortes), [*cortes.values(), ""])
                yield palabra.start(), palabra.end(), "".join(chain.from_iterable(separadas)), direccion
                break


def partidas(renglon, textos, cuenta, pares):
    palabras = list(PALABRA.finditer(renglon))
    corrido = "".join(palabra[0].lower() for palabra in palabras)
    lugar = 0

    for una, otra in pairwise(palabras):
        inicio = lugar
        lugar += len(una[0])

        par = (una[0].lower(), otra[0].lower())
        junta = "".join(par)
        if renglon[una.end():otra.start()] != " " or cuenta[junta] < VECES_DE_UNA_PALABRA_COMUN:
            continue
        if pares[par] * VECES_DE_UNA_PALABRA_COMUN > cuenta[junta] and pares[par] > 2:
            continue

        fin = inicio + len(junta)
        antes = corrido[max(0, inicio - LETRAS_DE_CONTEXTO):inicio]
        despues = corrido[fin:fin + LETRAS_DE_CONTEXTO]

        for texto, direccion in textos:
            if any(not cortes for cortes in texto.cortes(antes, junta, despues)):
                yield una.start(), otra.end(), una[0] + otra[0], direccion
                break


def final_perdido(renglon, textos, finales):
    """El signo que la impresión pone al final del renglón y la captura no."""
    cuerpo = CIERRE.sub("", renglon)
    corrido = letras(cuerpo)
    final = corrido[-LETRAS_DEL_FINAL:]
    if not SIN_MARCA.search(cuerpo) or not any(map(corrido.endswith, finales.get(final, ()))):
        return
    for texto, direccion in textos:
        if marca := texto.marca_final(final):
            inicio = cuerpo.rfind(" ", 0, len(cuerpo) - 1) + 1
            yield inicio, len(cuerpo), cuerpo[inicio:] + marca, direccion
            return


def letras(texto):
    return "".join(PALABRA.findall(texto.lower()))


def texto_de_la_ley(clave):
    """Las palabras de todas las versiones y los párrafos sin signo final, por sus últimas letras.

    Con ellos se descartan las notas del SPIJ y los títulos, que también son renglones de la captura.
    """
    unidades = compilacion.lectura(clave).unidades
    textos = [(unidad.clase, version["texto"] or "") for unidad in unidades for version in spij.versiones(unidad)]
    parrafos = {parrafo.strip() for clase, texto in textos if clase != "nivel" for parrafo in texto.split("\n")}
    finales = defaultdict(set)
    for parrafo in parrafos:
        corrido = letras(parrafo)
        if SIN_MARCA.search(parrafo) and "|" not in parrafo and len(corrido) >= LETRAS_DEL_FINAL:
            finales[corrido[-LETRAS_DEL_FINAL:]].add(corrido)
    return set(PALABRA.findall(" ".join(texto for _, texto in textos).lower())), finales


def ubicador(clave, leidos):
    """Dice en qué unidad de la ley está cada renglón."""
    orden = {linea: lugar for lugar, (linea, _) in reversed(list(enumerate(leidos)))}
    comienzos = sorted(
        (orden[unidad.linea], compilacion.titulo(unidad)) for unidad in compilacion.lectura(clave).unidades if unidad.linea in orden
    )
    return lambda linea: comienzos[max(0, bisect_right(comienzos, orden[linea], key=itemgetter(0)) - 1)][1]


def proponer(cuenta, pares, clave):
    if not contraste.tiene_referencia(clave):
        return clave, []
    textos = impresiones(clave)
    propias, finales = texto_de_la_ley(clave)
    dudosas = sospechosas(propias, cuenta, pares)
    leidos = renglones(clave)
    ubicar = ubicador(clave, leidos)

    propuestas = []
    for linea, renglon in leidos:
        halladas = chain(
            pegadas(renglon, textos, cuenta, pares, dudosas), partidas(renglon, textos, cuenta, pares), final_perdido(renglon, textos, finales),
        )
        # De derecha a izquierda: así ninguna corrección cambia el fragmento que busca la siguiente.
        for inicio, fin, lectura, direccion in sorted(halladas, reverse=True):
            desde = fragmento_unico(renglon, inicio, fin)
            propuestas.append({
                "linea": linea,
                "dice": renglon[desde:fin],
                "leer": renglon[desde:inicio] + lectura,
                "fuente": direccion,
                "ubicacion": f"{ubicar(linea)}. Errata de la captura.",
            })
    return clave, propuestas


def main():
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("claves", nargs="*", metavar="CLAVE", help="normas que se revisan; todas si falta")
    analizador.add_argument("--guardar", type=Path, metavar="ARCHIVO", help="archivo para las correcciones propuestas")
    opciones = analizador.parse_args()

    cuenta, pares = Counter(), Counter()
    with ProcessPoolExecutor() as grupo:
        for palabras, vecinas in grupo.map(contar, carpeta.fichas(), chunksize=8):
            cuenta.update(palabras)
            pares.update(vecinas)

    sin_repetir = Counter({par: veces for par, veces in pares.items() if cuenta["".join(par)] >= VECES_DE_UNA_PALABRA_COMUN})
    with ProcessPoolExecutor() as grupo:
        halladas = dict(grupo.map(partial(proponer, cuenta, sin_repetir), opciones.claves or carpeta.fichas(), chunksize=4))

    for clave, propuestas in halladas.items():
        for propuesta in propuestas:
            print(clave, propuesta["linea"], propuesta["dice"], propuesta["leer"], sep="\t")
    if opciones.guardar:
        opciones.guardar.write_text(a_json({clave: suyas for clave, suyas in halladas.items() if suyas}), encoding="utf-8")


if __name__ == "__main__":
    main()
