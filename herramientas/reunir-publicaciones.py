#!/usr/bin/env python3
"""Archiva la publicación de cada acto que dio texto a una norma, recortada de la edición de El Peruano de su día.

Solo busca lo que falta. Un recorte se archiva si trae las palabras que el acto dio a la norma; si no, se informa.
Una fe de erratas, o un acto del que la norma guarda muy poco, se pide con el día en que salió:
`--acto fe-de-erratas-decreto-legislativo-1132 2012-12-11`. Ese recorte se archiva sin medirlo: hay que leerlo.
"""

import argparse
import hashlib
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import diario

from leyes import cotejo, fuentes, publicaciones
from leyes.corpus import ROOT

LECTOR = hashlib.sha256(Path(diario.__file__).read_bytes()).hexdigest()[:12]
LEIDAS = ROOT / "capturas/diario" / LECTOR
"""Una lectura solo vale para el código que la hizo: si cambia el lector, la edición se lee de nuevo."""
DESCARGAS_A_LA_VEZ = 3
PARTE_EXIGIDA = 0.8
"""El resto pueden ser erratas de la captura: en un artículo corto, tres ya son la décima parte. Las decide el contraste."""
HOLGURA = 0.02
"""Un tramo de más siempre trae alguna coincidencia suelta."""
NOMBRES = {
    "ley": "Ley",
    "decreto-ley": "Decreto Ley",
    "decreto-legislativo": "Decreto Legislativo",
    "decreto-de-urgencia": "Decreto de Urgencia",
    "decreto-supremo": "Decreto Supremo",
    "resolucion-sbs": "Resolución SBS",
}


def titulo(acto):
    if acto.startswith(diario.FE_DE_ERRATAS):
        rectificado = titulo(acto.removeprefix(diario.FE_DE_ERRATAS))
        return f"Fe de erratas {'de la' if rectificado.startswith(('Ley', 'Resolución')) else 'del'} {rectificado}"
    clase = next(clase for clase in sorted(NOMBRES, key=len, reverse=True) if acto.startswith(f"{clase}-"))
    return f"{NOMBRES[clase]} {acto.removeprefix(f'{clase}-').upper()}"


def leer_edicion(codigo, direccion):
    """Baja y lee una edición una sola vez. Guarda su texto y no el PDF, que pesa cientos de veces más."""
    leida = LEIDAS / f"{codigo}.txt"
    if not leida.exists():
        with tempfile.NamedTemporaryFile(suffix=".pdf") as pdf:
            pdf.write(diario.bajar(direccion))
            pdf.flush()
            texto = diario.leer(pdf.name)
        leida.write_text(texto, encoding="utf-8")
    return leida.read_text(encoding="utf-8")


def ediciones(fecha):
    """El texto de cada edición del día, por su dirección."""
    return {direccion: leer_edicion(codigo, direccion) for codigo, direccion in diario.ediciones(fecha).items()}


def avisos(acto, fecha):
    """El texto de cada aviso del día que nombra el acto, por su dirección."""
    return {direccion: leer_edicion(codigo, direccion) for codigo, direccion in diario.avisos(acto, fecha).items()}


def trios(texto):
    palabras = cotejo.palabras(texto)
    return set(zip(palabras, palabras[1:], palabras[2:]))


def parte_que_trae(recorte, parrafos):
    """La parte de las palabras de los párrafos, de tres en tres, que está en el recorte."""
    buscados = set().union(*map(trios, parrafos))
    return len(buscados & trios(recorte)) / len(buscados) if buscados else 1.0


def mejor_recorte(acto, parrafos, del_dia):
    """El recorte más corto de los que traen casi tanto como el que más trae."""
    hallados = [
        (parte_que_trae(recorte, parrafos), recorte, hojas, direccion)
        for direccion, edicion in del_dia.items()
        for recorte, hojas in diario.recortes(acto, edicion)
    ]
    mayor = max((parte for parte, *_ in hallados), default=0)
    return min((hallado for hallado in hallados if hallado[0] >= mayor - HOLGURA), key=lambda hallado: len(hallado[1]), default=None)


def archivar(acto, fecha, recorte, hojas, direccion):
    primera, ultima = hojas
    lugar = f"página {primera}" if primera == ultima else f"páginas {primera} a {ultima}"
    fuentes.guardar(f"fuentes/elperuano/{acto}.txt", recorte.encode(), {
        "titulo": titulo(acto),
        "editor": "Diario Oficial El Peruano",
        "url": direccion,
        "oficial": True,
        "publicacion": fecha,
        "captura": date.today().isoformat(),
        "metodo": f"Capa de texto del PDF de El Peruano, {lugar}, leída por columnas y recortada a la norma.",
    })


def reunir(acto, fecha, parrafos, del_dia):
    """Archiva el acto y devuelve qué pasó, en una línea."""
    hallado = mejor_recorte(acto, parrafos, del_dia)
    if not hallado or hallado[0] < PARTE_EXIGIDA:
        hallado = mejor_recorte(acto, parrafos, del_dia | avisos(acto, fecha))
    if not hallado:
        dias = [] if acto.startswith(diario.FE_DE_ERRATAS) else diario.otros_dias(acto, fecha)
        pista = f". Salió el {', '.join(dias)}" if dias else ""
        return f"{acto} {fecha}: ninguna edición ni aviso del día lo imprime{pista}"
    parte, recorte, hojas, direccion = hallado
    if parte < PARTE_EXIGIDA:
        return f"{acto} {fecha}: el recorte solo trae {parte:.0%} de su texto, en {direccion}"
    archivar(acto, fecha, recorte, hojas, direccion)
    return f"{acto} {fecha}: archivado, trae {parte:.0%}"


def faltantes(clave):
    """Los actos sin publicación archivada, con su día y los párrafos que dieron."""
    dias = publicaciones.fechas(clave)
    for acto, parrafos in publicaciones.parrafos_por_acto(clave).items():
        if not publicaciones.archivada(acto) and acto.startswith(tuple(f"{clase}-" for clase in diario.CLASES)):
            yield acto, dias.get(acto), parrafos


def main():
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("claves", nargs="*", metavar="CLAVE")
    analizador.add_argument("--acto", nargs=2, action="append", default=[], metavar=("ACTO", "FECHA"))
    opciones = analizador.parse_args()

    pedidos = {(acto, fecha): [] for acto, fecha in opciones.acto}
    with ProcessPoolExecutor() as procesos:
        for faltan in procesos.map(lista_de_faltantes, opciones.claves):
            for acto, fecha, parrafos in faltan:
                pedidos.setdefault((acto, fecha), []).extend(parrafos)

    LEIDAS.mkdir(parents=True, exist_ok=True)
    dias = sorted({fecha for _, fecha in pedidos if fecha})
    with ProcessPoolExecutor(DESCARGAS_A_LA_VEZ) as procesos:
        por_dia = dict(zip(dias, procesos.map(ediciones, dias)))

    for (acto, fecha), parrafos in sorted(pedidos.items(), key=str):
        print(reunir(acto, fecha, parrafos, por_dia[fecha]) if fecha else f"{acto}: la captura no da su fecha")


def lista_de_faltantes(clave):
    return list(faltantes(clave))


if __name__ == "__main__":
    main()
