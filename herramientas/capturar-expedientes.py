#!/usr/bin/env python3
import argparse
import re
import subprocess
import sys
from pathlib import Path

import navegador

PORTAL = "https://wb2server.congreso.gob.pe/spley-portal/#/expediente/"
SECCIONES = ("SEGUIMIENTOS", "PRESENTADO")


def lector(numero):
    titulo = re.compile(rf"^PROYECTO DE LEY N° 0*{numero}/", re.MULTILINE)

    def expediente(pagina):
        completo = titulo.search(pagina) and all(seccion in pagina for seccion in SECCIONES)
        return pagina.strip() + "\n" if completo else ""

    return expediente


def main():
    argumentos = argparse.ArgumentParser(
        description="Guarda el texto de cada expediente del portal del Congreso, un archivo por proyecto."
    )
    argumentos.add_argument("directorio", type=Path)
    argumentos.add_argument("numeros", type=int, nargs="+", help="número de cada proyecto, por ejemplo 1011")
    argumentos.add_argument("--periodo", default="2021", help="año en que empieza el periodo parlamentario")
    opciones = argumentos.parse_args()
    opciones.directorio.mkdir(parents=True, exist_ok=True)

    fallidos = []
    for numero in opciones.numeros:
        try:
            texto = navegador.capturar(f"{PORTAL}{opciones.periodo}/{numero}", lector(numero))
        except navegador.PaginaSinCargar as error:
            fallidos.append(str(error))
            continue
        except subprocess.CalledProcessError as error:
            sys.exit(f"Error: el navegador falló: {error.stderr.strip()}")
        (opciones.directorio / f"{numero}.txt").write_text(texto, encoding="utf-8")
        print(f"{numero}: guardado")

    if fallidos:
        sys.exit("Error: " + "\n".join(fallidos))


if __name__ == "__main__":
    main()
