#!/usr/bin/env python3
import argparse
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import texto_html

from leyes import contraste, fuentes
from leyes.corpus import ROOT
from leyes.fuentes import resumen

PORTAL = "https://spij.minjus.gob.pe/spij-ext-web/#/detallenorma/"
DIARIO = "https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma="
EDITORES = {
    "elperuano": ("elperuano", "Diario Oficial El Peruano"),
    "elperuano-en-congreso": ("elperuano", "Diario Oficial El Peruano, publicado por el Congreso de la República"),
    "mtc": ("elperuano", "Ministerio de Transportes y Comunicaciones, texto actualizado"),
    "minem": ("elperuano", "Ministerio de Energía y Minas, texto actualizado y anotado"),
    "produce": ("elperuano", "Ministerio de la Producción"),
    "congreso": ("congreso", "Congreso de la República, Archivo Digital de la Legislación del Perú"),
    "tc": ("tc", "Tribunal Constitucional"),
    "sweet-maxwell": ("sweet-maxwell", "Sweet & Maxwell, Londres"),
}
"""Carpeta y nombre de quien imprimió el texto."""
PRIVADOS = {"sweet-maxwell"}
"""Editores sin carácter oficial: su texto sirve de contraste y no puede respaldar una enmienda."""
PUBLICACION = re.compile(r"\AFecha de Publicación: (\d{1,2}) de (\w+) de (\d{4})\n")
MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def fecha_de_publicacion(texto):
    hallada = PUBLICACION.match(texto)
    if not hallada:
        raise ValueError("la captura no empieza con su fecha de publicación")
    dia, mes, anio = hallada.groups()
    mes = "septiembre" if mes.lower() == "setiembre" else mes.lower()
    return date(int(anio), MESES.index(mes) + 1, int(dia)).isoformat()


def archivar(ubicacion, contenido, ficha):
    if (ROOT / ubicacion).exists():
        raise ValueError(f"ya existe {ubicacion}; una captura nueva entra con «python -m leyes ingerir»")
    fuentes.guardar(ubicacion, contenido, ficha)


def registrar_captura(opciones):
    clave = opciones.archivo.stem
    contenido = opciones.archivo.read_bytes()
    archivar(f"fuentes/spij/{clave}.txt", contenido, {
        "titulo": opciones.titulo,
        "editor": "SPIJ, Ministerio de Justicia y Derechos Humanos",
        "url": PORTAL + clave,
        "oficial": True,
        "publicacion": fecha_de_publicacion(contenido.decode("utf-8")),
        "captura": opciones.captura.isoformat(),
    })


def registrar_publicacion(opciones):
    nombre = opciones.archivo.stem
    texto = opciones.archivo.read_text(encoding="utf-8")
    if opciones.archivo.suffix == ".html":
        texto = texto_html.extraer(texto)
    carpeta, editor = EDITORES[opciones.editor]
    ficha = {
        "titulo": opciones.titulo,
        "editor": editor,
        "url": opciones.url,
        "oficial": opciones.editor not in PRIVADOS,
        "publicacion": opciones.fecha.isoformat(),
        "captura": opciones.captura.isoformat(),
    }
    if opciones.metodo:
        ficha["metodo"] = opciones.metodo
    archivar(f"fuentes/{carpeta}/{nombre}.txt", texto.encode(), ficha)


def registrar_edicion(opciones):
    clave = opciones.archivo.stem
    paginas = " ".join(map(str, opciones.paginas)) + (" --sin-pie" if opciones.sin_pie else "")
    archivar(f"{contraste.COMPILACIONES}/{clave}.txt", opciones.archivo.read_bytes(), {
        "title": opciones.titulo,
        "instrument": opciones.norma,
        "source": {
            "publisher": "Diario Oficial El Peruano / Editora Perú",
            "url": DIARIO + opciones.inventario,
            "format": "application/pdf",
            "cover_date": opciones.fecha.isoformat(),
            "text_cutoff_date": opciones.fecha.isoformat(),
            "pdf_sha256": resumen(opciones.pdf.read_bytes()),
        },
        "text_method": (
            "Poppler column crops in page order using herramientas/extraer-codigos.py "
            f"--paginas {paginas}. Retains amendment notes."
        ),
    })


def main():
    argumentos = argparse.ArgumentParser(description="Archivar la fuente de una norma nueva con su huella.")
    ordenes = argumentos.add_subparsers(required=True)

    captura = ordenes.add_parser("captura", help="una captura del SPIJ, en un archivo con su identificador por nombre")
    captura.add_argument("archivo", type=Path)
    captura.add_argument("--titulo", required=True)
    captura.add_argument("--captura", type=date.fromisoformat, default=date.today(), help="el día de la captura")
    captura.set_defaults(registrar=registrar_captura)

    publicacion = ordenes.add_parser("publicacion", help="una norma como la publicó El Peruano, en un .html de su portal o un .txt")
    publicacion.add_argument("archivo", type=Path)
    publicacion.add_argument("--titulo", required=True)
    publicacion.add_argument("--url", required=True)
    publicacion.add_argument("--fecha", type=date.fromisoformat, required=True, help="el día de la publicación")
    publicacion.add_argument("--captura", type=date.fromisoformat, default=date.today(), help="el día de la captura")
    publicacion.add_argument("--editor", choices=EDITORES, default="elperuano", help="quién imprimió el texto y quién lo sirve")
    publicacion.add_argument("--metodo", help="cómo se leyó el texto, si la fuente es una imagen")
    publicacion.set_defaults(registrar=registrar_publicacion)

    edicion = ordenes.add_parser("edicion",help="una edición de El Peruano, en un archivo con la clave de la norma por nombre")
    edicion.add_argument("archivo", type=Path)
    edicion.add_argument("--pdf", type=Path, required=True)
    edicion.add_argument("--titulo", required=True)
    edicion.add_argument("--norma", required=True, help="el número oficial, por ejemplo «Ley N.° 27972»")
    edicion.add_argument("--inventario", required=True, help="la fila del inventario nacional")
    edicion.add_argument("--fecha", type=date.fromisoformat, required=True, help="la fecha de la portada")
    edicion.add_argument("--paginas", type=int, nargs=2, required=True, metavar=("PRIMERA", "ULTIMA"))
    edicion.add_argument("--sin-pie", action="store_true")
    edicion.set_defaults(registrar=registrar_edicion)

    opciones = argumentos.parse_args()
    opciones.registrar(opciones)


if __name__ == "__main__":
    main()
