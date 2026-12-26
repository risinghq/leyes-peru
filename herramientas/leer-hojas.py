"""Escribe en votaciones/leyes las listas de las hojas que reconocer-hojas.py leyó.

Uso: python3 herramientas/leer-hojas.py BORRADORES LECTURAS...

Una lista solo se escribe cuando cada nombre es de un congresista del período y los
votos suman el recuento. Las demás lecturas quedan en BORRADORES para cotejarlas
con la imagen.
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import lectura_hojas
from reconocer_nombres import reconocer

from leyes import congresistas, hojas
from leyes.votaciones import SENTIDOS


def suma(filas, votos):
    cuentas = Counter(fila.voto for fila in filas)
    return all(cuentas[sentido] == votos.get(sentido, 0) for sentido in SENTIDOS)


def lecturas(directorios, paso):
    for directorio in directorios:
        for ruta in sorted(directorio.glob(f'{hojas.documento(paso["fuente"])}-*.tsv')):
            with ruta.open(encoding="utf-8", newline="") as flujo:
                if filas := lectura_hojas.leer(flujo):
                    nombres = reconocer([fila.nombre for fila in filas], congresistas.miembros(paso["fecha"]))
                    yield ruta, filas, nombres


def votantes(filas, nombres):
    return {nombre or f"¿{fila.nombre}?": fila.voto for fila, nombre in zip(filas, nombres) if fila.voto in SENTIDOS}


def escribir(ruta, encabezado, filas):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as flujo:
        csv.writer(flujo, lineterminator="\n").writerows([encabezado, *filas])


def elegir(paso, leidas):
    """La lista en que coinciden todas las lecturas que suman el recuento, o None si no hay o discrepan."""
    exactas = [votantes(filas, nombres) for _, filas, nombres in leidas if suma(filas, paso["votos"])]
    limpias = [votos for votos in exactas if not any(nombre.startswith("¿") for nombre in votos)]
    return limpias[0] if limpias and all(votos == limpias[0] for votos in limpias) else None


def main():
    analizador = argparse.ArgumentParser(description="Escribir las listas de nombres de las hojas de votación leídas.")
    analizador.add_argument("borradores", type=Path, help="Carpeta para las lecturas que no suman su recuento.")
    analizador.add_argument("directorios", type=Path, nargs="+", help="Carpetas con las lecturas de tesseract, en TSV.")
    opciones = analizador.parse_args()

    resultados = {}
    for ley, paso in hojas.pasos_con_recuento():
        if paso["fecha"] < congresistas.PRIMERA_FECHA or hojas.clave(paso) in resultados:
            continue
        if hojas.tiene_lista(paso):
            resultados[hojas.clave(paso)] = "ya estaba"
            continue

        leidas = list(lecturas(opciones.directorios, paso))
        if votos := elegir(paso, leidas):
            escribir(hojas.ruta(paso), ("name", "vote"), votos.items())
        for ruta, filas, nombres in leidas if not votos else ():
            borrador = opciones.borradores / f"{hojas.clave(paso)}.{ley}.{ruta.parent.name}.{ruta.stem}.csv"
            celdas = [(nombre or "", fila.nombre, fila.voto or "", fila.leido) for fila, nombre in zip(filas, nombres)]
            escribir(borrador, ("name", "leido", "vote", "celda"), celdas)
        resultados[hojas.clave(paso)] = "escrita" if votos else "en borrador" if leidas else "sin hoja"
    for resultado, total in sorted(Counter(resultados.values()).items()):
        print(f"{resultado}: {total}", file=sys.stderr)


if __name__ == "__main__":
    main()
