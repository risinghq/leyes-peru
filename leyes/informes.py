from leyes import (
    calendario,
    compilacion,
    constitucion,
    cotejo,
    ediciones,
    expedientes,
    hojas,
    normas,
    proyectos,
    reformas,
    ultractividad,
    votaciones,
)
from leyes.compilacion import CONSTITUCION
from leyes.corpus import coincidencias, registros


def registro_de(norma, unidad):
    registro = constitucion.historia(unidad) if norma == CONSTITUCION else normas.historia(norma, unidad)
    if not registro["versiones"] and not registro.get("incorporacion_pendiente"):
        raise ValueError(f"la unidad {unidad} no tiene texto propio en {norma}")
    return registro


def texto_en(norma, unidad, dia):
    if norma == CONSTITUCION:
        return constitucion.texto_en(unidad, dia)
    registro = registro_de(norma, unidad)
    entrada = version_aplicable(norma, unidad, registro["versiones"], dia)
    return entrada, entrada and normas.texto_de(registro, entrada)


def version_aplicable(norma, unidad, versiones, dia):
    if ultractividad.se_aplica(norma, unidad, dia):
        return ultractividad.ultimo_texto(versiones, dia)
    return compilacion.version_en(versiones, dia)


def avisos(norma, unidad, dia, distrito=None):
    aviso = compilacion.aviso_de_vigencia(registro_de(norma, unidad)["versiones"], dia)
    if aviso:
        yield aviso
    if norma != CONSTITUCION:
        yield from normas.avisos(norma, unidad, dia)
    if ultractividad.se_aplica(norma, unidad, dia):
        yield from ultractividad.avisos(norma, unidad, dia, distrito)
        return
    yield from calendario.avisos(norma, unidad, dia, distrito)


def exigir_cobertura(norma, unidad, dia):
    """Un artículo puede regir antes que el resto de su norma: entonces cuenta desde su propio comienzo."""
    base = compilacion.instrumento(norma)["desde"]
    primeras = [version["desde"] for version in registro_de(norma, unidad)["versiones"][:1]]
    if dia < min(base, *primeras):
        raise ValueError(f"fecha anterior a la cobertura del artículo {unidad}")


def ver(norma, unidad, dia):
    registro = registro_de(norma, unidad)
    exigir_cobertura(norma, unidad, dia)
    _, texto = texto_en(norma, unidad, dia)
    if not registro["versiones"]:
        return f'{registro["titulo"]}. Vigencia pendiente de la publicación del reglamento.\n'
    if texto is None:
        primera = registro["versiones"][0]
        if acto := registro.get("incorporacion_pendiente"):
            return (
                f'{registro["titulo"]} incorporado por {acto}, sin fecha de vigencia establecida. '
                f'Primer texto fechado: {primera["desde"]}, por {primera["actos"][-1]}.\n'
            )
        return f'{registro["titulo"]} incorporado desde {primera["desde"]} por {primera["actos"][-1]}.\n'
    return texto


def diferencia(norma, unidad, desde, hasta):
    for dia in (desde, hasta):
        exigir_cobertura(norma, unidad, dia)
    viejo, nuevo = (texto_en(norma, unidad, dia)[1] or "" for dia in (desde, hasta))
    return ediciones.diferencia(viejo, nuevo, f"{desde}/{unidad}", f"{hasta}/{unidad}")


def textos_vigentes(norma, dia):
    if norma == CONSTITUCION:
        yield from constitucion.textos_vigentes(dia)
        return
    for unidad in normas.unidades(norma):
        registro = normas.historia(norma, unidad)
        entrada = version_aplicable(norma, unidad, registro["versiones"], dia)
        if entrada and entrada["texto"]:
            yield unidad, normas.texto_de(registro, entrada)


def buscar(norma, consulta, dia):
    return coincidencias(consulta, textos_vigentes(norma, dia))


def historial(norma, unidad):
    registro = registro_de(norma, unidad)
    if norma == CONSTITUCION:
        yield from menciones(unidad)
    for entrada in registro["versiones"]:
        estado = [entrada["estado"]] if "estado" in entrada else []
        yield entrada["desde"], ", ".join(entrada["actos"]), entrada["fuente"], *estado
    if acto := registro.get("incorporacion_pendiente"):
        yield "incorporación sin fecha" if registro["versiones"] else "vigencia pendiente", acto, compilacion.fuente_del_acto(acto, norma)


def menciones(unidad):
    for clave, edicion in registros("ediciones").items():
        if unidad in ediciones.articulos(ediciones.texto(clave)):
            yield "Edición", clave, edicion["fuente"]
    for origen, publicacion, ley, accion, fuente in reformas.menciones(unidad):
        yield origen, publicacion, ley, *([accion] if accion else []), fuente


def lista_de_reformas(articulo):
    for clave, entrada in reformas.catalogo().items():
        if articulo and articulo not in entrada["articulos"] and articulo not in reformas.unidades(clave):
            continue
        registradas = reformas.tramite(clave)["votaciones"]
        nominales = sum("nominal" in votaciones.votacion(votacion) for votacion in registradas)
        yield entrada["publicacion"], clave, entrada["titulo"], f"votaciones {len(registradas)}, nominales {nominales}"


def reforma(clave):
    entrada, datos = reformas.reforma(clave), reformas.tramite(clave)
    acto = compilacion.actos()[clave]
    yield entrada["titulo"]
    yield f'Publicación · {entrada["publicacion"]} · {compilacion.fuente_del_acto(clave, CONSTITUCION)}'
    if "vigencia" in acto:
        yield f'Vigencia · {acto["vigencia"]["desde"]} · «{acto["vigencia"]["clausula"]}» · {acto["vigencia"]["fuente"]}'
    yield from alcance(clave, entrada, datos)

    yield f'\nProyectos del período {datos["periodo"]} · {", ".join(datos["proyectos"])} · {datos["fuente_proyectos"]}'
    for votacion in datos["votaciones"]:
        yield from informe_de_votacion(votacion)
    if "referendo" in datos:
        yield from referendo(datos["referendo"])
    for brecha in datos.get("brechas", ()):
        yield f"Brecha · {brecha}"


def alcance(clave, entrada, datos):
    oficiales = reformas.publicadas(clave)
    if oficiales:
        yield "\nArtículos afectados según la publicación"
        for accion, articulos in oficiales.items():
            yield f'  {accion}: {", ".join(articulos)}'
        yield f'{datos["publicacion_oficial"]["alcance"]} {datos["publicacion_oficial"]["fuente"]}'

    yield "\nUnidades del corpus con texto de esta reforma"
    for unidad, version in constitucion.unidades_del_acto(clave):
        yield f'  {unidad} · {version.get("estado", "modificado")} · {version["desde"]}'
    if entrada["articulos"]:
        yield f'Artículos que menciona el apéndice · {", ".join(entrada["articulos"])} · {entrada["fuente"]}'
    if "nota" in entrada:
        yield entrada["nota"]


def referendo(datos):
    yield f'\n{datos["fecha"]} · Referéndum, pregunta {datos["pregunta"]} · {datos["resultado"]}'
    yield f'  sí {datos["si"]}, no {datos["no"]}'
    yield f'  {datos["fuente"]}'


def cuentas(recuento):
    return ", ".join(
        f"{campo.replace('_', ' ')} {total}"
        for campo, total in recuento.items()
        if campo not in ("alcance", "fuente", "rige")
    )


def informe_de_votacion(clave):
    registro = votaciones.votacion(clave)
    yield f'\n{registro["fecha"]} · {registro["organo"]} · {registro["etapa"]} · {registro["resultado"]}'
    yield registro["texto"]
    yield registro["fuente"]
    for recuento in registro.get("recuentos", ()):
        rige = " · rige sobre la lista incompleta" if recuento.get("rige") else ""
        yield f'  {recuento["alcance"]} · {cuentas(recuento)}{rige}'
        yield f'  {recuento["fuente"]}'

    if "nominal" in registro:
        yield from registro_nominal(clave, registro["nominal"])
    if "constancias" in registro:
        yield from constancias(registro["constancias"])
    if "brecha" in registro:
        yield f'  Brecha · {registro["brecha"]}'


def registro_nominal(clave, nominal):
    yield f'  Registro nominal transcrito · votaciones/{clave}.csv · {cuentas(nominal["recuento"])}'
    yield f'  Registro nominal en PDF · {nominal["fuente"]}'
    for campo in ("diferencia", "nota"):
        if campo in nominal:
            yield f"  {campo.capitalize()} · {nominal[campo]}"


def constancias(datos):
    for sentido in votaciones.SENTIDOS:
        if sentido in datos:
            yield f'  Constancias {votaciones.ROTULOS[sentido]} · {", ".join(datos[sentido])}'
    yield f'  {datos["fuente"]}'


def lista_de_votaciones():
    for clave, registro in votaciones.catalogo().items():
        lista = "lista nominal" if "nominal" in registro else "sin lista nominal"
        yield clave, registro["fecha"], registro["organo"], registro["etapa"], registro["resultado"], lista


def votos_de(congresista):
    for clave, registro, nombre, voto, origen in votaciones.votos_de(congresista):
        yield clave, registro["fecha"], registro["etapa"], nombre, voto, origen
    for ley, paso, nombre, voto in hojas.votos_de(congresista):
        yield ley, paso["fecha"], paso["estado"], nombre, voto, "hoja de votación"


def votacion(clave):
    yield from informe_de_votacion(clave)
    if "nominal" in votaciones.votacion(clave):
        yield ""
        for nombre, voto in votaciones.lista(clave):
            yield f"{nombre}\t{voto}"


def lista_de_proyectos(consulta, estado, clase, periodo):
    for clave, camara, fila in proyectos.buscar(consulta, estado, clase, periodo):
        presentacion = fila["presentacion"] or fila["fecha_impresa"]
        url = proyectos.enlace_de_fila(clave, camara, fila)
        yield fila["proyecto"], presentacion, fila["estado"], fila["titulo"], url, fila.get("autores", "")


def lista_de_fichas():
    for clave, ficha in proyectos.fichas().items():
        yield clave, ficha["resultado_fecha"], ficha["resultado"], ficha["titulo"]


def proyecto(clave):
    ficha = proyectos.ficha(clave)
    yield ficha["titulo"]
    yield f'Presentación · {ficha["presentacion"] or "sin fecha localizada"}'
    yield f'Resultado · {ficha["resultado_fecha"] or "sin fecha localizada"} · {ficha["resultado"]}'
    yield ficha["fuente"]
    for votacion in ficha.get("votaciones", ()):
        yield from informe_de_votacion(votacion)
    for brecha in ficha.get("brechas", ()):
        yield f"Brecha · {brecha}"


def expediente(ley):
    registro = expedientes.expediente(ley)

    if "proyecto" in registro:
        yield f'{ley} · proyecto {registro["proyecto"]} · {expedientes.enlace(ley)}'
        if registro["acumulados"]:
            yield f'Proyectos acumulados · {", ".join(registro["acumulados"])}'
        if revision := registro.get("revision"):
            camara = proyectos.CAMARAS[proyectos.camara_de(revision)]
            yield f"Revisión · {camara} · {revision} · {proyectos.enlace(proyectos.periodo_de(revision), revision)}"
    else:
        yield f"{ley} · sin proyecto identificado"
        yield f'Brecha · {registro["brecha"]["detalle"]}'
        for fuente in registro["brecha"]["fuentes"]:
            yield f"Fuente · {fuente}"

    for norma, unidades in expedientes.unidades(ley):
        yield f'{norma} · {", ".join(unidades)}'
    for _, detalle, resolucion, *_ in lista_de_discrepancias(ley):
        yield f"Discrepancia · {detalle} {resolucion}"
    yield ""
    for paso in registro["seguimientos"]:
        campos = [paso["fecha"], paso["estado"], paso["detalle"]]
        if "camara" in paso:
            campos.insert(1, proyectos.CAMARAS[paso["camara"]])
        if "fuente" in paso:
            campos.append(paso["fuente"])
        if hojas.tiene_lista(paso):
            campos.append(f"votaciones/leyes/{hojas.ruta(paso).name}")
        if "sin_lista" in paso:
            campos.append(f'Sin lista de nombres: {paso["sin_lista"]}')
        yield "\t".join(campos)


def lista_de_discrepancias(unidad):
    for entrada in cotejo.registro():
        if unidad in (None, entrada["unidad"]):
            yield entrada["unidad"], entrada["detalle"], entrada["resolucion"], *entrada.get("fuentes", ())
