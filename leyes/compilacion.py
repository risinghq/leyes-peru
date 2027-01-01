import re
from functools import cache, reduce
from itertools import pairwise

from leyes import carpeta, enmiendas, fuentes, gramatica, notas_al_pie, procedencias, spij, tablas, titulos
from leyes.corpus import exigir_https, registros

CONSTITUCION = "constitucion-1993"
ROTULOS = {
    "titulo": "Título",
    "capitulo": "Capítulo",
    "subcapitulo": "Subcapítulo",
    "seccion": "Sección",
    "libro": "Libro",
}
SEPARADORES = {":": ": ", "=": " = "}
ENTRE_CELDAS, ENTRE_RENGLONES = 4, (5, 17)
"""Líneas que avanza la captura del SPIJ de una celda a otra, y dentro de una celda de un renglón al siguiente."""
APARTE = re.compile(r"\(\*\)|[“\"]?\w{1,2}\)")
"""Lo que empieza párrafo aunque siga a una definición: una anotación o el inciso siguiente."""
CELDAS_SANGRADAS = re.compile(r"\s*(?P<termino>\S.*?)\s{2,}(?P<definicion>\S.*)")


def instrumentos():
    return carpeta.fichas()


def instrumento(clave):
    if clave not in instrumentos():
        raise ValueError(f"norma fuera de la cobertura: {clave}")
    return instrumentos()[clave]


def actos():
    return registros("catalogo/actos")


def actos_para(norma):
    """Los actos, sin las cláusulas de vigencia que nombran unidades de otra norma."""
    propios = dict(actos())
    for clave, acto in propios.items():
        vigencia = acto.get("vigencia", {})
        if any("norma" in clausula for clausula in vigencia.get("aparte", ())):
            aparte = [clausula for clausula in vigencia["aparte"] if clausula.get("norma", norma) == norma]
            propios[clave] = acto | {"vigencia": vigencia | {"aparte": aparte}}
    return propios


def procedencia(clave, norma, evidencia):
    captura = fuentes.fuente(evidencia[0].partition(":")[0])
    if not captura["oficial"]:
        return {"fuente": captura["url"], "oficial": False}
    return {"fuente": fuente_del_acto(clave, norma)}


def fuente_del_acto(clave, norma):
    acto = actos().get(clave)
    if acto is None:
        return fuentes.fuente(instrumento(norma)["capturas"][0]["id"])["url"]
    return acto.get("fuente") or fuentes.fuente(acto["captura"])["url"]


def vigencias():
    return {
        clave: vigencia["desde"]
        for clave, acto in actos().items()
        if (vigencia := acto.get("vigencia")) and "unidades" not in vigencia
    }


def ubicar(renglones, texto, ocurrencia):
    posiciones = [i for i, (_, renglon) in enumerate(renglones) if " ".join(renglon.split()).startswith(texto)]
    exactas = [i for i in posiciones if renglones[i][1].rstrip() == texto] or posiciones
    if len(exactas) < ocurrencia:
        raise ValueError(f"la captura no contiene la línea inicial: {texto}")
    return exactas[ocurrencia - 1]


def corregir_fragmento(renglones, correccion):
    """Cambia unas palabras de una línea, que debe tenerlas una sola vez."""
    linea, erratas = correccion["linea"], correccion["dice"]
    posiciones = [i for i, (numero, renglon) in enumerate(renglones) if numero == linea and erratas in gramatica.compactar(renglon)]
    veces = sum(gramatica.compactar(renglones[posicion][1]).count(erratas) for posicion in posiciones)
    if veces != 1:
        raise ValueError(f"la línea {linea} debe decir una sola vez «{erratas}» y lo dice {veces}")
    posicion = posiciones[0]
    lectura = gramatica.compactar(renglones[posicion][1]).replace(erratas, correccion["leer"])
    renglones[posicion:posicion + 1] = [(linea, parte) for parte in lectura.split("\n")]


def correcciones_de_la_parte(acotados, captura, registro, correcciones):
    """Las correcciones de una captura; si la ficha la lee en varias partes, solo las que caen en esta."""
    propias = [c for c in correcciones if carpeta.captura_de(c) == captura]
    if sum(parte["id"] == captura for parte in registro["capturas"]) == 1:
        return propias
    lineas = {linea for linea, _ in acotados}
    return [c for c in propias if c.get("linea") in lineas]


def exigir_aplicadas(clave, correcciones, aplicadas):
    """Una corrección cuya línea no cae en ninguna parte leída no corregiría nada."""
    if perdidas := [c.get("linea", c["leer"]) for c in correcciones if c not in aplicadas]:
        raise ValueError(f"correcciones de {clave} fuera del texto que lee la ficha: {perdidas}")


def corregir_lectura(renglones, correcciones):
    for correccion in correcciones:
        exigir_https(correccion["fuente"])
        if "dice" in correccion:
            corregir_fragmento(renglones, correccion)
            continue
        esperado = correccion["empieza"]
        posiciones = [
            i for i, (linea, renglon) in enumerate(renglones)
            if correccion.get("linea", linea) == linea and gramatica.compactar(renglon).startswith(esperado)
        ]
        if len(posiciones) != correccion.get("apariciones", 1):
            raise ValueError(f"cambió el número de líneas de la corrección para {esperado}: {len(posiciones)}")

        for posicion in reversed(posiciones):
            numero, renglon = renglones[posicion]
            cuerpo = gramatica.compactar(renglon)
            resto = "" if correccion.get("linea_completa") else cuerpo[len(esperado):]
            lectura = correccion["leer"] + resto
            ultima = [linea for linea, _ in renglones].index(correccion.get("hasta", numero), posicion)
            renglones[posicion:ultima + 1] = [(numero, parte) for parte in lectura.split("\n")]


def reemplazar_referencias(renglones, sustituciones):
    for sustitucion in sustituciones:
        exigir_https(sustitucion["fuente"])
        referencia = sustitucion["referencia"]
        apariciones = sum(renglon.count(referencia) for _, renglon in renglones)
        if apariciones != sustitucion["apariciones"]:
            raise ValueError(f"cambió el número de apariciones de {referencia}: {apariciones}")
        renglones = [(numero, renglon.replace(referencia, sustitucion["leer"])) for numero, renglon in renglones]
    return renglones


def renglones(clave, registro, textos=None):
    correcciones = carpeta.lista(clave, "correcciones")
    leidos, aplicadas = [], []
    for parte in registro["capturas"]:
        propios = fuentes.lineas(parte["id"], (textos or {}).get(parte["id"]))
        fin = ubicar(propios, parte["fin"], parte.get("ocurrencia_fin", 1)) if "fin" in parte else len(propios)
        inicio = ubicar(propios, parte["inicio"], parte["ocurrencia"])
        acotados = propios[inicio:fin]
        impresos = parte.get("anexos", ())
        for anexo, (desde, hasta) in zip(impresos, tramos_de_anexos(propios, fin, impresos)):
            acotados += unir_sangrados(propios[desde:hasta], anexo["sangria"]) if "sangria" in anexo else propios[desde:hasta]
        if glosario := parte.get("glosario"):
            desde, hasta = (ubicar(acotados, glosario[borde], 1) for borde in ("inicio", "fin"))
            acotados[desde:hasta] = unir_sangrados(acotados[desde:hasta], glosario["sangria"])
        de_la_parte = correcciones_de_la_parte(acotados, parte["id"], registro, correcciones)
        corregir_lectura(acotados, de_la_parte)
        aplicadas += de_la_parte
        leidos += reemplazar_referencias(unir_definiciones(acotados), parte.get("sustituciones", ()))
    exigir_aplicadas(clave, correcciones, aplicadas)
    for inserto in registro.get("insertos", ()):
        posicion = ubicar(leidos, inserto["antes_de"], inserto.get("ocurrencia", 1))
        ajenos = fuentes.lineas(inserto["id"])
        leidos[posicion:posicion] = ajenos[ubicar(ajenos, inserto["inicio"], 1):ubicar(ajenos, inserto["fin"], 1)]
    return leidos


def tramos_de_anexos(propios, cierre, anexos):
    """Dónde empieza y termina cada anexo. Siguen al cierre de la ley, en el orden de la ficha.

    Sin una línea de fin propia, un anexo termina donde empieza el siguiente.
    """
    finales = [anexo["inicio"] for anexo in anexos[1:]] + [None]
    for anexo, siguiente in zip(anexos, finales):
        desde = cierre + ubicar(propios[cierre:], anexo["inicio"], 1)
        fin = anexo.get("fin", siguiente)
        cierre = desde + 1 + ubicar(propios[desde + 1:], fin, 1) if fin else len(propios)
        yield desde, cierre


def pegar(previo, renglon):
    """Une dos renglones. El guion que cortaba una palabra se va; el de una cifra o una sigla, como «054-99-EF», se queda."""
    previo, renglon = previo.rstrip(), renglon.lstrip()
    if not previo.endswith("-"):
        return f"{previo} {renglon}"
    return previo[:-1] + renglon if previo[-2:-1].isalpha() and renglon[:1].islower() else previo + renglon


def unir_sangrados(lineas, sangria):
    """Une a su párrafo las líneas de un glosario en dos columnas: la definición sigue bajo sí misma, a esa sangría.

    Un término largo también sigue bajo sí mismo, en el mismo renglón que su definición y antes de esa sangría.
    """
    unidas, escrita = [], None
    for numero, texto in lineas:
        celdas = CELDAS_SANGRADAS.fullmatch(texto)
        sigue_el_termino = (
            celdas and escrita is not None and celdas.start("definicion") >= sangria
            and ":" in unidas[escrita][1] and ":" not in celdas["termino"] and not celdas["definicion"].startswith(":")
        )
        if escrita is not None and texto.strip() and len(texto) - len(texto.lstrip()) >= sangria:
            unidas[escrita] = unidas[escrita][0], pegar(unidas[escrita][1], texto)
        elif sigue_el_termino:
            linea, previo = unidas[escrita]
            termino, _, definicion = previo.partition(":")
            unidas[escrita] = linea, f"{pegar(termino, celdas['termino'])} : {pegar(definicion.lstrip(), celdas['definicion'])}"
        else:
            unidas.append((numero, texto))
            if texto.strip():
                escrita = len(unidas) - 1
    return unidas


def unir_definiciones(lineas):
    """Une en un párrafo cada fila de un glosario que el SPIJ imprime celda por celda: «ANP», «:» y la definición.

    La captura avanza ENTRE_CELDAS líneas de una celda a la siguiente. La fila empieza en su primera celda, que puede
    ser un numeral, y la definición sigue a ENTRE_RENGLONES, salvo que empiece ahí otra fila.
    """
    escritas = [(posicion, texto.strip()) for posicion, (_, texto) in enumerate(lineas) if texto.strip()]
    lugares = [int(lineas[posicion][0].rsplit(":", 1)[1]) for posicion, _ in escritas]
    avances = [siguiente - anterior for anterior, siguiente in pairwise(lugares)] + [0]

    unidas = list(lineas)
    siguiente_fila = 0
    for i in range(1, len(escritas) - 1):
        separador = SEPARADORES.get(escritas[i][1])
        if separador is None or avances[i - 1:i + 1] != [ENTRE_CELDAS, ENTRE_CELDAS]:
            continue

        inicio, fin = i - 1, i + 1
        while inicio > siguiente_fila and avances[inicio - 1] == ENTRE_CELDAS:
            inicio -= 1
        while avances[fin] in ENTRE_RENGLONES and avances[fin + 1] != ENTRE_CELDAS and not APARTE.match(escritas[fin + 1][1]):
            fin += 1
        siguiente_fila = fin + 1

        termino = " ".join(texto for _, texto in escritas[inicio:i])
        definicion = reduce(pegar, (texto for _, texto in escritas[i + 1:fin + 1]))
        for posicion, _ in escritas[inicio:fin + 1]:
            unidas[posicion] = lineas[posicion][0], ""
        primera = escritas[inicio][0]
        unidas[primera] = lineas[primera][0], f"{termino}{separador}{definicion}"
    return unidas


def anexos(registro, textos=None):
    """El identificador de cada anexo, por la línea de su encabezado."""
    identificados = {}
    for parte in registro["capturas"]:
        if "anexos" not in parte:
            continue
        propios = fuentes.lineas(parte["id"], (textos or {}).get(parte["id"]))
        cierre = ubicar(propios, parte["fin"], parte.get("ocurrencia_fin", 1))
        for anexo, (desde, _) in zip(parte["anexos"], tramos_de_anexos(propios, cierre, parte["anexos"])):
            identificados[propios[desde][0]] = anexo["unidad"]
    return identificados


def incorporaciones(registro, lineas):
    bloques = registro.get("incorporaciones", {})
    if not bloques:
        return

    por_linea = {
        linea: (posicion, gramatica.compactar(texto))
        for posicion, (linea, texto) in enumerate(lineas)
    }
    for inicio, bloque in bloques.items():
        fin, clave = bloque["anotacion"], bloque["acto"]
        primero, encabezado = por_linea[inicio]
        ultimo, renglon = por_linea[fin]
        nivel = gramatica.NIVEL.match(encabezado) or gramatica.NIVEL_SUELTO.match(encabezado)
        nota = gramatica.ANOTACION.match(renglon)
        acto = gramatica.leer_acto(nota[2], vigencias()) if nota else None

        if (
            primero >= ultimo or not nivel or not nota or not re.search("incorporad|adicionad|incluid", nota[2].lower())
            or not acto or acto.id != clave or not acto.fechado
            or actos()[clave]["publicacion"] != acto.publicacion.isoformat()
        ):
            raise ValueError(f"incorporación sin encabezado o anotación verificados: {inicio}, {fin}")
        exigir_https(actos()[clave]["fuente"])
        yield inicio, spij.Incorporacion(fin, acto)


def desplegar(unidades):
    """Un tramo como `143..311` nombra todos los artículos entre esos dos números."""
    for unidad in unidades:
        primero, tramo, ultimo = unidad.partition("..")
        if not tramo:
            yield unidad
            continue
        if int(primero) >= int(ultimo):
            raise ValueError(f"tramo de artículos al revés: {unidad}")
        yield from map(str, range(int(primero), int(ultimo) + 1))


def comienzos(registro):
    """Las unidades que la propia norma pone en vigor en una fecha distinta de la general."""
    inicios = {}
    for comienzo in registro.get("comienzos", ()):
        exigir_https(comienzo["fuente"])
        if "parrafo" in comienzo:
            continue
        for unidad in desplegar(comienzo["unidades"]):
            if unidad in inicios:
                raise ValueError(f"unidad con dos fechas de inicio: {unidad}")
            inicios[unidad] = comienzo["desde"]
    return inicios


def fechar_parrafos(norma, registro):
    """La cláusula de vigencia puede retrasar un solo párrafo de un artículo que ya rige."""
    unidades = {unidad.id: unidad for unidad in norma.unidades}
    inicios = comienzos(registro)
    for comienzo in registro.get("comienzos", ()):
        if "parrafo" not in comienzo:
            continue
        for unidad in comienzo["unidades"]:
            hallados = [
                parrafo for parrafo in unidades[unidad].parrafos
                if parrafo.desde == inicios.get(unidad, registro["desde"]) and parrafo.texto.startswith(comienzo["parrafo"])
            ]
            if len(hallados) != 1:
                raise ValueError(f"la fecha de inicio no señala un único párrafo: {unidad}, {comienzo['parrafo']}")
            hallados[0].desde = comienzo["desde"]


def leer(clave, textos=None):
    return componer(clave, instrumento(clave), textos)


def componer(clave, registro, textos=None):
    lineas = renglones(clave, registro, textos)
    if registro.get("notas_al_pie"):
        lineas = list(notas_al_pie.separar(lineas, registro["desde"], vigencias()))
    if registro.get("procedencias"):
        lineas = procedencias.quitar(lineas)
    lineas = titulos.quitar_puntos(lineas, registro)
    lector = spij.Lector(
        registro["desde"], registro.get("acto_base", clave), vigencias(),
        registro.get("secciones", ()), carpeta.lista(clave, "resoluciones"), edicion=registro.get("edicion", False), actos=actos_para(clave),
        incorporaciones=dict(incorporaciones(registro, lineas)), comienzos=comienzos(registro),
        repetidos=registro.get("numeros_repetidos", ()), cuadros=registro.get("cuadros", ()), citados=registro.get("citados", ()),
        sin_punto_final=registro.get("sin_punto_final", ()), rotulos=registro.get("rotulos", ()), anexos=anexos(registro, textos),
    )
    norma = lector.leer(lineas)
    fechar_parrafos(norma, registro)
    enmiendas.aplicar(norma, carpeta.lista(clave, "enmiendas"), actos())
    if declaradas := carpeta.leer(clave, "tablas"):
        agregar_tablas(norma, clave, registro, declaradas, textos)
    return norma


def agregar_tablas(norma, clave, registro, declaradas, textos):
    captura = fuentes.lineas(declaradas["captura"], (textos or {}).get(declaradas["captura"]))
    corregir_lectura(captura, declaradas["correcciones"])
    base = gramatica.Acto(registro.get("acto_base", clave), None, registro["desde"])
    tablas.agregar(norma, declaradas, actos(), base, captura)


@cache
def lectura(clave):
    return leer(clave)


def version_en(versiones, dia):
    return next((version for version in reversed(versiones) if version["desde"] <= dia), None)


def aviso_de_vigencia(versiones, dia):
    for version in versiones:
        for clave in version["actos"]:
            for vigencia in clausulas_de_vigencia(clave):
                if vigencia["no_antes"] <= dia < vigencia["desde"] == version["desde"]:
                    return (
                        f"{clave} se publicó antes de esta fecha y rige desde {vigencia['desde']}: "
                        f"«{vigencia['clausula']}». Se muestra el último texto en vigor."
                    )
    return None


def clausulas_de_vigencia(clave):
    """La cláusula general de un acto y las que fijan otra fecha para algunas de sus unidades."""
    vigencia = actos().get(clave, {}).get("vigencia")
    return (vigencia, *vigencia.get("aparte", ())) if vigencia else ()


def avisos_territoriales(claves, identificador):
    """Los actos cuya fecha para la unidad vale solo en una parte del territorio."""
    for clave in claves:
        for vigencia in clausulas_de_vigencia(clave):
            rige_la_unidad = "unidades" not in vigencia or identificador in vigencia["unidades"]
            if "territorio" in vigencia and rige_la_unidad:
                yield (
                    f"{clave} rige desde {vigencia['desde']} solo en {vigencia['territorio']}. "
                    f"{vigencia['resto']} Fuente: {vigencia['fuente']}"
                )


def titulo(unidad):
    if unidad.clase == "articulo" and unidad.id.startswith("TP-"):
        return f"{unidad.encabezado} del Título Preliminar"
    if unidad.clase == "anexo" or unidad.clase == "articulo" and unidad.seccion is None:
        return unidad.encabezado
    if unidad.clase == "nivel":
        return ", ".join(f"{ROTULOS[clase]} {numero.upper()}" for clase, numero in unidad.ruta)
    if unidad.clase == "seccion":
        return {"PREAMBULO": "Preámbulo", "DECLARACION": "Declaración"}.get(unidad.encabezado, unidad.encabezado)
    seccion = unidad.seccion.replace("-", " ")
    rotulo = "Disposiciones" if seccion.partition(" ")[0].endswith("s") else "Disposición"
    ordinal = unidad.encabezado.strip(" .-").capitalize()
    return f"{rotulo} {seccion}. {ordinal}" if ordinal else f"{rotulo} {seccion}"


def evidencia(norma, unidad, version):
    del_acto = [
        cambio for cambio in norma.cambios
        if cambio.unidad in {unidad.id, "bloque"} and cambio.acto.id in version["actos"]
    ]
    # Un acto puede cambiar la misma unidad en dos fechas: cada versión cita solo lo suyo.
    cambios = [cambio.linea for cambio in del_acto if cambio.acto.desde == version["desde"]] or [cambio.linea for cambio in del_acto]
    textos = [
        parrafo.linea
        for parrafo in unidad.parrafos
        if parrafo.desde == version["desde"] and parrafo.acto in version["actos"] and not parrafo.es_sumilla
    ]
    halladas = list(dict.fromkeys(cambios + textos[:1]))
    if not halladas:
        raise ValueError(f"versión sin evidencia: {unidad.id} desde {version['desde']}")
    return halladas
