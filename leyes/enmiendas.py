"""Cambios que la captura anuncia sin su texto, o que son posteriores a ella, leídos en su publicación."""

import re
from dataclasses import replace

from leyes import fuentes, gramatica, spij

SIN_TEXTO = "modificación anunciada sin su texto"
# La capa de texto de El Peruano separa «fi» y «fl» del resto de la palabra: «certifi cación».
LIGADURA = re.compile(r"(?<=f[il])(?<![Ww]ifi)(?<![Ww]i-fi) (?=[a-záéíóúñ])")
NUMERO_SUELTO = re.compile(r"^\s*[\"“]?\s*\d+-[A-ZÑ]\.\s*")


def aplicar(norma, enmiendas, actos):
    unidades = {unidad.id: unidad for unidad in norma.unidades}
    atendidas, fallos_leidos = set(), set()
    for enmienda in enmiendas:
        clave = enmienda["acto"]
        if "tras" in enmienda:
            unidad = crear_unidad(norma, unidades, enmienda)
        else:
            unidad = unidades[enmienda["unidad"]]

        if "suprimir" in enmienda:
            acto = registrado(clave, actos[clave])
            fallos_leidos.add(enmienda["nota"])
        elif enmienda.get("sin_nota"):
            acto = acto_posterior(norma, clave, actos[clave])
        elif enmienda.get("nota_parcial"):
            acto = acto_anotado(norma, unidad, clave, actos[clave], enmienda.get("nota"))
        else:
            anuncios, acto = acto_anunciado(norma, unidad, enmienda, actos[clave])
            atendidas.update(anuncio.anotacion for anuncio in anuncios)

        for linea, verbo in efectuar(norma, unidad, enmienda, acto, actos[clave]):
            norma.cambios.append(spij.Cambio(unidad.id, linea, verbo, acto))
    norma.pendientes[:] = [
        p for p in norma.pendientes
        if not (p.motivo == SIN_TEXTO and p.anotacion in atendidas)
        and not (p.motivo == spij.FALLO_SIN_DELIMITAR and p.linea in fallos_leidos)
    ]


def efectuar(norma, unidad, enmienda, acto, registro):
    """Aplica la enmienda y devuelve la línea que prueba cada cambio, con su verbo."""
    if "suprimir" in enmienda:
        supresion = enmienda["suprimir"]
        vigentes = spij.parrafos_en(unidad, acto.desde)
        parrafo = vigentes[posicion(vigentes, supresion["parrafo"])]
        if "expresiones" in supresion:
            spij.suprimir_expresiones(unidad, parrafo, supresion["expresiones"], acto, supresion.get("aviso", ""))
        else:
            cerrar([parrafo], acto)
        return [(linea_de_la_nota(norma, enmienda["nota"], acto.id), spij.INCONSTITUCIONAL)]
    if "restituir" in enmienda:
        return [(linea, "modificado") for linea in restituir(unidad, enmienda["restituir"], acto)]

    impreso = publicacion(registro["captura"])
    if "por_reglamentar" in enmienda:
        linea, texto = impreso[enmienda["linea"] - 1]
        norma.pendientes.append(
            spij.Pendiente(unidad.id, linea, enmienda["por_reglamentar"], gramatica.compactar(texto), spij.POR_REGLAMENTAR)
        )
        return []
    if enmienda.get("derogar"):
        cerrar(spij.parrafos_en(unidad, acto.desde), acto)
        return [(impreso[enmienda["linea"] - 1][0], "derogado")]
    return reescribir(unidad, enmienda, acto, impreso)


def reescribir(unidad, enmienda, acto, impreso):
    if enmienda.get("entero"):
        cerrar(spij.parrafos_en(unidad, acto.desde), acto)

    cambios = []
    for tramo in enmienda["tramos"]:
        rectificado = publicacion(tramo["rectificado"]) if "rectificado" in tramo else impreso
        nuevos = transcribir(rectificado, tramo, acto, enmienda.get("renumerar"))
        sustituir(unidad, acto, tramo, nuevos)
        modifica = enmienda.get("entero") or "desde" in tramo or tramo.get("sumilla")
        cambios.append((nuevos[0].linea, "modificado" if modifica and "tras" not in enmienda else "incorporado"))
    return cambios


def restituir(unidad, anulado, acto):
    """Cierra el texto que dio el acto anulado y repone, en su sitio, el que ese acto había reemplazado."""
    cerrar([parrafo for parrafo in unidad.parrafos if parrafo.acto == anulado and not parrafo.hasta], acto)

    repuestos, parrafos = [], []
    for parrafo in unidad.parrafos:
        parrafos.append(parrafo)
        if parrafo.acto_fin == anulado:
            repuesto = replace(parrafo, desde=acto.desde, acto=acto.id, hasta=None, acto_fin=None)
            repuestos.append(repuesto)
            parrafos.append(repuesto)
    if not repuestos:
        raise ValueError(f"la unidad no tiene texto que reponer: {anulado}, {unidad.id}")

    unidad.parrafos[:] = parrafos
    return [parrafo.linea for parrafo in repuestos]


def publicacion(captura):
    if not fuentes.fuente(captura)["oficial"]:
        raise ValueError(f"la enmienda requiere una publicación oficial: {captura}")
    return fuentes.lineas(captura)


def crear_unidad(norma, unidades, enmienda):
    """Abre un artículo, un nivel o una disposición después de la unidad que indica «tras»."""
    clave, previa = enmienda["unidad"], unidades[enmienda["tras"]]
    if clave in unidades:
        raise ValueError(f"la enmienda incorpora una unidad que ya existe: {clave}")

    linea = f'{enmienda["acto"]}:{enmienda["tramos"][0]["lineas"][0]}'
    if "nivel" in enmienda:
        clase, numero = enmienda["nivel"]
        ruta = (*(nivel for nivel in previa.ruta if nivel[0] != clase), (clase, numero))
        unidad = spij.Unidad(clave, "nivel", linea, ruta, previa.seccion, f"{clase} {numero}".upper())
    elif previa.clase == "disposicion":
        ordinal = clave.removeprefix(f"{previa.seccion}-").replace("-", " ").capitalize()
        unidad = spij.Unidad(clave, "disposicion", linea, previa.ruta, previa.seccion, ordinal)
    else:
        unidad = spij.Unidad(clave, "articulo", linea, previa.ruta, previa.seccion, f"Artículo {clave}")
    unidades[clave] = unidad
    norma.unidades.insert(norma.unidades.index(previa) + 1, unidad)
    return unidad


def acto_posterior(norma, clave, registro):
    """Fecha por el registro el acto que la captura, anterior a él, no anota."""
    if any(nota.acto == clave for unidad in norma.unidades for nota in unidad.notas):
        raise ValueError(f"la captura anota el acto que la enmienda declara sin nota: {clave}")
    return registrado(clave, registro)


def acto_anotado(norma, unidad, clave, registro, nota=None):
    """El acto que la captura ya anota, en la unidad o en la línea «nota», aunque no recoja todo lo que cambió."""
    for cambio in norma.cambios:
        anotado = cambio.linea == nota if nota else cambio.unidad == unidad.id
        if anotado and cambio.acto.id == clave:
            return cambio.acto

    # Una nota sin verbo de cambio, como «se reajustará de la siguiente manera», no deja un cambio, pero sí el acto y su día.
    fechas = {clave: registro["vigencia"]["desde"]} if "vigencia" in registro else {}
    for mencion in unidad.notas:
        acto = gramatica.leer_acto(mencion.texto, fechas) if mencion.acto == clave else None
        if acto and acto.publicacion.isoformat() == registro["publicacion"]:
            return acto
    raise ValueError(f"la captura no anota en la unidad el acto de la enmienda: {clave}, {unidad.id}")


def registrado(clave, registro):
    return gramatica.acto_registrado(clave, registro["publicacion"], registro.get("vigencia", {}).get("desde"))


def linea_de_la_nota(norma, linea, clave):
    if not any(nota.linea == linea and nota.acto == clave for unidad in norma.unidades for nota in unidad.notas):
        raise ValueError(f"la captura no anota el acto en la línea indicada: {clave}, {linea}")
    return linea


def acto_anunciado(norma, unidad, enmienda, registro):
    """La anotación que anuncia el cambio, en la propia unidad o en la línea que indica «nota»."""
    clave = enmienda["acto"]
    if "nota" in enmienda:
        notas = {nota.linea: nota for ajena in norma.unidades for nota in ajena.notas if nota.linea == enmienda["nota"]}
    else:
        notas = {nota.linea: nota for nota in unidad.notas if nota.acto == clave}
    anuncios = [p for p in norma.pendientes if p.linea in notas and p.motivo == SIN_TEXTO]

    fechas = {clave: registro["vigencia"]["desde"]} if "vigencia" in registro else {}
    leidos = {gramatica.leer_acto(notas[p.linea].texto, fechas) for p in anuncios}
    if len(leidos) != 1:
        raise ValueError(f"la enmienda carece de una fecha única en la captura: {clave}, {unidad.id}")
    acto = leidos.pop()
    if not acto or acto.id != clave or not acto.fechado or acto.publicacion.isoformat() != registro["publicacion"]:
        raise ValueError(f"la enmienda no coincide con el acto publicado: {clave}, {unidad.id}")
    return anuncios, acto


def transcribir(impreso, tramo, acto, renumerar):
    inicio, fin = tramo["lineas"]
    if not 1 <= inicio <= fin <= len(impreso):
        raise ValueError(f"rango fuera de la publicación: {acto.id}, {inicio}-{fin}")
    renglones = [(linea, LIGADURA.sub("", gramatica.compactar(texto))) for linea, texto in impreso[inicio - 1:fin] if texto.strip()]
    if tramo.get("unir"):
        renglones = unir(renglones)

    es_sumilla = tramo.get("sumilla", False)
    nuevos = []
    for linea, texto in renglones:
        cuerpo = limpiar_sumilla(linea, texto) if es_sumilla else limpiar_parrafo(texto)
        if renumerar:
            origen, destino = renumerar
            cuerpo = re.sub(rf"^{re.escape(origen)}(?=\.\d|\))", destino, cuerpo)
        if cuerpo:
            nuevos.append(spij.Parrafo(cuerpo, acto.desde, acto.id, es_sumilla=es_sumilla, linea=linea))

    if not nuevos:
        raise ValueError(f"rango vacío en la publicación: {acto.id}, {inicio}-{fin}")
    if "numerales" in tramo:
        numerar(nuevos, tramo["numerales"])
    return nuevos


def unir(renglones):
    """Junta las líneas que el PDF partió: solo una etiqueta, como «a)» o «63.1», abre un párrafo."""
    unidos = []
    for linea, texto in renglones:
        if unidos and gramatica.etiqueta(texto) is None:
            unidos[-1] = (unidos[-1][0], f"{unidos[-1][1]} {texto}")
        else:
            unidos.append((linea, texto))
    return unidos


def limpiar_sumilla(linea, texto):
    rotulo = gramatica.ARTICULO.match(texto) or NUMERO_SUELTO.match(texto) or gramatica.DISPOSICION.match(texto)
    sumilla = texto[rotulo.end():] if rotulo else gramatica.separar_comillas(texto)[0]
    sumilla = sumilla.strip().rstrip(".")
    # Tras el número del artículo, un paréntesis final es una sigla y no el cierre de un párrafo.
    if not gramatica.es_rotulo(sumilla.removesuffix(")") if rotulo else sumilla, maximo=300):
        raise ValueError(f"la línea no es una sumilla: {linea}")
    return sumilla


def limpiar_parrafo(texto):
    """Quita las comillas de la cita y el rótulo que la publicación imprime en la misma línea."""
    cuerpo, _, _ = gramatica.separar_comillas(texto)
    nivel = gramatica.NIVEL.match(cuerpo)
    if nivel and nivel[3]:
        return nivel[3]
    disposicion = gramatica.DISPOSICION.match(cuerpo)
    if disposicion:
        return cuerpo[disposicion.end():]
    return gramatica.ARTICULO.sub("", cuerpo, count=1)


def numerar(parrafos, numerales):
    """Antepone la numeración del texto ordenado a los párrafos que la publicación no numera."""
    if len(parrafos) != len(numerales):
        raise ValueError(f"la enmienda numera {len(numerales)} párrafos y la publicación trae {len(parrafos)}")
    for parrafo, numeral in zip(parrafos, numerales):
        parrafo.texto = f"{numeral} {parrafo.texto}"


def posicion(vigentes, prefijo):
    coinciden = [i for i, parrafo in enumerate(vigentes) if parrafo.texto.startswith(prefijo)]
    if len(coinciden) != 1:
        raise ValueError(f"la enmienda requiere un único párrafo con el inicio: {prefijo}")
    return coinciden[0]


def sustituir(unidad, acto, tramo, nuevos):
    vigentes = spij.parrafos_en(unidad, acto.desde)
    if tramo.get("sumilla"):
        cerrar([parrafo for parrafo in vigentes if parrafo.es_sumilla], acto)
        unidad.parrafos[0:0] = nuevos
        return

    hasta = posicion(vigentes, tramo["hasta"]) if "hasta" in tramo else len(vigentes)
    desde = posicion(vigentes, tramo["desde"]) if "desde" in tramo else hasta
    if desde > hasta:
        raise ValueError(f"límites invertidos en la enmienda: {acto.id}, {unidad.id}")
    cerrar(vigentes[desde:hasta], acto)
    indice = unidad.parrafos.index(vigentes[desde]) if desde < len(vigentes) else len(unidad.parrafos)
    unidad.parrafos[indice:indice] = nuevos


def cerrar(parrafos, acto):
    if any(parrafo.desde >= acto.desde or parrafo.hasta for parrafo in parrafos):
        raise ValueError(f"la enmienda se superpone a otro intervalo: {acto.id}")
    for parrafo in parrafos:
        parrafo.hasta, parrafo.acto_fin = acto.desde, acto.id
