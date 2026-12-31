import hashlib
import re
from datetime import date
from functools import cache

from leyes.corpus import ROOT, a_json, exigir_https, leer_json

CABECERA_DE_PAGINA = re.compile(r"^(Actualizado al \d|Fecha de Publicación:)")
INICIO_DE_PARRAFO = re.compile(
    r"^(\s{3,}|\(\*|CONCORDANCIAS|(?:T[ÍI]TULO|CAP[ÍI]TULO|DISPOSICIONES) [A-Z])"
    r"|^\s{0,2}(?:Art[íi]culo\s+(?:\d+|[IVXL]+)[.°º:-]|\(Texto seg[úu]n\b)"
)
NIVEL_DE_PDF = re.compile(r"^(?:T[ÍI]TULO|CAP[ÍI]TULO|DISPOSICIONES) [A-Z]")
GUION_OPCIONAL = "\u00ad"
"""En algunas capturas el SPIJ escribe con este carácter invisible el guion de «Artículo 4.-»."""


def clave_de(ruta):
    """El SPIJ numera sus normas; en las demás carpetas el nombre solo es único junto al de la carpeta."""
    carpeta = ruta.parent.name
    return ruta.stem if carpeta == "spij" else f"{carpeta}-{ruta.stem}"


@cache
def indice():
    """Los datos de cada texto archivado, que están a su lado en un archivo del mismo nombre."""
    fichas = sorted((ROOT / "fuentes").glob("*/*.json"))
    return {clave_de(ruta): {"archivo": str(texto_de(ruta)), **leer_json(ruta.relative_to(ROOT))} for ruta in fichas}


def texto_de(ficha):
    return ficha.relative_to(ROOT).with_suffix(".txt")


def guardar(ubicacion, contenido, ficha):
    """Archiva un texto y sus datos, con la huella del texto."""
    exigir_https(ficha["url"])
    texto = ROOT / ubicacion
    texto.write_bytes(contenido)
    texto.with_suffix(".json").write_text(a_json(ficha | {"sha256": resumen(contenido)}), encoding="utf-8")


def fuente(clave):
    if clave not in indice():
        raise ValueError(f"captura sin archivar en fuentes: {clave}")
    return indice()[clave]


def texto(clave):
    return (ROOT / fuente(clave)["archivo"]).read_text(encoding="utf-8")


def lineas(clave, contenido=None):
    impresas = numerar(clave, texto(clave) if contenido is None else contenido)
    if fuente(clave).get("formato") == "pdf":
        return list(parrafos_de_pdf(impresas))
    return [(localizador, linea.replace(GUION_OPCIONAL, "-")) for localizador, linea in impresas]


def numerar(clave, contenido):
    return [(f"{clave}:{numero}", linea) for numero, linea in enumerate(contenido.split("\n"), 1)]


def parrafos_de_pdf(impresas):
    lugar, abierto = None, ""
    for localizador, linea in impresas:
        linea = linea.replace("\f", "")
        if not linea.strip() or CABECERA_DE_PAGINA.match(linea):
            continue
        if abierto and not INICIO_DE_PARRAFO.match(linea) and not NIVEL_DE_PDF.match(abierto):
            abierto += f" {linea.strip()}"
            continue
        if abierto:
            yield lugar, abierto
        lugar, abierto = localizador, linea
    if abierto:
        yield lugar, abierto


def linea(localizador):
    clave, _, numero = localizador.partition(":")
    return texto(clave).split("\n")[int(numero) - 1]


def resumen(contenido):
    return hashlib.sha256(contenido).hexdigest()


def revisar():
    registradas = set()
    for clave, registro in indice().items():
        exigir_https(registro["url"])
        date.fromisoformat(registro["captura"])
        if registro["publicacion"] is not None:
            date.fromisoformat(registro["publicacion"])
        ruta = ROOT / registro["archivo"]
        if resumen(ruta.read_bytes()) != registro["sha256"]:
            raise ValueError(f"la captura no coincide con su huella: {clave}")
        registradas |= {ruta, ruta.with_suffix(".json")}

    archivadas = {ruta for ruta in (ROOT / "fuentes").rglob("*") if ruta.is_file()}
    if archivadas != registradas:
        sueltas = sorted(str(ruta.relative_to(ROOT)) for ruta in archivadas ^ registradas)
        raise ValueError(f"textos sin sus datos en fuentes: {sueltas}")
    return len(indice())
