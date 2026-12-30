"""Las tablas anexas que la captura solo enlaza: su texto original y los cambios de cada acto, fila por fila.

`tablas.json` señala las publicaciones que las imprimen, que lee `tablas_impresas`.
"""

import re

from leyes import fuentes, gramatica, spij, tablas_impresas

CONTEXTO = re.compile(r"rotulo|columnas|notas|nombre|rubro \d+|grupo [A-Z]")
"""Lo que un acto imprime para situar la fila que cambia, aunque no lo cambie."""
RECTIFICADO = "(*) RECTIFICADO POR FE DE ERRATAS"
PUNTOS = "PUNTOS QUE ACUMULA"
BARRA = re.compile(r" ?\| ?")
CODIGO = re.compile(r"([A-Z])\.(\d+)")


def agregar(norma, declaradas, actos, base, renglones):
    """Añade a NORMA un anexo por tabla. RENGLONES son los de la captura, ya corregidos."""
    captura = dict(renglones)
    anotadas = {tabla["unidad"]: notas_de(tabla, declaradas["captura"], captura) for tabla in declaradas["tablas"]}
    atendidas = revisar_notas(declaradas, anotadas)

    for tabla in declaradas["tablas"]:
        clave = tabla["unidad"]
        propias = originales(tabla, declaradas, base)
        for cambio in declaradas["cambios"]:
            if clave in cambio["unidades"]:
                norma.cambios += aplicar(propias, tabla, cambio, actos, anotadas[clave], declaradas)

        unidad = spij.Unidad(clave, "anexo", propias[0][1].linea, encabezado=tabla["encabezado"])
        unidad.parrafos = [parrafo for _, parrafo in propias]
        unidad.notas = [
            spij.Nota(linea, texto, acto.id if acto else None)
            for linea, (texto, acto) in anotadas[clave].items()
            if linea in atendidas[clave]
        ]
        norma.unidades.append(unidad)

    norma.anotaciones += len(set().union(*atendidas.values()))
    revisar_filas(declaradas)


def leer(fuente, declaradas):
    lector = tablas_impresas.LECTORES[declaradas.get("filas_por", "numerales")]
    return lector(fuentes.lineas(fuente))


def originales(tabla, declaradas, base):
    """Las filas del texto original. Una tabla sin fuente nace con el acto que la incorpora."""
    fuente = tabla.get("fuente", declaradas.get("fuente"))
    if fuente is None:
        return []
    return [
        (clave, spij.Parrafo(texto, base.desde, base.id, linea=linea))
        for clave, linea, texto in leer(fuente, declaradas)[tabla["rotulo"]]
    ]


def notas_de(tabla, captura, renglones):
    """Las anotaciones de la captura bajo el enlace de la tabla, por su línea, con el acto que cita cada una."""
    notas = {}
    for numero in range(tabla["enlace"] + 1, tabla["fin"] + 1):
        linea = f"{captura}:{numero}"
        texto = gramatica.compactar(renglones[linea])
        if not texto:
            continue
        acto = gramatica.leer_acto(texto, {})
        if not texto.startswith("(*)") or (acto is None and texto != RECTIFICADO):
            raise ValueError(f"la captura no anota un acto en la línea: {linea}")
        notas[linea] = texto, acto
    return notas


def revisar_notas(declaradas, anotadas):
    """Las anotaciones que atiende cada tabla.

    Cada anotación de la captura tiene su cambio declarado, o el aviso de por qué no cambia ninguna fila.
    Cada cambio tiene su anotación, o el motivo de que falte.
    """
    captura = declaradas["captura"]
    atendidas = {unidad: set() for unidad in anotadas}
    for cambio in declaradas["cambios"]:
        for unidad, detalle in cambio["unidades"].items():
            if ("notas" in detalle) == ("sin_nota" in detalle):
                raise ValueError(f"el cambio requiere sus notas o el motivo de que falten: {cambio['acto']}, {unidad}")
            for numero in detalle.get("notas", ()):
                linea = f"{captura}:{numero}"
                _, acto = anotadas[unidad].get(linea, (None, None))
                if acto is None or acto.id != cambio["acto"]:
                    raise ValueError(f"la captura no anota el acto en la línea indicada: {cambio['acto']}, {linea}")
                atendidas[unidad].add(linea)

    for aviso in declaradas.get("avisos", ()):
        lineas = {f"{captura}:{numero}" for numero in aviso["notas"]}
        for unidad in aviso["unidades"]:
            if ajenas := lineas - anotadas[unidad].keys():
                raise ValueError(f"el aviso señala líneas sin anotación: {unidad}, {sorted(ajenas)}")
            atendidas[unidad] |= lineas

    if olvidadas := set().union(*anotadas.values()) - set().union(*atendidas.values()):
        raise ValueError(f"anotaciones de las tablas sin su cambio: {sorted(olvidadas)}")
    return atendidas


def aplicar(propias, tabla, cambio, actos, notas, declaradas):
    """Cambia las filas de una tabla y devuelve los cambios con la línea que prueba cada uno."""
    detalle, registro = cambio["unidades"][tabla["unidad"]], actos[cambio["acto"]]
    acto = fechar(cambio, registro, notas)
    impresas = {}
    if "filas" in detalle or "puntos" in detalle:
        for clave, linea, texto in leer(fuente_de(cambio), declaradas)[tabla["rotulo"]]:
            impresas.setdefault(clave, []).append((linea, texto))

    copias = [(fila, False) for fila in detalle.get("filas", ())]
    copias += [(fila, True) for fila in detalle.get("puntos", ())]
    cambios = []
    for fila, solo_puntos in copias:
        destino, origen = fila if isinstance(fila, list) else (fila, fila)
        if origen not in impresas:
            raise ValueError(f"la publicación no imprime la fila: {acto.id}, {tabla['unidad']}, {origen}")
        # Un rubro que la publicación repite en dos artículos es el mismo texto.
        renglones = impresas[origen][:1] if origen.startswith("rubro") else impresas[origen]
        if solo_puntos:
            renglones = [(linea, con_sus_puntos(propias, destino, texto, acto)) for linea, texto in renglones]
        nuevos = [spij.Parrafo(texto, acto.desde, acto.id, linea=linea) for linea, texto in renglones]
        cambios.append(spij.Cambio(tabla["unidad"], nuevos[0].linea, poner(propias, destino, nuevos, acto), acto))

    for clave in detalle.get("retirar", ()):
        cerrar(vigentes(propias, clave), clave, acto)
    if "retirar" in detalle:
        lineas = pruebas(cambio, detalle, declaradas["captura"])
        cambios += [spij.Cambio(tabla["unidad"], linea, "derogado", acto) for linea in lineas]
    return cambios


def con_sus_puntos(propias, clave, impresa, acto):
    """La fila en vigor con los puntos de la IMPRESA, para el acto que solo cambia el puntaje."""
    anteriores = vigentes(propias, clave)
    if len(anteriores) != 1:
        raise ValueError(f"el puntaje cambia en una fila que no ocupa un solo renglón en vigor: {acto.id}, {clave}")

    columna = BARRA.split(vigentes(propias, "columnas")[0].texto).index(PUNTOS)
    celdas = BARRA.split(anteriores[0].texto)
    celdas[columna] = BARRA.split(impresa)[columna]
    return gramatica.compactar(" | ".join(celdas))


def fuente_de(cambio):
    return f"elperuano-{cambio['acto'].replace('decreto-supremo-', 'ds-')}-tablas"


def fechar(cambio, registro, notas):
    """El día en que rige el cambio: el del acto, o el de «rige» si su cláusula separa unas filas de otras."""
    clave, vigencia = cambio["acto"], registro.get("vigencia", {})
    general = None if "unidades" in vigencia else vigencia.get("desde")
    acto = gramatica.acto_registrado(clave, registro["publicacion"], general)
    if any(nota.publicacion != acto.publicacion for _, nota in notas.values() if nota and nota.id == clave):
        raise ValueError(f"la captura y el catálogo no coinciden en la publicación: {clave}")
    if "rige" not in cambio:
        return acto

    fechas = {acto.desde, vigencia.get("desde"), *(clausula["desde"] for clausula in vigencia.get("aparte", ()))}
    if cambio["rige"] not in fechas:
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
    """Sustituye la fila, o la agrega en su lugar, y dice cuál de las dos cosas hizo."""
    fila = clave.partition(" párrafo ")[0]
    anteriores = vigentes(propias, clave)
    if anteriores:
        cerrar(anteriores, clave, acto)
        posicion = next(i for i, (_, parrafo) in enumerate(propias) if parrafo is anteriores[-1]) + 1
    else:
        posicion = lugar_de(fila, [propia for propia, _ in propias])

    propias[posicion:posicion] = [(fila, nuevo) for nuevo in nuevos]
    return "modificado" if anteriores else "incorporado"


def lugar_de(fila, claves):
    """Dónde entra una fila nueva: tras el código anterior, al final de su artículo o de las notas, o al final."""
    if codigo := CODIGO.fullmatch(fila):
        grupo, numero = codigo[1], int(codigo[2])
        previas = [f"grupo {grupo}", *(f"{grupo}.{menor}" for menor in range(1, numero + 1))]
        anteriores = [i for i, clave in enumerate(claves) if clave in previas]
    else:
        familia = fila.partition("/")[0] + "/" if "/" in fila else "nota "
        anteriores = [i for i, clave in enumerate(claves) if fila.startswith(familia) and clave.startswith(familia)]
    return anteriores[-1] + 1 if anteriores else len(claves)


def revisar_filas(declaradas):
    """Cada fila que imprime la publicación de un acto figura en los cambios declarados."""
    copiadas = {}
    for cambio in declaradas["cambios"]:
        for unidad, detalle in cambio["unidades"].items():
            filas = [*detalle.get("filas", ()), *detalle.get("puntos", ())]
            origenes = {fila[1] if isinstance(fila, list) else fila for fila in filas}
            if origenes:
                copiadas.setdefault((fuente_de(cambio), unidad), set()).update(origenes)

    rotulos = {tabla["unidad"]: tabla["rotulo"] for tabla in declaradas["tablas"]}
    for fuente in {fuente for fuente, _ in copiadas}:
        impresos = leer(fuente, declaradas)
        for unidad, rotulo in rotulos.items():
            impresas = {clave for clave, *_ in impresos.get(rotulo, ()) if not CONTEXTO.fullmatch(clave)}
            if olvidadas := impresas - copiadas.get((fuente, unidad), set()):
                raise ValueError(f"filas publicadas sin su cambio: {fuente}, {unidad}, {sorted(olvidadas)}")
