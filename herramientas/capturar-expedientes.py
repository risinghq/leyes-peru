#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

import navegador

PORTAL = "https://wb2server.congreso.gob.pe/spley-portal/#/expediente/"
SERVICIO = re.compile(r'https://api\.congreso\.gob\.pe/spley-portal-service/expediente/[^\s"]+')


def pedir(direccion):
    with urlopen(direccion, timeout=60) as respuesta:
        return json.load(respuesta)["data"]


def capturar(periodo, numero):
    # El servicio es público, pero identifica cada expediente con una clave que solo genera la página.
    expediente = pedir(navegador.solicitud(f"{PORTAL}{periodo}/{numero}", SERVICIO))
    recibido = expediente["general"]["proyectoLey"]
    if int(recibido.partition("/")[0]) != numero:
        raise ValueError(f"el portal entregó el proyecto {recibido}")
    return expediente


def main():
    argumentos = argparse.ArgumentParser(
        description="Guarda los datos de cada expediente del portal del Congreso, un archivo por proyecto."
    )
    argumentos.add_argument("directorio", type=Path)
    argumentos.add_argument("numeros", type=int, nargs="+", help="número de cada proyecto, por ejemplo 1011")
    argumentos.add_argument("--periodo", default="2021", help="año en que empieza el periodo parlamentario")
    opciones = argumentos.parse_args()
    opciones.directorio.mkdir(parents=True, exist_ok=True)

    fallidos = []
    for numero in opciones.numeros:
        try:
            expediente = capturar(opciones.periodo, numero)
        except (navegador.PaginaSinCargar, OSError, ValueError) as error:
            fallidos.append(f"{numero}: {error}")
            continue
        except subprocess.CalledProcessError as error:
            sys.exit(f"Error: el navegador falló: {error.stderr.strip()}")
        ruta = opciones.directorio / f"{numero}.json"
        ruta.write_text(json.dumps(expediente, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{numero}: guardado")

    if fallidos:
        sys.exit("Error: " + "\n".join(fallidos))


if __name__ == "__main__":
    main()
