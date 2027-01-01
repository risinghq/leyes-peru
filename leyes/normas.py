import re
from collections import Counter

from leyes import calendario, compilacion, contraste, fuentes, gramatica, publicaciones, spij, suspensiones, ultractividad
from leyes.compilacion import CONSTITUCION

ESTADOS_DE_REVISION = (spij.POR_REVISAR, spij.SIN_FECHA, spij.POR_REGLAMENTAR, spij.SIN_EFECTO)
CAMPOS_DE_REVISION = ("unidad", "estado", "linea", "motivo", "anotacion")


def codigos():
    return [clave for clave in compilacion.instrumentos() if clave != CONSTITUCION]


def unidades(clave):
    return {unidad.id: unidad for unidad in compilacion.lectura(clave).unidades}


def unidad(clave, identificador):
    halladas = unidades(clave)
    if identificador not in halladas:
        raise ValueError(f"artículo fuera de la cobertura de {clave}: {identificador}")
    return halladas[identificador]


def historia(clave, identificador):
    norma, hallada = compilacion.lectura(clave), unidad(clave, identificador)
    entradas = []
    for posicion, version in enumerate(spij.versiones(hallada)):
        entrada = {"desde": version["desde"], "actos": version["actos"], "sumilla": version["sumilla"], "texto": version["texto"]}
        if not version["texto"]:
            entrada["estado"] = "derogado"
        elif posicion == 0 and not hallada.incorporacion_pendiente and version["desde"] > compilacion.instrumento(clave)["desde"]:
            entrada["estado"] = "incorporado"
        evidencia = compilacion.evidencia(norma, hallada, version)
        entradas.append(entrada | compilacion.procedencia(version["actos"][-1], clave, evidencia) | {"evidencia": evidencia})
    registro = {"titulo": compilacion.titulo(hallada), "clase": hallada.clase, "versiones": entradas}
    if hallada.incorporacion_pendiente:
        registro["incorporacion_pendiente"] = hallada.incorporacion_pendiente
    return registro


def texto_de(registro, entrada):
    acto = entrada["actos"][-1]
    cese = "Declarado inconstitucional, sin efecto" if acto.startswith("expediente-") else "Derogado"
    cuerpo = entrada["texto"] or f'{cese} desde {entrada["desde"]} por [{acto}]({entrada["fuente"]}).'
    sumilla = f'*{entrada["sumilla"]}*\n\n' if entrada["sumilla"] else ""
    return f'# {registro["titulo"]}\n\n{sumilla}{cuerpo}\n'


def avisos(clave, identificador, dia):
    registro = compilacion.instrumento(clave)
    if registro["estado"] != "verificado":
        yield f'{registro["titulo"]}: texto {registro["estado"]}, no verificado contra cada publicación.'
    if "aviso" in registro:
        yield registro["aviso"]
    if "hasta" in registro and dia >= registro["hasta"]["desde"]:
        yield registro["hasta"]["nota"]
    elif "corte" in registro and dia > registro["corte"]:
        yield f'La captura llega al {registro["corte"]}. No recoge cambios posteriores.'
    yield from avisos_de_edicion_privada(clave)
    hallada = unidad(clave, identificador)
    yield from spij.lecturas_en(hallada, dia)
    yield from compilacion.avisos_territoriales(actos_en(hallada, dia), hallada.id)
    yield from suspensiones.avisos(clave, identificador, dia)
    yield from avisos_sin_publicacion(clave, hallada, dia)
    for pendiente in compilacion.lectura(clave).pendientes:
        if pendiente.unidad == identificador:
            yield f"Anotación {pendiente.estado} en {pendiente.linea}: {pendiente.motivo.rstrip('.')}. «{pendiente.anotacion}»"


def avisos_de_edicion_privada(clave):
    for captura in compilacion.instrumento(clave).get("contraste", {}).get("publicaciones", ()):
        if not fuentes.fuente(captura)["oficial"]:
            yield f"Texto contrastado con una edición privada, no con la publicación oficial: {fuentes.fuente(captura)['titulo']}."


def avisos_sin_publicacion(clave, unidad, dia):
    buscado = contraste.actos_sin_publicacion(clave)
    for acto in actos_en(unidad, dia):
        if acto in buscado:
            yield f"Texto según SPIJ, sin contrastar: no se halló la publicación de {acto}. {buscado[acto]}"


def actos_en(unidad, dia):
    """Los actos que dieron el texto vigente ese día, o el que dejó sin texto a la unidad."""
    aplicable = compilacion.version_en(spij.versiones(unidad), dia)
    propios = [parrafo.acto for parrafo in spij.parrafos_en(unidad, dia)]
    return sorted({*propios, *(aplicable["actos"] if aplicable else ())})


def cuenta_de_revision(clave):
    cuentas = Counter(pendiente.estado for pendiente in compilacion.lectura(clave).pendientes)
    return [cuentas[estado] for estado in ESTADOS_DE_REVISION]


def cola(clave):
    filas = ["\t".join(CAMPOS_DE_REVISION)]
    for pendiente in compilacion.lectura(clave).pendientes:
        campos = (getattr(pendiente, campo) for campo in CAMPOS_DE_REVISION)
        filas.append("\t".join(" ".join(campo.split()) for campo in campos))
    return "\n".join(filas) + "\n"


def derivados(clave):
    archivos = {f"revision/{clave}.tsv": cola(clave)}
    if contraste.tiene_referencia(clave):
        archivos[f"revision/{clave}-contraste.tsv"] = contraste.tabla(clave)
    return archivos


def sin_texto(unidad):
    """Un artículo que otra ley incorpora puede no tener texto todavía. Los demás siempre lo tienen."""
    return unidad.clase in ("articulo", "disposicion") and not unidad.parrafos and not unidad.incorporacion_pendiente


def nacio_con(unidad, clave):
    return bool(unidad.parrafos) and unidad.parrafos[0].acto == clave


def revisar_numeracion(clave, articulos):
    """La ley tiene los artículos del 1 a su cuenta, salvo los omitidos. Uno mayor es de la ley que ella cita."""
    registro = compilacion.instrumento(clave)
    numeros = [str(numero) for numero in range(1, registro["articulos"] + 1)]
    omitidos = set(compilacion.desplegar(registro.get("articulos_omitidos", ())))
    leidos = {unidad.id for unidad in articulos}

    if ausentes := [numero for numero in numeros if numero not in leidos | omitidos]:
        raise ValueError(f"artículos ausentes de {clave}: {ausentes[:5]}")
    if hallados := sorted(omitidos & leidos):
        raise ValueError(f"artículos de {clave} declarados como omitidos y leídos: {hallados[:5]}")
    propios = [unidad.id for unidad in articulos if unidad.id.isdigit() and nacio_con(unidad, clave)]
    if ajenos := [numero for numero in propios if numero not in numeros]:
        raise ValueError(f"artículos de {clave} mayores que su cuenta, quizá citados de otra ley: {ajenos[:5]}")


def ordinal_de_disposicion(unidad):
    return gramatica.numero_de_ordinal(unidad.id.removeprefix(unidad.seccion or ""))


def comparte_numero(unidad):
    """«Primera-A» y una disposición de número repetido siguen a otra del mismo número."""
    return unidad.id.endswith("-repetido") or re.search(r"-[a-h]$", unidad.id) is not None


def siguiente_ordinal(numero, omitidos):
    siguiente = numero + 1
    while siguiente in omitidos:
        siguiente += 1
    return siguiente


def revisar_disposiciones(clave, disposiciones):
    """En cada sección los ordinales suben de uno en uno. Un salto esconde una disposición, o la que lo da es de la ley que esta cita."""
    omitidas = compilacion.instrumento(clave).get("disposiciones_omitidas", {})
    previos = {}

    for unidad in filter(ordinal_de_disposicion, disposiciones):
        numero, previo = ordinal_de_disposicion(unidad), previos.get(unidad.seccion, 0)
        repite = numero == previo and comparte_numero(unidad)
        if not repite and numero != siguiente_ordinal(previo, omitidas.get(unidad.seccion, ())):
            raise ValueError(f"disposición de {clave} fuera de orden, quizá citada de otra ley: {unidad.id} ({unidad.linea})")
        previos[unidad.seccion] = numero


def revisar_actos_sin_publicacion(clave):
    dados = publicaciones.parrafos_por_acto(clave) if contraste.actos_sin_publicacion(clave) else {}
    for acto in contraste.actos_sin_publicacion(clave):
        if acto not in dados:
            raise ValueError(f"{clave} declara sin publicación un acto que no le dio texto: {acto}")
        if archivada := publicaciones.archivada(acto):
            raise ValueError(f"{clave} declara sin publicación un acto archivado: {acto} está en {archivada}")


def revisar_codigo(clave):
    registro = compilacion.instrumento(clave)
    articulos = [unidad for unidad in compilacion.lectura(clave).unidades if unidad.clase == "articulo"]
    revisar_numeracion(clave, articulos)
    revisar_disposiciones(clave, [unidad for unidad in compilacion.lectura(clave).unidades if unidad.clase == "disposicion"])
    if vacias := [unidad.id for unidad in compilacion.lectura(clave).unidades if sin_texto(unidad)]:
        raise ValueError(f"unidades de {clave} con título y sin texto, por un párrafo sin punto final: {vacias[:5]}")
    if registro["estado"] == "verificado" and compilacion.lectura(clave).por_revisar:
        raise ValueError(f"{clave} figura como verificado y conserva anotaciones sin resolver")
    if registro["estado"] == "verificado" and not contraste.tiene_referencia(clave):
        raise ValueError(f"{clave} figura como verificado y no tiene un texto de referencia")
    if registro["estado"] == "verificado" and contraste.por_decidir(clave):
        raise ValueError(f"{clave} figura como verificado y conserva diferencias por decidir")
    revisar_actos_sin_publicacion(clave)
    calendario.revisar(clave, {unidad.id for unidad in articulos})
    ultractividad.revisar(clave, lambda identificador: spij.versiones(unidad(clave, identificador)))
    suspensiones.revisar(clave, compilacion.lectura(clave).unidades)
