#!/usr/bin/env python3
"""Añade a catalogo/instrumentos.json una ley cuya captura ya está en el archivo."""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import compilacion, fuentes, gramatica
from leyes.corpus import ROOT, a_json

CATALOGO = "catalogo/instrumentos.json"
CLASES = {"ley": "ley", "dl": "decreto-ley", "dleg": "decreto-legislativo"}
NUMERO = re.compile(r"-(ley|dl|dleg)-(\d+)\Z")
MAXIMO_DE_LINEA = 60


def acto_propio(clave):
    hallado = NUMERO.search(clave)
    if not hallado:
        raise ValueError(f"la clave no termina en ley-N, dl-N o dleg-N: {clave}")
    return f"{CLASES[hallado[1]]}-{hallado[2]}"


def lindero(lineas, numero):
    """El comienzo de la línea y su ocurrencia, que es como el catálogo la señala."""
    texto = " ".join(lineas[numero - 1][1].split())
    if len(texto) > MAXIMO_DE_LINEA:
        texto = texto[:MAXIMO_DE_LINEA].rsplit(" ", 1)[0]
    if not texto:
        raise ValueError(f"la línea {numero} está vacía")

    for ocurrencia in range(1, len(lineas) + 1):
        if compilacion.ubicar(lineas, texto, ocurrencia) == numero - 1:
            return texto, ocurrencia


def cuenta_de_articulos(norma):
    articulos = {unidad.id for unidad in norma.unidades if unidad.clase == "articulo"}
    ultimo = 0
    while str(ultimo + 1) in articulos:
        ultimo += 1
    return ultimo


def borrador(opciones):
    lineas = fuentes.lineas(opciones.captura)
    inicio, ocurrencia = lindero(lineas, opciones.primera)
    fin, ocurrencia_fin = lindero(lineas, opciones.cierre)
    captura = {"id": opciones.captura, "inicio": inicio, "ocurrencia": ocurrencia, "fin": fin}
    if ocurrencia_fin > 1:
        captura["ocurrencia_fin"] = ocurrencia_fin

    publicacion = date.fromisoformat(fuentes.fuente(opciones.captura)["publicacion"])
    desde = opciones.desde.isoformat() if opciones.desde else gramatica.vigencia_ordinaria(acto_propio(opciones.clave), publicacion)
    registro = {"titulo": opciones.titulo, "estado": "en revisión", "desde": desde, "articulos": 0, "capturas": [captura]}
    registro["articulos"] = cuenta_de_articulos(compilacion.componer(opciones.clave, registro))
    return registro


def anadir(clave, registro):
    """Escribe al final: no reordena ni cambia el formato de las entradas que ya están."""
    ruta = ROOT / CATALOGO
    anteriores = ruta.read_text(encoding="utf-8").removesuffix("\n}\n")
    nueva = a_json({clave: registro}).removeprefix("{\n")
    ruta.write_text(f"{anteriores},\n{nueva}", encoding="utf-8")


def leer_opciones():
    lector = argparse.ArgumentParser(description=__doc__)
    lector.add_argument("clave", help="termina en ley-N, dl-N o dleg-N")
    lector.add_argument("captura", help="identificador del SPIJ")
    lector.add_argument("primera", type=int, help="línea de la captura en que empieza el texto")
    lector.add_argument("cierre", type=int, help="línea que sigue al texto, como «Comuníquese»")
    lector.add_argument("--titulo", required=True)
    lector.add_argument("--desde", type=date.fromisoformat, help="si la ley fija su propio inicio de vigencia")
    return lector.parse_args()


def main():
    opciones = leer_opciones()
    if opciones.clave in compilacion.instrumentos():
        raise SystemExit(f"ya está en el catálogo: {opciones.clave}")

    registro = borrador(opciones)
    anadir(opciones.clave, registro)
    print(f"{opciones.clave}\t{registro['desde']}\t{registro['articulos']} artículos")


if __name__ == "__main__":
    main()
