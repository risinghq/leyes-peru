import re

from leyes import fuentes, gramatica, spij


def aplicar(norma, enmiendas, actos):
    unidades = {unidad.id: unidad for unidad in norma.unidades}
    for enmienda in enmiendas:
        unidad = unidades[enmienda["unidad"]]
        clave = enmienda["acto"]
        registro = actos[clave]
        acto = acto_de_las_notas(norma, unidad, clave, registro)
        captura = registro["captura"]
        if not fuentes.fuente(captura)["oficial"]:
            raise ValueError(f"la enmienda requiere una publicación oficial: {clave}")
        impreso = fuentes.lineas(captura)

        for tramo in enmienda["tramos"]:
            nuevos = transcribir(impreso, tramo, acto, enmienda.get("renumerar"))
            sustituir(unidad, acto, tramo, nuevos)
            verbo = "modificado" if "desde" in tramo or tramo.get("sumilla") else "incorporado"
            norma.cambios.append(spij.Cambio(unidad.id, nuevos[0].linea, verbo, acto))


def acto_de_las_notas(norma, unidad, clave, registro):
    fechas = {clave: registro["vigencia"]["desde"]} if "vigencia" in registro else {}
    notas = {nota.linea: nota for nota in unidad.notas if nota.acto == clave}
    pendientes = [p for p in norma.pendientes if p.unidad == unidad.id and p.linea in notas
                  and p.motivo == "modificación anunciada sin su texto"]
    actos = {gramatica.leer_acto(notas[p.linea].texto, fechas) for p in pendientes}
    if len(actos) != 1:
        raise ValueError(f"la enmienda carece de una fecha única en la captura: {clave}, {unidad.id}")

    acto = actos.pop()
    if not acto or not acto.fechado or acto.publicacion.isoformat() != registro["publicacion"]:
        raise ValueError(f"la enmienda no coincide con el acto publicado: {clave}, {unidad.id}")
    norma.pendientes[:] = [p for p in norma.pendientes if p not in pendientes]
    return acto


def transcribir(impreso, tramo, acto, renumerar):
    inicio, fin = tramo["lineas"]
    if not 1 <= inicio <= fin <= len(impreso):
        raise ValueError(f"rango fuera de la publicación: {acto.id}, {inicio}-{fin}")

    nuevos = []
    for linea, texto in impreso[inicio - 1:fin]:
        cuerpo, _, _ = gramatica.separar_comillas(texto)
        if not cuerpo:
            continue
        if tramo.get("sumilla"):
            articulo = gramatica.ARTICULO.match(texto)
            if not articulo:
                raise ValueError(f"la sumilla no empieza con un artículo: {linea}")
            cuerpo = texto[articulo.end():].strip()
        if renumerar:
            origen, destino = renumerar
            cuerpo = re.sub(rf"^{re.escape(origen)}(?=\.\d)", destino, cuerpo)
        nuevos.append(spij.Parrafo(cuerpo, acto.desde, acto.id, es_sumilla=tramo.get("sumilla", False), linea=linea))

    if not nuevos:
        raise ValueError(f"rango vacío en la publicación: {acto.id}, {inicio}-{fin}")
    return nuevos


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
