#!/usr/bin/env python3
"""Lista las cláusulas con que una ley fija su propio inicio o su término y que su ficha no responde.

El contraste con la publicación no ve estos errores: el texto coincide aunque la fecha esté mal. Lo que se imprime
es una pista, y se decide al leer la ley. Un inicio se registra con `desde` o `comienzos`; un término, en
`suspensiones.json`; lo que no tiene fecha cierta, en `aviso`.
"""

import argparse
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import carpeta, compilacion, fuentes

FRASE = r"[^.;]"
CANTIDAD = r"(?:\S+ ){1,4}(?:días|meses|años?)"
ENTRA = r"(?:entran?|entrarán?|entren?) en (?:vigencia|vigor)"
RIGE = rf"(?:{ENTRA}|(?:rigen?|regirán?)|(?:tienen?|tendrán?) (?:vigencia|vigor)|(?:está|estará)n? vigentes?)"
MOMENTO = rf"(?:a partir de|desde|el (?:\d|primero|día)|al (?:día|mes|año)|a los|luego de|transcurrid|{CANTIDAD})"
SUCESO = r"(?:a la|al|con|cuando|en (?:un|el)|una vez|conjuntamente|simultáneamente)"
"""Un inicio atado a un hecho, como la aprobación del reglamento. Solo se busca tras «entra en vigencia», pues «rige con» es otra cosa."""
PLAZO = rf"(?:hasta|durante|temporal|por (?:un|el) (?:período|periodo|plazo|término)|por {CANTIDAD}|desde [^.;]{{1,120}} hasta)"
INICIO = re.compile(rf"{FRASE}{{0,90}}\b(?:{RIGE},? {MOMENTO}|{ENTRA},? {SUCESO}\b){FRASE}{{0,160}}", re.I)
INICIO_ANTEPUESTO = re.compile(rf"\b(?:a partir de|una vez que){FRASE}{{0,100}}?\b{ENTRA}{FRASE}{{0,160}}", re.I)
TERMINO = re.compile(rf"{FRASE}{{0,90}}\b{RIGE},? {PLAZO}{FRASE}{{0,160}}", re.I)
INICIO_ORDINARIO = re.compile(r"día siguiente (?:al )?de (?:la fecha de )?(?:su |la )?publicaci|día siguiente de publicad", re.I)


def empieza_otro_dia(ficha):
    """Si la ley rige desde un día distinto del siguiente a su publicación, su inicio ya se leyó."""
    publicaciones = ficha.get("contraste", {}).get("publicaciones")
    if not publicaciones:
        return False
    publicada = date.fromisoformat(fuentes.indice()[publicaciones[0]]["publicacion"])
    return date.fromisoformat(ficha["desde"]) != publicada + timedelta(days=1)


def clausulas(clave):
    """Las cláusulas sin respuesta en la ficha, con la clase y la unidad de cada una."""
    ficha = compilacion.instrumento(clave)
    propio = ficha.get("acto_base", clave)
    avisada = "aviso" in ficha
    con_inicio = avisada or "comienzos" in ficha or empieza_otro_dia(ficha)
    con_termino = avisada or bool(carpeta.lista(clave, "suspensiones"))

    for unidad in compilacion.lectura(clave).unidades:
        for parrafo in unidad.parrafos:
            if parrafo.acto != propio:
                continue
            if not con_inicio:
                yield from (("inicio", unidad.id, texto) for texto in inicios(parrafo.texto))
            if not con_termino:
                yield from (("término", unidad.id, hallado[0].strip()) for hallado in TERMINO.finditer(parrafo.texto))


def inicios(texto):
    """Las cláusulas de inicio distintas de la ordinaria, que es el día siguiente a la publicación."""
    halladas = (hallado[0].strip() for patron in (INICIO, INICIO_ANTEPUESTO) for hallado in patron.finditer(texto))
    return [clausula for clausula in halladas if not solo_ordinaria(clausula)]


def solo_ordinaria(clausula):
    return bool(INICIO_ORDINARIO.search(clausula)) and not re.search(r"\bexcept|\bsalvo\b", clausula, re.I)


def revisar(clave):
    return clave, compilacion.instrumento(clave)["desde"], list(clausulas(clave))


def main():
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("claves", nargs="*", metavar="CLAVE", help="todas las normas si se omite")
    claves = analizador.parse_args().claves or list(compilacion.instrumentos())

    with ProcessPoolExecutor() as procesos:
        for clave, desde, halladas in procesos.map(revisar, claves, chunksize=8):
            for clase, unidad, texto in halladas:
                print(f"{clave} | desde {desde} | {clase} | {unidad} | {texto}")


if __name__ == "__main__":
    main()
