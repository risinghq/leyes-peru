#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import navegador

from leyes import proyectos

SERVICIO = re.compile(r'https://api\.congreso\.gob\.pe/spley-portal-service/expediente/[^\s"]+')


def pedir(direccion):
    with urlopen(direccion, timeout=60) as respuesta:
        return json.load(respuesta)["data"]


def capturar(periodo, camara, numero):
    # El servicio es público, pero identifica cada expediente con una clave que solo genera la página.
    pagina = proyectos.enlace_del_portal(periodo, camara, numero)
    expediente = pedir(navegador.solicitud(pagina, SERVICIO))
    recibido = expediente["general"]["proyectoLey"]
    if (proyectos.camara_de(recibido), proyectos.numero(recibido)) != (camara, numero):
        raise ValueError(f"el portal entregó el proyecto {recibido}")
    return expediente


def main():
    argumentos = argparse.ArgumentParser(
        description="Guarda los datos de cada expediente del portal del Congreso, un archivo por proyecto."
    )
    argumentos.add_argument("directorio", type=Path)
    argumentos.add_argument("numeros", type=int, nargs="+", help="número de cada proyecto, por ejemplo 1011")
    argumentos.add_argument("--periodo", default="2021", help="año en que empieza el periodo parlamentario")
    argumentos.add_argument(
        "--camara", default="C", choices=proyectos.CAMARAS, help="desde 2026: D, Diputados; S, Senado; C, Congreso"
    )
    opciones = argumentos.parse_args()
    opciones.directorio.mkdir(parents=True, exist_ok=True)

    fallidos = []
    for numero in opciones.numeros:
        try:
            expediente = capturar(opciones.periodo, opciones.camara, numero)
        except (navegador.PaginaSinCargar, OSError, ValueError) as error:
            fallidos.append(f"{numero}: {error}")
            continue
        except subprocess.CalledProcessError as error:
            sys.exit(f"Error: el navegador falló: {error.stderr.strip()}")
        ruta = opciones.directorio / f'{expediente["general"]["proyectoLey"].replace("/", "-")}.json'
        ruta.write_text(json.dumps(expediente, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{numero}: guardado")

    if fallidos:
        sys.exit("Error: " + "\n".join(fallidos))


if __name__ == "__main__":
    main()
