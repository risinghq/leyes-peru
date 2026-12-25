import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from leyes import compilacion, constitucion, fuentes, gramatica, reformas, votaciones
from leyes.corpus import ROOT

RAMA = "main"
IDENTIDAD = "Leyes del Perú <corpus@leyes-peru.invalid>"
HORA_DE_LIMA = timezone(timedelta(hours=-5))


def cambios():
    for unidad in constitucion.orden():
        registro = constitucion.historia(unidad)
        ruta = f'constitucion/{constitucion.CARPETAS[registro["clase"]]}/{unidad}.md'
        for entrada in registro["versiones"]:
            _, texto = constitucion.texto_en(unidad, entrada["desde"])
            yield entrada["desde"], frozenset(entrada["actos"]), ruta, texto, entrada["evidencia"]


def revisiones():
    por_dia = {}
    for desde, actos, ruta, texto, evidencia in cambios():
        grupos = por_dia.setdefault(desde, [])
        unidos = [grupo for grupo in grupos if grupo["actos"] & actos]
        for grupo in unidos:
            grupos.remove(grupo)
        grupos.append({
            "desde": desde,
            "actos": actos.union(*(grupo["actos"] for grupo in unidos)),
            "archivos": {ruta: texto} | {r: t for grupo in unidos for r, t in grupo["archivos"].items()},
            "evidencia": [linea for grupo in unidos for linea in grupo["evidencia"]] + evidencia,
        })
    for desde in sorted(por_dia):
        yield from sorted(por_dia[desde], key=lambda grupo: publicadas_en_orden(grupo["actos"]))


def publicadas_en_orden(claves):
    return sorted((compilacion.actos()[clave]["publicacion"], clave) for clave in claves)


def datos_del_acto(clave):
    acto = compilacion.actos()[clave]
    yield "Norma", clave
    yield "Publicacion", acto["publicacion"]
    yield "Fuente", compilacion.fuente_del_acto(clave, compilacion.CONSTITUCION)
    if "vigencia" in acto:
        yield "Vigencia-fuente", acto["vigencia"]["fuente"]
    if clave in reformas.tramites():
        yield from datos_del_tramite(reformas.tramite(clave))


def datos_del_tramite(tramite):
    for proyecto in tramite["proyectos"]:
        yield "Proyecto", f'{proyecto} ({tramite["periodo"]})'
    for votacion in tramite["votaciones"]:
        registro = votaciones.votacion(votacion)
        yield "Votacion", f'{votacion} · {registro["etapa"]} · {registro["resultado"]}'
        if "nominal" in registro:
            yield "Registro-nominal", f'votaciones/{votacion}.csv {registro["nominal"]["fuente"]}'
    if "referendo" in tramite:
        referendo = tramite["referendo"]
        yield "Referendum", f'{referendo["fecha"]} · sí {referendo["si"]}, no {referendo["no"]} · {referendo["fuente"]}'


def mensaje(revision):
    claves = [clave for _, clave in publicadas_en_orden(revision["actos"])]
    asunto = " y ".join(claves) + f': texto vigente desde {revision["desde"]}'
    titulos = "\n".join(compilacion.actos()[clave]["titulo"] for clave in claves)

    lineas = [f"{campo}: {valor}" for clave in claves for campo, valor in datos_del_acto(clave)]
    lineas.append(f'Vigencia: {revision["desde"]}')
    for localizador in sorted(set(revision["evidencia"]), key=orden_de_linea):
        lineas.append(f"Evidencia: {localizador}")
    for captura in sorted(capturas(revision)):
        lineas.append(f'Captura: {captura} sha256:{fuentes.fuente(captura)["sha256"]}')
    return f"{asunto}\n\n{titulos}\n\n" + "\n".join(lineas) + "\n"


def capturas(revision):
    citadas = {localizador.partition(":")[0] for localizador in revision["evidencia"]}
    propias = {compilacion.actos()[clave].get("captura") for clave in revision["actos"]}
    return citadas | (propias - {None})


def orden_de_linea(localizador):
    captura, _, numero = localizador.partition(":")
    return captura, int(numero)


def bloque(texto):
    contenido = texto.encode("utf-8")
    return b"data %d\n%s\n" % (len(contenido), contenido)


def flujo():
    for revision in revisiones():
        dia = datetime.fromisoformat(revision["desde"]).replace(tzinfo=HORA_DE_LIMA)
        firma = f"{IDENTIDAD} {int(dia.timestamp())} -0500"
        yield f"commit refs/heads/{RAMA}\nauthor {firma}\ncommitter {firma}\n".encode()
        yield bloque(mensaje(revision))
        for ruta in sorted(revision["archivos"]):
            yield f"M 100644 inline {ruta}\n".encode()
            yield bloque(revision["archivos"][ruta])
        yield b"\n"


def git(destino, *argumentos, entrada=None):
    entorno = {clave: valor for clave, valor in os.environ.items() if not clave.startswith("GIT_")}
    entorno |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    proceso = subprocess.run(
        ["git", "-C", str(destino), *argumentos], input=entrada, capture_output=True, env=entorno, check=False
    )
    if proceso.returncode:
        raise ValueError(f'git {argumentos[0]} falló: {proceso.stderr.decode("utf-8", "replace").strip()}')
    return proceso.stdout.decode("utf-8").strip()


def preparar(ruta):
    destino = Path(ruta).resolve()
    if destino == ROOT or ROOT in destino.parents or destino in ROOT.parents:
        raise ValueError("la historia se escribe en un repositorio aparte, fuera de este")
    if destino.exists() and (not destino.is_dir() or any(destino.iterdir())):
        raise ValueError(f"el destino no está vacío: {destino}")
    destino.mkdir(parents=True, exist_ok=True)
    return destino


def exportar(ruta):
    destino = preparar(ruta)
    git(destino, "init", "--quiet", "--template=", "--object-format=sha1", f"--initial-branch={RAMA}")
    git(destino, "fast-import", "--quiet", "--date-format=raw", entrada=b"".join(flujo()))
    git(destino, "reset", "--quiet", "--hard", RAMA)
    return git(destino, "rev-parse", RAMA), int(git(destino, "rev-list", "--count", RAMA))
