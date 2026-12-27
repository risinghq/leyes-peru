"""Escribe en votaciones/leyes las listas que una persona leyó mirando la hoja.

Uso: python3 herramientas/anotar-hojas.py LECTURA [--seguros DIR]

Cada línea de LECTURA dice "CLAVE sentido: apellidos, apellidos". CLAVE es el
nombre del archivo de la lista, sin ".csv". El sentido "resto" da ese voto a
todos los miembros que ninguna otra línea nombra, y "quitar" excluye a quien no
votó. DIR contiene los CLAVE.seguros.csv de leer-hojas.py, que la lectura
completa. Una lista solo se escribe cuando suma el recuento de su paso.
"""

import argparse
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import congresistas, hojas
from leyes.votaciones import SENTIDOS, identidad, palabras


def leer(ruta):
    lecturas = defaultdict(list)
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        encabezado, nombres = linea.split(": ")
        clave, sentido = encabezado.split()
        lecturas[clave] += [(corto, sentido) for corto in nombres.split(", ")]
    return lecturas


def buscar(corto, miembros):
    hallados = [nombre for nombre in miembros if palabras(corto) <= palabras(nombre)]
    por_apellido = [nombre for nombre in hallados if identidad(nombre).startswith(identidad(corto))]
    hallados = por_apellido or hallados
    if len(hallados) != 1:
        raise ValueError(f"{corto!r} corresponde a {hallados or 'nadie'}")
    return hallados[0]


def aplicar(seguros, lectura, miembros):
    votos = dict(seguros)
    del_resto = None

    for corto, sentido in lectura:
        if corto == "resto":
            del_resto = sentido
        else:
            votos[buscar(corto, miembros)] = sentido

    if del_resto:
        votos = dict.fromkeys(miembros, del_resto) | votos
    return {nombre: sentido for nombre, sentido in votos.items() if sentido in SENTIDOS}


def suma(votos, paso):
    cuentas = Counter(votos.values())
    return all(cuentas[sentido] == paso["votos"].get(sentido, 0) for sentido in SENTIDOS)


def escribir(paso, votos):
    with hojas.ruta(paso).open("w", encoding="utf-8", newline="") as flujo:
        escritor = csv.writer(flujo, lineterminator="\n")
        escritor.writerow(("name", "vote"))
        escritor.writerows(sorted(votos.items(), key=lambda fila: identidad(fila[0])))


def seguros_de(clave, carpeta):
    archivo = carpeta and carpeta / f"{clave}.seguros.csv"
    if not archivo or not archivo.is_file():
        return []
    with archivo.open(encoding="utf-8", newline="") as flujo:
        return list(csv.reader(flujo))


def main():
    analizador = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    analizador.add_argument("lectura", type=Path)
    analizador.add_argument("--seguros", type=Path)
    opciones = analizador.parse_args()

    pasos = {hojas.clave(paso): paso for _, paso in hojas.pasos_con_recuento()}
    fallas = 0
    for clave, lectura in leer(opciones.lectura).items():
        paso = pasos[clave]
        try:
            votos = aplicar(seguros_de(clave, opciones.seguros), lectura, congresistas.miembros(paso["fecha"]))
        except ValueError as error:
            print(f"{clave}: {error}")
            fallas += 1
            continue

        if suma(votos, paso):
            escribir(paso, votos)
        else:
            print(f"{clave}: la lectura da {dict(Counter(votos.values()))} y la hoja imprime {paso['votos']}")
            fallas += 1
    return 1 if fallas else 0


if __name__ == "__main__":
    raise SystemExit(main())
