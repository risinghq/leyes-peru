"""Lee las tablas anexas que imprime una publicación, con una fila por línea y sus celdas entre barras.

Cada lector devuelve, por el rótulo de cada tabla, sus filas como (clave, línea, texto).
"""

import re

from leyes import gramatica

TABLA = re.compile(r"[“\"]?(TABLA [IVX]+)")
COLUMNAS = "Infracciones | Referencia | Sanción"
NOTAS = "Notas:"
RUBRO = re.compile(r"(\d+)\. .+ \| Artículo (\d+)")
NUMERAL = re.compile(r"\| Numeral (\d+)\b")
NOTA = re.compile(r"\((\d+(?:-[A-Z])?)\) ")
OMISION = re.compile(r"\s*[(\[](?:…|\.{3})[)\]][.”\"]*$")
"""El «(…)» con que un acto salta lo que no cambia. También cierra la última celda que copia."""

CUADRO = re.compile(r"cuadro de tipificación", re.IGNORECASE)
PARTE_DEL_CUADRO = re.compile(r"([IVX]+)\. (?:CONDUCTOR|PEATON)")
GRUPO = re.compile(r"([A-Z])[A-Z]?\.? (?:MUY GRAVES|GRAVES|LEVES)")
CODIGO = re.compile(r"([A-Z])\.? ?0*(\d+) \|")

ANEXO = re.compile(r"ANEXO(?: [IVX]+)?")


def por_numerales(renglones):
    """Tablas cuyas filas se nombran por artículo y numeral, seguidas de sus notas."""
    tablas, filas, seccion, grupo = {}, None, None, None
    for linea, impreso in renglones:
        texto = limpiar(impreso)
        if inicio := TABLA.fullmatch(texto):
            filas = tablas.setdefault(inicio[1], [])
            seccion, grupo, texto = "rotulo", "rotulo", inicio[1]
        elif seccion == "rotulo" and RUBRO.match(texto):
            seccion, grupo = "filas", clave_de_fila(texto, filas, linea)
        elif texto == COLUMNAS:
            seccion, grupo = "filas", "columnas"
        elif texto == NOTAS:
            seccion, grupo = "notas", "notas"
        elif not texto or filas is None:
            continue
        elif seccion == "filas":
            grupo = clave_de_fila(texto, filas, linea)
        elif seccion == "notas" or NOTA.match(texto):
            seccion, grupo = "notas", clave_de_nota(texto, grupo, filas)
        elif seccion == "rotulo" and "SANCIONES)" in filas[-1][2]:
            grupo = "nombre"
        filas.append((grupo, linea, texto))
    return tablas


def por_codigos(renglones):
    """Tablas cuyas filas se nombran por su código, como «M.20». Lo que no abre otra fila continúa la anterior."""
    tablas, filas, grupo, nombre = {}, None, None, []
    for linea, impreso in renglones:
        texto = limpiar(impreso)
        if not texto:
            continue
        if CUADRO.match(texto):
            # El nombre se imprime antes de la parte del cuadro que encabeza.
            nombre = [("nombre", linea, texto)]
            continue

        if parte := PARTE_DEL_CUADRO.match(texto):
            filas = tablas.setdefault(parte[1], [])
            filas += nombre
            grupo, nombre = "rotulo", []
        elif filas is None:
            raise ValueError(f"fila sin tabla: {linea}")
        elif texto.startswith("CÓDIGO | "):
            grupo = "columnas"
        elif familia := GRUPO.fullmatch(texto):
            grupo = f"grupo {familia[1]}"
        elif codigo := CODIGO.match(texto):
            grupo = f"{codigo[1]}.{codigo[2]}"
        filas.append((grupo, linea, texto))
    return tablas


def por_renglones(renglones):
    """Tablas que ningún acto cambia: cada línea bajo el rótulo del anexo es una fila."""
    tablas, filas = {}, None
    for linea, impreso in renglones:
        texto = gramatica.compactar(impreso)
        if ANEXO.fullmatch(texto):
            filas = tablas.setdefault(texto, [])
        elif texto and filas is None:
            raise ValueError(f"fila sin tabla: {linea}")
        elif texto:
            filas.append((f"renglón {len(filas) + 1}", linea, texto))
    return tablas


LECTORES = {"numerales": por_numerales, "codigos": por_codigos, "renglones": por_renglones}


def limpiar(impreso):
    """Quita de cada celda las omisiones y la comilla que cierra la cita del acto."""
    celdas = [OMISION.sub("", celda) for celda in gramatica.compactar(impreso).split(" | ")]
    return " | ".join(celda.removesuffix("”") if celda.count("”") > celda.count("“") else celda for celda in celdas).strip()


def clave_de_fila(texto, filas, linea):
    if rubro := RUBRO.match(texto):
        return f"rubro {rubro[1]}"
    numeral = NUMERAL.search(texto)
    articulo = next((RUBRO.match(previo)[2] for clave, _, previo in reversed(filas) if clave.startswith("rubro")), None)
    if not numeral or not articulo:
        raise ValueError(f"fila sin artículo o numeral: {linea}")
    return f"{articulo}/{numeral[1]}"


def clave_de_nota(texto, grupo, filas):
    """Un guion antes de la primera nota numerada es una nota propia; dentro de ella, uno de sus párrafos."""
    if nota := NOTA.match(texto):
        return f"nota {nota[1]}"
    if grupo == "notas" or grupo.startswith("guion"):
        return f"guion {len({clave for clave, *_ in filas if clave.startswith('guion')}) + 1}"
    return grupo
