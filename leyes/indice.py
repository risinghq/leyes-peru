"""El índice por materia del SPIJ, y lo que el archivo tiene de sus leyes."""

import csv
import re
from collections import Counter
from datetime import date
from itertools import groupby

from leyes import compilacion, inventario
from leyes.corpus import ROOT, exigir_https, leer_json, plano

CAMPOS = ("identificador", "norma", "titulo", "materias")
CAMPOS_DE_DESCARTE = ("identificador", "estado", "nota")
DESCARTES = ("derogada", "enlace errado")
ESTADOS = ("con texto", "solo como acto", "ausente", *DESCARTES)

LEY = re.compile(
    r"\b(decreto legislativo|d\. ?leg(?:islativo)?\.?|decreto ley|d\. ?ley|d\. ?l\.?|ley),? ?"
    r"(?:n ?[°ºª.o]{0,2})? ?(\d[\d.]*)"
)
OTRA_NORMA = re.compile(r"(?:decreto|resolucion|circular|directiva|ordenanza|acuerdo|d\.|r\.)(?:(?! que )\D){0,90}\d")
ARTICULOS = re.compile(r"[,.]? *(?:arts?\b|art[ií]culos?\b|cap[ií]tulo\b|disp\b).*$", re.IGNORECASE)
# «D. L. N° 21941» es un decreto ley y «D. L. N° 1070» un decreto legislativo: solo el número los distingue.
ULTIMO_DECRETO_LEGISLATIVO = 9999
LEY_DE_LA_CLAVE = re.compile(r"-(ley|dl|dleg)-(\d+)\b")


def catalogo():
    return leer_json("catalogo/indice-spij.json")


def leer_tabla(archivo, campos):
    with (ROOT / archivo).open(encoding="utf-8", newline="") as flujo:
        lector = csv.DictReader(flujo)
        if tuple(lector.fieldnames or ()) != campos:
            raise ValueError(f"encabezado inválido en {archivo}")
        return list(lector)


def filas():
    return leer_tabla(catalogo()["archivo"], CAMPOS)


def descartes():
    """Las leyes que ya se leyeron y no se archivan: las derogadas y las que el índice enlaza mal."""
    return leer_tabla(catalogo()["descartes"], CAMPOS_DE_DESCARTE)


def es_numero_de_norma(texto):
    llano = plano(texto)
    return bool(LEY.match(llano) or OTRA_NORMA.match(llano))


def menciones(enlaces):
    """Cada mención de una norma: el índice reparte su título y su número en enlaces seguidos."""
    for identificador, grupo in groupby(enlaces, key=lambda enlace: enlace[0]):
        textos = [" ".join(texto.split()) for _, texto in grupo if texto.strip()]
        numeros = [ARTICULOS.sub("", texto) for texto in textos if es_numero_de_norma(texto)]
        titulos = [texto for texto in textos if not es_numero_de_norma(texto)]
        yield identificador, numeros[:1], titulos[:1]


def reunir(por_materia):
    """Una fila por norma, con el número y el título que más se repiten entre sus materias."""
    normas = {}
    for materia, enlaces in por_materia.items():
        for identificador, numero, titulo in menciones(enlaces):
            if identificador in por_materia:
                continue
            numeros, titulos, materias = normas.setdefault(identificador, (Counter(), Counter(), {}))
            numeros.update(numero)
            titulos.update(titulo)
            materias[materia] = None

    for identificador in sorted(normas, key=lambda clave: int(clave[1:])):
        numeros, titulos, materias = normas[identificador]
        norma, titulo = (max(cuenta, key=cuenta.get, default="") for cuenta in (numeros, titulos))
        yield dict(zip(CAMPOS, (identificador, norma, titulo, " ".join(materias))))


def clave_de_ley(nombre, numero):
    """Las leyes y los decretos leyes comparten una numeración; los decretos legislativos tienen la suya."""
    cifra = int(numero.replace(".", ""))
    es_ley = "ley" in nombre or cifra > ULTIMO_DECRETO_LEGISLATIVO
    return ("ley" if es_ley else "decreto legislativo", cifra)


def leyes_de_la_clave(clave):
    return {clave_de_ley(*par) for par in LEY_DE_LA_CLAVE.findall(clave)}


def leyes_citadas(texto):
    return {clave_de_ley(*par) for par in LEY.findall(plano(texto))}


def ley(fila):
    hallada = LEY.match(plano(fila["norma"]))
    return clave_de_ley(*hallada.groups()) if hallada else None


def leyes_con_texto():
    """Las que nombra una norma archivada o su fila del inventario: así un texto único cubre su ley."""
    archivadas = inventario.cubiertas()
    leyes = {clave: registro for clave, registro in compilacion.instrumentos().items() if "reglamento" not in clave}

    nombres = [f"{fila['titulo']} {fila['norma']}" for fila in inventario.filas() if fila["id"] in archivadas]
    nombres += [registro["titulo"] for registro in leyes.values()]
    return set().union(*map(leyes_de_la_clave, leyes), *map(leyes_citadas, nombres))


def leyes_como_acto():
    return set().union(*(leyes_citadas(clave.replace("-", " ")) for clave in compilacion.actos()))


def estados():
    capturas = {captura["id"] for registro in compilacion.instrumentos().values() for captura in registro["capturas"]}
    con_texto, como_acto = leyes_con_texto(), leyes_como_acto()
    descartadas = {descarte["identificador"]: descarte["estado"] for descarte in descartes()}

    for fila in filas():
        clave = ley(fila)
        if not clave:
            continue
        if fila["identificador"] in capturas or clave in con_texto:
            yield fila, "con texto"
        elif fila["identificador"] in descartadas:
            yield fila, descartadas[fila["identificador"]]
        else:
            yield fila, "solo como acto" if clave in como_acto else "ausente"


def fuera_de_las_listas(registradas):
    """Una ley sin texto en el SPIJ se archiva desde su publicación: la enlaza con el índice el número de su clave."""
    identificadores = {fila["identificador"] for fila in registradas}
    leyes = {ley(fila) for fila in registradas}
    return [
        clave
        for clave, registro in compilacion.instrumentos().items()
        if "inventario" not in registro
        and identificadores.isdisjoint(captura["id"] for captura in registro["capturas"])
        and leyes.isdisjoint(leyes_de_la_clave(clave))
    ]


def revisar_descartes(identificadores):
    vistos = set()
    for descarte in descartes():
        identificador = descarte["identificador"]
        if identificador not in identificadores or identificador in vistos:
            raise ValueError(f"descarte repetido o ajeno al índice del SPIJ: {identificador}")
        if descarte["estado"] not in DESCARTES or not descarte["nota"]:
            raise ValueError(f"descarte sin estado o sin nota: {identificador}")
        vistos.add(identificador)


def revisar():
    exigir_https(catalogo()["fuente"])
    date.fromisoformat(catalogo()["captura"])
    registradas = filas()
    if len({fila["identificador"] for fila in registradas}) != len(registradas):
        raise ValueError("el índice del SPIJ repite un identificador")
    if len(registradas) != catalogo()["registros"]:
        raise ValueError("el índice del SPIJ no tiene las filas que declara")
    if ajenas := {materia for fila in registradas for materia in fila["materias"].split()} - catalogo()["materias"].keys():
        raise ValueError(f"materias sin nombre en el índice del SPIJ: {sorted(ajenas)}")

    identificadores = {fila["identificador"] for fila in registradas}
    revisar_descartes(identificadores)
    if sueltos := fuera_de_las_listas(registradas):
        raise ValueError(f"instrumentos sin fila en el inventario ni en el índice del SPIJ: {sueltos}")
    return len(registradas)
