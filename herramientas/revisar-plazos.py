#!/usr/bin/env python3
"""Lista las cláusulas con que una ley fija su propio inicio o su término y que su ficha no responde.

El contraste con la publicación no ve estos errores: el texto coincide aunque la fecha esté mal. Lo que se imprime
es una pista, y se decide al leer la ley. Un inicio se registra con `desde` o `comienzos`; un término, en
`suspensiones.json`; lo que no tiene fecha cierta, en `aviso`.

Un «desacorde» es una ley que cambia a otra en un día en que ninguna parte suya empieza a regir. La fecha del cambio
se registra en la `vigencia` del acto.

Una «cláusula desoída» es la de un acto que dice regir al día siguiente de publicarse y cuyo cambio está puesto otro día.
Entre 1980 y 1993 una ley sin cláusula regía al decimosexto día, y es lo que se aplica si el acto no registra la suya.
"""

import argparse
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import carpeta, compilacion, fuentes, publicaciones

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
PUBLICACION_DE_OTRO_ACTO = re.compile(r"publica\S* (?:[^,.;]{0,60} )?(?:del?|su|el|la|los) (?:\S+ )?(?:reglament|decreto supremo|resoluci)", re.I)
SALVEDAD = re.compile(r"\b(?:except|excepci|salvo\b)", re.I)
PLAZO_CONTADO = re.compile(rf"\b(?:a los|luego de|transcurrid\S+|después de) {CANTIDAD}|\bcontad[oa]s? ", re.I)
"""«A los sesenta días contados a partir del día siguiente de su publicación» no es el día siguiente."""
CLASES_DE_ACTO = {"ley": "ley", "dleg": "decreto-legislativo", "dl": "decreto-ley", "du": "decreto-de-urgencia"}
ACTO_EN_CLAVE = re.compile(r"-(ley|dleg|dl|du)-(\d[\d-]*)$")


def empieza_otro_dia(ficha):
    """Si la ley rige desde un día distinto del siguiente a su publicación, su inicio ya se leyó."""
    publicaciones = ficha.get("contraste", {}).get("publicaciones")
    if not publicaciones:
        return False
    publicada = date.fromisoformat(fuentes.indice()[publicaciones[0]]["publicacion"])
    return date.fromisoformat(ficha["desde"]) != publicada + timedelta(days=1)


def espera_su_inicio(ficha, suspensiones):
    """Una ley que aún espera a otro acto figura como suspendida desde su primer día."""
    return any(periodo["desde"] == ficha["desde"] and not periodo.get("vencimiento") for periodo in suspensiones)


def acto_de(clave):
    """El acto que publicó la ley, por el final de su clave: `pe-ley-…-dleg-1212` es `decreto-legislativo-1212`."""
    hallado = ACTO_EN_CLAVE.search(clave)
    return f"{CLASES_DE_ACTO[hallado[1]]}-{hallado[2]}" if hallado else None


def cambios_ajenos(clave):
    """Cada acto que cambió esta ley, con el día en que el cambio empezó a regir."""
    parrafos = [parrafo for unidad in compilacion.lectura(clave).unidades for parrafo in unidad.parrafos]
    puestos = {(parrafo.acto, parrafo.desde) for parrafo in parrafos}
    return puestos | {(parrafo.acto_fin, parrafo.hasta) for parrafo in parrafos if parrafo.acto_fin}


def dias_de_inicio(ficha):
    return {ficha["desde"], *(comienzo["desde"] for comienzo in ficha.get("comienzos", ()))}


def desacordes(cambios):
    """Las leyes que cambian a otra en un día en que ninguna parte suya empieza a regir.

    Un cambio a una ley que aún no rige empieza el mismo día que ella, y no cuenta.
    """
    fichas = compilacion.instrumentos()
    for clave, ficha in fichas.items():
        inicios_propios = dias_de_inicio(ficha)
        for modificada, dia in sorted(cambios.get(acto_de(clave), ())):
            if modificada != clave and dia not in inicios_propios | dias_de_inicio(fichas[modificada]):
                yield clave, ficha["desde"], modificada, dia


def manda_al_dia_siguiente(acto):
    """Si la publicación archivada del acto lo pone en vigencia al día siguiente, sin otra cláusula de inicio."""
    texto = " ".join(fuentes.texto(publicaciones.archivada(acto)).split())
    halladas = [hallado[0] for hallado in INICIO.finditer(texto)]
    return bool(halladas) and all(solo_ordinaria(clausula) for clausula in halladas)


def desoidas(cambios):
    """Los cambios puestos en un día que contradice la cláusula del acto que los hizo."""
    fichas = compilacion.instrumentos()
    for acto, puestos in sorted(cambios.items()):
        archivada = publicaciones.archivada(acto)
        es_su_impreso = archivada and archivada.endswith(acto)
        if not es_su_impreso or "vigencia" in compilacion.actos().get(acto, {}):
            continue
        publicado = date.fromisoformat(fuentes.indice()[archivada]["publicacion"])
        siguiente = (publicado + timedelta(days=1)).isoformat()
        otros = [(clave, dia) for clave, dia in sorted(puestos) if dia != siguiente and dia not in dias_de_inicio(fichas[clave])]
        if otros and manda_al_dia_siguiente(acto):
            yield from ((acto, siguiente, clave, dia) for clave, dia in otros)


def clausulas(clave):
    """Las cláusulas sin respuesta en la ficha, con la clase y la unidad de cada una."""
    ficha = compilacion.instrumento(clave)
    propio = ficha.get("acto_base", clave)
    avisada = "aviso" in ficha
    suspensiones = carpeta.lista(clave, "suspensiones")
    con_inicio = avisada or "comienzos" in ficha or empieza_otro_dia(ficha) or espera_su_inicio(ficha, suspensiones)
    con_termino = avisada or bool(suspensiones)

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
    """«Al día siguiente de la publicación de su reglamento» no es ordinaria: la ley espera a otro acto."""
    if any(patron.search(clausula) for patron in (PUBLICACION_DE_OTRO_ACTO, SALVEDAD, PLAZO_CONTADO)):
        return False
    return bool(INICIO_ORDINARIO.search(clausula))


def revisar(clave):
    return clave, compilacion.instrumento(clave)["desde"], list(clausulas(clave)), cambios_ajenos(clave)


def main():
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("claves", nargs="*", metavar="CLAVE", help="todas las normas si se omite")
    pedidas = analizador.parse_args().claves
    cambios = defaultdict(set)

    with ProcessPoolExecutor() as procesos:
        for clave, desde, halladas, ajenos in procesos.map(revisar, pedidas or list(compilacion.instrumentos()), chunksize=8):
            for clase, unidad, texto in halladas:
                print(f"{clave} | desde {desde} | {clase} | {unidad} | {texto}")
            for acto, dia in ajenos:
                cambios[acto].add((clave, dia))

    for clave, desde, modificada, dia in desacordes(cambios):
        if not pedidas or clave in pedidas:
            print(f"{clave} | desde {desde} | desacorde | {modificada} | la cambia desde {dia}")

    for acto, siguiente, clave, dia in desoidas(cambios):
        print(f"{clave} | {acto} | cláusula desoída | rige desde {siguiente} | la cambia desde {dia}")


if __name__ == "__main__":
    main()
