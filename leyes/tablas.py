"""Las tablas anexas que la captura solo enlaza: su texto original y los cambios de cada acto, fila por fila.

`tablas.json` señala las publicaciones que las imprimen. Cada una tiene una fila por línea, con sus celdas entre barras.
"""

import re

from leyes import fuentes, gramatica, spij

TABLA = re.compile(r"[“\"]?(TABLA [IVX]+)")
COLUMNAS = "Infracciones | Referencia | Sanción"
NOTAS = "Notas:"
RUBRO = re.compile(r"(\d+)\. .+ \| Artículo (\d+)")
NUMERAL = re.compile(r"\| Numeral (\d+)\b")
NOTA = re.compile(r"\((\d+(?:-[A-Z])?)\) ")
OMISION = re.compile(r"\s*[(\[](?:…|\.{3})[)\]][.”\"]*$")
"""El «(…)» con que un acto salta lo que no cambia. También cierra la última celda que copia."""
CONTEXTO = re.compile(r"rotulo|columnas|notas|nombre|rubro \d+")
"""Lo que un acto imprime para situar la fila que cambia, aunque no lo cambie."""


def agregar(norma, declaradas, actos, base, renglones):
    """Añade a NORMA un anexo por tabla. RENGLONES son los de la captura, ya corregidos."""
    impresas = leer(fuentes.lineas(declaradas["fuente"]))
    captura = dict(renglones)
    anotadas = {tabla["unidad"]: notas_de(tabla, declaradas["captura"], captura) for tabla in declaradas["tablas"]}
    revisar_notas(declaradas["cambios"], anotadas, declaradas["captura"])

    for tabla in declaradas["tablas"]:
        propias = [
            (clave, spij.Parrafo(texto, base.desde, base.id, linea=linea))
            for clave, linea, texto in impresas[tabla["rotulo"]]
        ]
        unidad = spij.Unidad(tabla["unidad"], "anexo", propias[0][1].linea, encabezado=tabla["encabezado"])
        for cambio in declaradas["cambios"]:
            if tabla["unidad"] in cambio["unidades"]:
                norma.cambios += aplicar(propias, tabla, cambio, actos, anotadas[tabla["unidad"]], declaradas["captura"])

        unidad.parrafos = [parrafo for _, parrafo in propias]
        unidad.notas = [spij.Nota(linea, texto, acto.id) for linea, (texto, acto) in anotadas[tabla["unidad"]].items()]
        norma.unidades.append(unidad)
        norma.anotaciones += len(unidad.notas)
    revisar_filas(declaradas)


def leer(renglones):
    """Las filas de cada tabla de una publicación, como (clave, línea, texto)."""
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


def notas_de(tabla, captura, renglones):
    """Las anotaciones de la captura bajo el enlace de la tabla, por su línea, con el acto que cita cada una."""
    notas = {}
    for numero in range(tabla["enlace"] + 1, tabla["fin"] + 1):
        linea = f"{captura}:{numero}"
        texto = gramatica.compactar(renglones[linea])
        if not texto:
            continue
        acto = gramatica.leer_acto(texto, {})
        if not texto.startswith("(*)") or acto is None:
            raise ValueError(f"la captura no anota un acto en la línea: {linea}")
        notas[linea] = texto, acto
    return notas


def revisar_notas(cambios, anotadas, captura):
    """Cada anotación de la captura tiene su cambio declarado, y cada cambio su anotación o el motivo de que falte."""
    atendidas = {unidad: set() for unidad in anotadas}
    for cambio in cambios:
        for unidad, detalle in cambio["unidades"].items():
            if ("notas" in detalle) == ("sin_nota" in detalle):
                raise ValueError(f"el cambio requiere sus notas o el motivo de que falten: {cambio['acto']}, {unidad}")
            for numero in detalle.get("notas", ()):
                linea = f"{captura}:{numero}"
                if linea not in anotadas[unidad] or anotadas[unidad][linea][1].id != cambio["acto"]:
                    raise ValueError(f"la captura no anota el acto en la línea indicada: {cambio['acto']}, {linea}")
                atendidas[unidad].add(linea)
    if olvidadas := [linea for unidad, notas in anotadas.items() for linea in notas if linea not in atendidas[unidad]]:
        raise ValueError(f"anotaciones de las tablas sin su cambio: {olvidadas}")


def aplicar(propias, tabla, cambio, actos, notas, captura):
    """Cambia las filas de una tabla y devuelve los cambios con la línea que prueba cada uno."""
    detalle, registro = cambio["unidades"][tabla["unidad"]], actos[cambio["acto"]]
    acto = fechar(cambio, registro, notas)
    impresas = {}
    if "filas" in detalle:
        for clave, linea, texto in leer(fuentes.lineas(fuente_de(cambio)))[tabla["rotulo"]]:
            impresas.setdefault(clave, []).append((linea, texto))

    cambios = []
    for fila in detalle.get("filas", ()):
        destino, origen = fila if isinstance(fila, list) else (fila, fila)
        if origen not in impresas:
            raise ValueError(f"la publicación no imprime la fila: {acto.id}, {tabla['unidad']}, {origen}")
        # Un rubro que la publicación repite en dos artículos es el mismo texto.
        renglones = impresas[origen][:1] if origen.startswith("rubro") else impresas[origen]
        nuevos = [spij.Parrafo(texto, acto.desde, acto.id, linea=linea) for linea, texto in renglones]
        cambios.append(spij.Cambio(tabla["unidad"], nuevos[0].linea, poner(propias, destino, nuevos, acto), acto))

    for clave in detalle.get("retirar", ()):
        cerrar(vigentes(propias, clave), clave, acto)
    if "retirar" in detalle:
        cambios += [spij.Cambio(tabla["unidad"], linea, "derogado", acto) for linea in pruebas(cambio, detalle, captura)]
    return cambios


def fuente_de(cambio):
    return f"elperuano-{cambio['acto']}-tablas"


def fechar(cambio, registro, notas):
    """El día en que rige el cambio: el del acto, o el de «rige» si su cláusula separa unas filas de otras."""
    clave, vigencia = cambio["acto"], registro.get("vigencia", {})
    general = None if "unidades" in vigencia else vigencia.get("desde")
    acto = gramatica.acto_registrado(clave, registro["publicacion"], general)
    if any(nota.publicacion != acto.publicacion for _, nota in notas.values() if nota.id == clave):
        raise ValueError(f"la captura y el catálogo no coinciden en la publicación: {clave}")
    if "rige" not in cambio:
        return acto
    if cambio["rige"] not in {acto.desde, vigencia.get("desde")}:
        raise ValueError(f"la fecha no es la de una cláusula del acto: {clave}, {cambio['rige']}")
    return gramatica.acto_registrado(clave, registro["publicacion"], cambio["rige"])


def pruebas(cambio, detalle, captura):
    """Las líneas que derogan filas: las de la publicación que señala «prueba» o la última anotación del acto."""
    if "prueba" in cambio:
        return [f"{fuente_de(cambio)}:{numero}" for numero in cambio["prueba"]]
    return [f"{captura}:{detalle['notas'][-1]}"]


def vigentes(propias, clave):
    """Los párrafos en vigor de una fila o nota. «nota 4 párrafo 1» es solo el primero de los suyos."""
    fila, _, orden = clave.partition(" párrafo ")
    parrafos = [parrafo for propia, parrafo in propias if propia == fila and parrafo.hasta is None]
    return parrafos[int(orden) - 1:int(orden)] if orden else parrafos


def cerrar(parrafos, clave, acto):
    if not parrafos:
        raise ValueError(f"el acto cambia una fila que no está en vigor: {acto.id}, {clave}")
    for parrafo in parrafos:
        if parrafo.desde >= acto.desde:
            raise ValueError(f"los cambios de la fila no están en orden: {acto.id}, {clave}")
        parrafo.hasta, parrafo.acto_fin = acto.desde, acto.id


def poner(propias, clave, nuevos, acto):
    """Sustituye la fila, o la agrega al final de su artículo o de las notas, y dice cuál de las dos cosas hizo."""
    fila = clave.partition(" párrafo ")[0]
    anteriores = vigentes(propias, clave)
    if anteriores:
        cerrar(anteriores, clave, acto)
        previo = anteriores[-1]
    else:
        familia = fila.partition("/")[0] + "/" if "/" in fila else "nota "
        previo = [parrafo for propia, parrafo in propias if propia.startswith(familia)][-1]

    posicion = next(i for i, (_, parrafo) in enumerate(propias) if parrafo is previo) + 1
    propias[posicion:posicion] = [(fila, nuevo) for nuevo in nuevos]
    return "modificado" if anteriores else "incorporado"


def revisar_filas(declaradas):
    """Cada fila que imprime la publicación de un acto figura en los cambios declarados."""
    copiadas = {}
    for cambio in declaradas["cambios"]:
        for unidad, detalle in cambio["unidades"].items():
            origenes = {fila[1] if isinstance(fila, list) else fila for fila in detalle.get("filas", ())}
            copiadas.setdefault((fuente_de(cambio), unidad), set()).update(origenes)

    rotulos = {tabla["unidad"]: tabla["rotulo"] for tabla in declaradas["tablas"]}
    for (fuente, unidad), origenes in copiadas.items():
        impresas = {clave for clave, *_ in leer(fuentes.lineas(fuente)).get(rotulos[unidad], ()) if not CONTEXTO.fullmatch(clave)}
        if olvidadas := impresas - origenes:
            raise ValueError(f"filas publicadas sin su cambio: {fuente}, {unidad}, {sorted(olvidadas)}")
