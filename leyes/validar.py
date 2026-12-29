from leyes import (
    compilacion,
    congresistas,
    constitucion,
    contraste,
    cotejo,
    ediciones,
    expedientes,
    fuentes,
    hojas,
    indice,
    inventario,
    normas,
    proyectos,
    reformas,
    vinculos,
    votaciones,
)


def del_texto():
    yield f"Fuentes archivadas con su sha256. Capturas: {fuentes.revisar()}."
    yield f"Archivos de correcciones y decisiones: {compilacion.revisar_decisiones()}."
    for clave, articulos in ediciones.revisar():
        yield f"Edición {clave}. Artículos: {articulos}."
    yield f"Compilaciones fundacionales. Normas: {contraste.revisar_compilaciones()}."

    unidades, versiones = constitucion.revisar()
    yield f"Constitución reproducida desde la captura. Unidades: {unidades}. Versiones: {versiones}."
    for clave in normas.codigos():
        yield f"{clave} reproducida desde la captura. Artículos: {normas.revisar_codigo(clave)}."
    yield f"Actos con una sola fecha de publicación en todos los textos: {len(expedientes.publicaciones_de_actos())}."


def del_cotejo():
    recuento, registradas = cotejo.revisar()
    for grupo in ("ley", "edicion", "original"):
        pares = [par for clave, par in recuento.items() if clave.startswith(f"{grupo}:")]
        iguales, total = (sum(columna) for columna in zip(*pares))
        yield f"Cotejo de la Constitución, {grupo}. Coinciden: {iguales} de {total}."
    yield f"Diferencias del cotejo registradas: {registradas}. De metadatos: {len(cotejo.metadatos())}."
    for clave in filter(contraste.tiene_referencia, normas.codigos()):
        distintos, ausentes = len(contraste.acuerdo(clave)[1]), len(contraste.ausentes(clave))
        yield (
            f"Contraste de {clave}. Párrafos distintos: {distintos}. Tramos solo en la referencia: {ausentes}. "
            f"Por decidir: {contraste.por_decidir(clave)}."
        )


def del_procedimiento():
    rondas, listas, votos = votaciones.revisar(reformas.leyes_ordinarias())
    yield f"Votaciones: {rondas}. Con lista nominal: {listas}. Votos individuales: {votos}."
    yield f"Reformas constitucionales con proyecto y votación: {reformas.revisar()}."
    for periodo, camara, total in proyectos.revisar_registros():
        yield f"Registro de proyectos {periodo}, {camara}. Expedientes: {total}."
    yield f"Proyectos publicados como ley, 1995-2021: {vinculos.revisar()}."
    yield f"Reformas constitucionales frustradas: {proyectos.revisar_fichas(votaciones.catalogo())}."
    yield f"Leyes que modifican códigos, con expediente: {expedientes.revisar(expedientes.catalogo())}."
    yield f"Congresistas en las relaciones por período: {congresistas.revisar()}."
    listas, votos = hojas.revisar()
    yield f"Votaciones de esas leyes con lista de nombres: {listas}. Votos individuales: {votos}."
    yield f"Inventario nacional. Normas: {inventario.revisar()}."
    yield f"Índice por materia del SPIJ. Normas: {indice.revisar()}."


def revisar():
    for parte in (del_texto, del_cotejo, del_procedimiento):
        yield from parte()
    yield "Corpus válido."
