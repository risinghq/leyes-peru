#!/usr/bin/env python3
import argparse
import subprocess
import sys
from pathlib import Path

import navegador

PORTAL = "https://spij.minjus.gob.pe/spij-ext-web/#/detallenorma/"
INICIO = "Fecha de Publicación:"
BUSCADOR = "CRTL+F para buscar"
MINIMO_DE_LINEAS = 20


def documento(pagina):
    lineas = pagina.split("\n")
    inicio = next((i for i, linea in enumerate(lineas) if linea.startswith(INICIO)), None)
    if inicio is None:
        return ""

    fin = next((i for i, linea in enumerate(lineas) if i > inicio and linea == BUSCADOR), len(lineas))
    if fin - inicio < MINIMO_DE_LINEAS:
        return ""
    return "\n".join(lineas[inicio:fin]).rstrip() + "\n"


def main():
    argumentos = argparse.ArgumentParser(
        description="Guarda el texto de una norma del SPIJ tal como lo muestra su enlace público."
    )
    argumentos.add_argument("identificador", help="identificador del SPIJ, por ejemplo H682695")
    argumentos.add_argument("archivo", type=Path)
    opciones = argumentos.parse_args()

    try:
        texto = navegador.capturar(PORTAL + opciones.identificador, documento)
    except navegador.PaginaSinCargar as error:
        sys.exit(f"Error: {error}")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Error: el navegador falló: {error.stderr.strip()}")

    opciones.archivo.write_text(texto, encoding="utf-8")
    print(f"{opciones.identificador}: {texto.count(chr(10))} líneas en {opciones.archivo}")


if __name__ == "__main__":
    main()
