from functools import cache

from leyes import enmiendas, fuentes, gramatica, notas_al_pie, spij
from leyes.corpus import exigir_https, leer_json, leer_lista, registros

CONSTITUCION = "constitucion-1993"
ROTULOS = {
    "titulo": "Título",
    "capitulo": "Capítulo",
    "subcapitulo": "Subcapítulo",
    "seccion": "Sección",
    "libro": "Libro",
}


def instrumentos():
    return leer_json("catalogo/instrumentos.json")


def instrumento(clave):
    if clave not in instrumentos():
        raise ValueError(f"norma fuera de la cobertura: {clave}")
    return instrumentos()[clave]


def actos():
    return leer_json("catalogo/actos.json")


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


def corregir_lectura(renglones, correcciones):
    for correccion in correcciones:
        exigir_https(correccion["fuente"])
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


def renglones(registro, textos=None):
    leidos = []
    for parte in registro["capturas"]:
        propios = fuentes.lineas(parte["id"], (textos or {}).get(parte["id"]))
        fin = ubicar(propios, parte["fin"], parte.get("ocurrencia_fin", 1)) if "fin" in parte else len(propios)
        inicio = ubicar(propios, parte["inicio"], parte["ocurrencia"])
        acotados = propios[inicio:fin]
        # Otra norma puede leer de la misma captura un tramo distinto, con sus propias correcciones.
        ajenas = {linea for linea, _ in propios[:inicio] + propios[fin:]}
        correcciones = leer_lista(f"catalogo/correcciones/{parte['id']}.json")
        corregir_lectura(acotados, [c for c in correcciones if c.get("linea") not in ajenas])
        leidos += reemplazar_referencias(acotados, parte.get("sustituciones", ()))
    for inserto in registro.get("insertos", ()):
        posicion = ubicar(leidos, inserto["antes_de"], 1)
        ajenos = fuentes.lineas(inserto["id"])
        leidos[posicion:posicion] = ajenos[ubicar(ajenos, inserto["inicio"], 1):ubicar(ajenos, inserto["fin"], 1)]
    return leidos


def quitar_punto_a_titulos(lineas, excepciones):
    """Unas capturas cierran con punto el título impreso sobre su artículo, y así parece el final del artículo anterior."""
    lineas = [(numero, texto) for numero, texto in lineas if gramatica.compactar(texto)]
    if ajenas := set(excepciones) - {numero for numero, _ in lineas}:
        raise ValueError(f"excepciones de títulos que la captura no contiene: {sorted(ajenas)}")

    for (numero, texto), (_, siguiente) in zip(lineas, [*lineas[1:], ("", "")]):
        titulo = gramatica.compactar(texto).removesuffix(".").rstrip()
        encabeza = gramatica.ARTICULO.match(siguiente) or gramatica.DISPOSICION.match(siguiente)
        es_titulo = encabeza and numero not in excepciones and gramatica.es_rotulo(titulo)
        yield numero, titulo if es_titulo else texto


def resoluciones(clave):
    return leer_lista(f"revision/{clave}.json")


def revisar_decisiones():
    """Un archivo con el nombre equivocado no se leería, y sus decisiones faltarían sin aviso."""
    capturas = {parte["id"] for registro in instrumentos().values() for parte in registro["capturas"]}
    duenos = {"catalogo/correcciones": capturas, "catalogo/contrastes": instrumentos().keys(), "revision": instrumentos().keys()}

    archivos = 0
    for directorio, claves in duenos.items():
        decididas = registros(directorio).keys()
        if ajenas := decididas - claves:
            raise ValueError(f"decisiones sin su norma o su captura en {directorio}: {sorted(ajenas)}")
        archivos += len(decididas)
    return archivos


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
            primero >= ultimo or not nivel or not nota or "incorporad" not in nota[2].lower()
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
    for comienzo in registro.get("comienzos", ()):
        if "parrafo" not in comienzo:
            continue
        for unidad in comienzo["unidades"]:
            hallados = [
                parrafo for parrafo in unidades[unidad].parrafos
                if parrafo.desde == registro["desde"] and parrafo.texto.startswith(comienzo["parrafo"])
            ]
            if len(hallados) != 1:
                raise ValueError(f"la fecha de inicio no señala un único párrafo: {unidad}, {comienzo['parrafo']}")
            hallados[0].desde = comienzo["desde"]


def leer(clave, textos=None):
    return componer(clave, instrumento(clave), textos)


def componer(clave, registro, textos=None):
    lineas = renglones(registro, textos)
    if registro.get("notas_al_pie"):
        lineas = list(notas_al_pie.separar(lineas, registro["desde"], vigencias()))
    if "titulos_con_punto" in registro:
        lineas = list(quitar_punto_a_titulos(lineas, registro["titulos_con_punto"]["salvo"]))
    lector = spij.Lector(
        registro["desde"], registro.get("acto_base", clave), vigencias(),
        registro.get("secciones", ()), resoluciones(clave), edicion=registro.get("edicion", False), actos=actos(),
        incorporaciones=dict(incorporaciones(registro, lineas)), comienzos=comienzos(registro),
        repetidos=registro.get("numeros_repetidos", ()), cuadros=registro.get("cuadros", ()), citados=registro.get("citados", ()),
        sin_punto_final=registro.get("sin_punto_final", ()),
    )
    norma = lector.leer(lineas)
    fechar_parrafos(norma, registro)
    if "enmiendas" in registro:
        enmiendas.aplicar(norma, leer_json(registro["enmiendas"]), actos())
    return norma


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
    if unidad.clase == "articulo" and unidad.seccion is None:
        return unidad.encabezado
    if unidad.clase == "nivel":
        return ", ".join(f"{ROTULOS[clase]} {numero.upper()}" for clase, numero in unidad.ruta)
    if unidad.clase == "seccion":
        return {"PREAMBULO": "Preámbulo", "DECLARACION": "Declaración"}.get(unidad.encabezado, unidad.encabezado)
    seccion = unidad.seccion.replace("-", " ")
    rotulo = "Disposiciones" if seccion.partition(" ")[0].endswith("s") else "Disposición"
    return f"{rotulo} {seccion}. {unidad.encabezado.strip(' .-').capitalize()}"


def evidencia(norma, unidad, version):
    cambios = [
        cambio.linea
        for cambio in norma.cambios
        if cambio.unidad in {unidad.id, "bloque"} and cambio.acto.id in version["actos"]
    ]
    textos = [
        parrafo.linea
        for parrafo in unidad.parrafos
        if parrafo.desde == version["desde"] and parrafo.acto in version["actos"] and not parrafo.es_sumilla
    ]
    halladas = list(dict.fromkeys(cambios + textos[:1]))
    if not halladas:
        raise ValueError(f"versión sin evidencia: {unidad.id} desde {version['desde']}")
    return halladas
