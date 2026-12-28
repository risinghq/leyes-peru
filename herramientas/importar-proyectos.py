import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import archivo

from leyes import proyectos
from leyes.corpus import ROOT, a_json

POR_PAGINA = 100
CATALOGO = ROOT / "catalogo/proyectos.json"


def pedir(periodo, camara, pagina):
    consulta = {
        "perParId": periodo,
        "codTipoParl": camara,
        "pageSize": POR_PAGINA,
        "page": pagina,
        "rowStart": (pagina - 1) * POR_PAGINA,
    }
    pedido = Request(
        proyectos.catalogo()["fuente"],
        data=json.dumps(consulta).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(pedido, timeout=40) as respuesta:
        contenido = json.load(respuesta)
    if contenido["code"] != 200:
        raise ValueError(f"SPLEY rechazó la página {pagina}: {contenido['message']}")
    return contenido["data"]


def descargar(periodo, camara):
    vista = proyectos.periodo(periodo).get("vista")
    return archivo.descargar(vista) if vista else descargar_de_spley(int(periodo), camara)


def descargar_de_spley(periodo, camara):
    primera = pedir(periodo, camara, 1)
    total = primera["rowsTotal"]
    ultima = (total + POR_PAGINA - 1) // POR_PAGINA
    filas = list(primera["proyectos"])

    with ThreadPoolExecutor(max_workers=3) as grupo:
        for pagina in grupo.map(lambda n: pedir(periodo, camara, n), range(2, ultima + 1)):
            if pagina["rowsTotal"] != total:
                raise ValueError("el total de SPLEY cambió durante la descarga")
            filas += pagina["proyectos"]

    if len(filas) != total or len({fila["proyectoLey"] for fila in filas}) != total:
        raise ValueError("la descarga contiene filas duplicadas o faltantes")
    if any(fila["perParId"] != periodo or fila["codTipoParl"] != camara for fila in filas):
        raise ValueError("la descarga incluye filas de otro período o de otra cámara")
    return [normalizar(fila) for fila in sorted(filas, key=lambda fila: fila["pleyNum"])]


def normalizar(fila):
    return {
        "proyecto": fila["proyectoLey"],
        "presentacion": datetime.fromisoformat(fila["fecPresentacion"]).date().isoformat(),
        "estado": fila["desEstado"],
        "titulo": " ".join(fila["titulo"].split()),
    }


def escribir(ruta, filas):
    temporal = ruta.with_suffix(".csv.tmp")
    with temporal.open("w", encoding="utf-8", newline="") as flujo:
        escritor = csv.DictWriter(flujo, proyectos.CAMPOS, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)
    temporal.replace(ruta)


def sin_clasificar(filas):
    conocidos = {estado for estados in proyectos.catalogo()["disposiciones"].values() for estado in estados}
    return sorted({fila["estado"] for fila in filas} - conocidos)


def actualizar(periodo, camara, registro):
    ruta = ROOT / registro["archivo"]
    filas = descargar(periodo, camara)
    anteriores = list(proyectos.leer_registro(ruta)) if ruta.is_file() else []
    cambios = list(proyectos.comparar(anteriores, filas))

    escribir(ruta, filas)
    registro |= {"captura": date.today().isoformat(), "registros": len(filas)}
    return cambios, sin_clasificar(filas)


def main():
    analizador = argparse.ArgumentParser(description="Actualizar los registros de proyectos desde los servidores del Congreso.")
    analizador.add_argument("periodo", choices=proyectos.periodos_con_registro())
    periodo = analizador.parse_args().periodo

    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))
    por_revisar = []
    for camara, registro in catalogo["periodos"][periodo]["camaras"].items():
        cambios, estados = actualizar(periodo, camara, registro)
        for cambio in cambios:
            print("\t".join(cambio))
        por_revisar += estados
        print(f"{proyectos.CAMARAS[camara]}: {registro['registros']} proyectos, {len(cambios)} cambios", file=sys.stderr)
    CATALOGO.write_text(a_json(catalogo), encoding="utf-8")

    if por_revisar:
        print(f"Clasifica estos estados en catalogo/proyectos.json: {por_revisar}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
