"""El Diario Oficial El Peruano: las ediciones de un día y el texto de cada acto.

Su propio buscador guarda el cuadernillo entero de casi todos los días desde mayo de 1997, con capa de texto.
El Congreso guarda el mismo cuadernillo, y sirve para los días que faltan en el buscador.
"""

import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from http.client import HTTPException
from statistics import median
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BUSCADOR = "https://busquedas.elperuano.pe"
CONGRESO = "https://www.leyes.congreso.gob.pe/Documentos"
CARPETAS_DEL_CONGRESO = ("2016_2021/Boletin_de_Normas_Legales", "2021_2026/Boletin_de_Normas_Legales")
EDICIONES = ("NL", "EX", "SE")
"""Normas legales, edición extraordinaria y separata. El buscador también guarda avisos judiciales y boletines."""
INTENTOS = 5
PAUSA = 2
UN_ANO = timedelta(days=366)
"""Segundos que se suman a la espera antes de cada nuevo intento."""
DATOS = re.compile(r'streamController\.enqueue\("((?:[^"\\]|\\.)*)"\)')

XHTML = "{http://www.w3.org/1999/xhtml}"
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
FIN_DE_CABECERA = 100
ALTO_DE_CABECERA = 15
FIN_DE_PORTADA = 300
ENTRE_BLOQUES = 40
MARGEN_DE_BLOQUE = 14
PAGINA_IMPRESA = re.compile(r"\b(\d{5,6})$")
ALCANCE_DEL_INDICE = 500
ENTRADAS_DE_UN_INDICE = 3

CLASES = {
    "ley": "LEY",
    "decreto-ley": "DECRETO LEY",
    "decreto-legislativo": "DECRETO LEGISLATIVO",
    "decreto-de-urgencia": "DECRETO DE URGENCIA",
    "decreto-supremo": "DECRETO SUPREMO",
    "resolucion-sbs": r"RESOLUCI[ÓO]N S\.?\s?B\.?\s?S\.?",
}
GRADO = "ºª°oÇ”’*"
"""Las formas en que sale la «°» de «N°». Las ediciones de 1998 traen una lectura óptica que la confunde con comillas."""
FE_DE_ERRATAS = "fe-de-erratas-"
RENGLONES_DE_UN_TITULO = 12
AVISO = re.compile(r"(?:^|\s)(\d{4,7}\s?-\s?\d{1,3})\W{0,2}$")
AVISO_ANTIGUO = re.compile(r"^\W{0,2}\d{4,6}\W{0,2}$")
"""Hasta 2006 el aviso lleva un número sin guion, que también puede ser una página del índice o una cifra de un cuadro.

Cada edición usa una sola de las dos formas: la que más se repite."""
TERMINA_EN_FECHA = re.compile(r"\bde$")
"""El año de una fecha que pasa de renglón también son cuatro cifras."""
AVISOS_POR_PROBAR = 3
"""Un anuncio a todo lo ancho puede partir un acto en dos, y entonces su final es un aviso posterior."""
FECHA_DE_CABECERA = re.compile(r"^Lima, (?:lunes|martes|miércoles|jueves|viernes|sábado|domingo) \d{1,2} de \w+ de \d{4}$", re.IGNORECASE)
FECHA_SIN_TITULO = re.compile(
    r"^(?:\d{5,6} )?(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo) \d{1,2} de \w+ de \d{4}(?: \d{5,6})?$", re.IGNORECASE
)
LIMA_Y_DIA = r"Lima, ?(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo) \d{1,2} de \w+\.? de \d{4}"
ROTULO = re.compile(rf"P[áa][gs]\. ?\d{{6}}|{LIMA_Y_DIA}", re.IGNORECASE)
FECHA_DE_PORTADA = re.compile(rf"^{LIMA_Y_DIA} AÑO [XVI]+", re.IGNORECASE)
FIRMA = re.compile(r"^[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ.\s-]{8,}$")
RENGLONES_DE_FIRMAS = 6


# El buscador


def bajar(direccion):
    """El buscador rechaza las ráfagas, corta algunas respuestas a la mitad y devuelve otras vacías."""
    for intento in range(INTENTOS):
        time.sleep(intento * PAUSA)
        try:
            with urlopen(direccion, timeout=120) as respuesta:
                if contenido := respuesta.read():
                    return contenido
        except (OSError, HTTPException):
            continue
    raise ValueError(f"no se pudo bajar {direccion}")


def resolver(datos, lugar, resueltos):
    """La página lleva sus datos en una sola lista, donde cada valor señala a otros por su lugar.

    Muchos valores se señalan más de una vez. `resueltos` guarda cada uno: copiarlos en cada uso agota la memoria."""
    if lugar < 0:
        return None
    if lugar not in resueltos:
        valor = datos[lugar]
        if isinstance(valor, dict):
            valor = {datos[int(clave[1:])]: resolver(datos, otro, resueltos) for clave, otro in valor.items()}
        elif isinstance(valor, list):
            valor = [resolver(datos, otro, resueltos) for otro in valor]
        resueltos[lugar] = valor
    return resueltos[lugar]


def leer_resultados(pagina):
    datos = json.loads(json.loads(f'"{DATOS.search(pagina)[1]}"'))
    return resolver(datos, 0, {})["loaderData"]["routes/_index"]["results"]["hits"]


def buscar(dia, hasta=None, **filtros):
    """Lo que el buscador guarda de un día, o de todos los que hay de `dia` a `hasta`."""
    consulta = urlencode({"start": 0, "fechaIni": dia, "fechaFin": hasta or dia} | filtros)
    return leer_resultados(bajar(f"{BUSCADOR}/?{consulta}").decode("utf-8"))


def numero(acto):
    """El número con que se busca un acto: `035-2010` para `decreto-de-urgencia-035-2010`."""
    rectificado = acto.removeprefix(FE_DE_ERRATAS)
    clase = next(clase for clase in CLASES if rectificado.startswith(f"{clase}-"))
    return rectificado.removeprefix(f"{clase}-")


def avisos(acto, fecha):
    """La dirección del PDF de cada aviso del día que nombra el acto, por su número: `2438846-1`.

    El cuadernillo no trae las separatas especiales. El aviso sí trae sus páginas."""
    hallados = buscar(fecha.replace("-", ""), query=numero(acto))
    return {hallado["op"]: BUSCADOR + hallado["urlPDF"] for hallado in hallados if hallado.get("op")}


def dias_del_acto(acto, hallados):
    """Los días de los avisos que son el acto y no solo lo nombran: `2020-06-18`."""
    clase = next(titulo for prefijo, titulo in CLASES.items() if acto.startswith(f"{prefijo}-"))
    dias = {
        hallado["fechaPublicacion"]
        for hallado in hallados
        if re.fullmatch(clase, hallado.get("tipoDispositivo") or "")
        and (hallado.get("numeroDispositivo") or "").upper().split()[-1:] == [numero(acto).upper()]
    }
    return sorted(f"{dia[:4]}-{dia[4:6]}-{dia[6:]}" for dia in dias)


def otros_dias(acto, fecha):
    """Cuándo salió un acto que no está en el día que da su captura: el SPIJ equivoca el mes o el año de algunos."""
    dia = date.fromisoformat(fecha)
    desde, hasta = (f"{dia + margen:%Y%m%d}" for margen in (-UN_ANO, UN_ANO))
    return dias_del_acto(acto, buscar(desde, hasta, query=numero(acto)))


def ediciones(fecha):
    """La dirección de cada cuadernillo de normas del día, por su código: `NL20121211`."""
    dia = fecha.replace("-", "")
    direcciones = [BUSCADOR + hallado["urlPDF"] for hallado in buscar(dia, ci="full")]
    por_codigo = {direccion.rsplit("/", 1)[1].removesuffix(".pdf").upper(): direccion for direccion in direcciones}
    halladas = {codigo: por_codigo[codigo] for codigo in sorted(por_codigo) if codigo.startswith(EDICIONES)}
    return halladas if any(codigo.startswith("NL") for codigo in halladas) else halladas | boletin_del_congreso(dia)


def boletin_del_congreso(dia):
    """El cuadernillo ordinario del día en el Congreso, que guarda algunos años en una carpeta aparte."""
    codigo = f"NL{dia}"
    for carpeta in CARPETAS_DEL_CONGRESO:
        for direccion in (f"{CONGRESO}/{carpeta}/{dia[:4]}/{codigo}.pdf", f"{CONGRESO}/{carpeta}/{codigo}.pdf"):
            if existe(direccion):
                return {codigo: direccion}
    return {}


def existe(direccion):
    try:
        with urlopen(Request(direccion, method="HEAD"), timeout=60) as respuesta:
            return respuesta.headers.get_content_type() == "application/pdf"
    except HTTPError as error:
        if error.code == 404:
            return False
        raise


# La página


def paginas(pdf):
    """El ancho de cada página y sus palabras: izquierda, arriba, derecha, abajo y texto."""
    xml = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    for pagina in ET.fromstring(CONTROL.sub("", xml)).iter(f"{XHTML}page"):
        palabras = [
            (*(float(palabra.get(lado)) for lado in ("xMin", "yMin", "xMax", "yMax")), palabra.text or "")
            for palabra in pagina.iter(f"{XHTML}word")
        ]
        yield float(pagina.get("width")), palabras


def altura(palabra):
    return (palabra[1] + palabra[3]) / 2


def renglones_con_altura(palabras):
    """Los renglones de arriba abajo, con su altura: dos palabras son del mismo si se solapan en más de la mitad."""
    filas = []
    for palabra in sorted(palabras, key=lambda palabra: (altura(palabra), palabra[0])):
        if filas and altura(palabra) - filas[-1][0] < (palabra[3] - palabra[1]) / 2:
            filas[-1][1].append(palabra)
        else:
            filas.append((altura(palabra), [palabra]))
    return [(max(map(altura, fila)), " ".join(palabra[4] for palabra in sorted(fila))) for _, fila in filas]


def renglones(palabras):
    return [renglon for _, renglon in renglones_con_altura(palabras)]


def fin_de_cabecera(palabras):
    """La altura donde acaba la cabecera.

    Hacia 2013 el título «NORMAS LEGALES» es un dibujo y solo queda la fecha. En 1998 y 1999 las hojas tienen varios
    tamaños: la cabecera es el primer renglón, a cualquier altura, y en la portada acaba en la fecha.
    """
    altas = [palabra for palabra in palabras if palabra[1] < FIN_DE_CABECERA]
    titulos = [altura(palabra) for palabra in altas if palabra[4] == "LEGALES"]
    fechas = [arriba for arriba, renglon in renglones_con_altura(altas) if FECHA_SIN_TITULO.match(renglon)]

    borde = min((palabra[1] for palabra in palabras), default=0) + ALTO_DE_CABECERA
    primeros = renglones_con_altura([palabra for palabra in palabras if palabra[1] < borde])
    rotulos = [arriba for arriba, renglon in primeros if ROTULO.search(renglon)]

    emblema = renglones_con_altura([palabra for palabra in palabras if palabra[1] < FIN_DE_PORTADA])
    portadas = [arriba for arriba, renglon in emblema if FECHA_DE_PORTADA.match(renglon)]
    return max(titulos + fechas + rotulos + portadas, default=0) + 2


def canal(ancho, palabras):
    """El centro de la franja sin texto entre las dos columnas, que no está en el mismo lugar en todas las páginas."""
    centro = int(ancho / 2)
    cruces = {x: sum(palabra[0] < x < palabra[2] for palabra in palabras) for x in range(centro - 25, centro + 26)}
    libres = [x for x, cruce in cruces.items() if cruce == min(cruces.values())]
    return sum(libres) / len(libres)


def bloques_a_todo_lo_ancho(cruzan):
    """Las franjas de la página que ocupa un título, un cuadro o un anuncio que no respeta las columnas."""
    franjas = []
    for palabra in sorted(cruzan, key=lambda palabra: palabra[1]):
        if franjas and palabra[1] - franjas[-1][1] < ENTRE_BLOQUES:
            franjas[-1][1] = max(franjas[-1][1], palabra[3])
        else:
            franjas.append([palabra[1], palabra[3]])
    return [(arriba - MARGEN_DE_BLOQUE, abajo + MARGEN_DE_BLOQUE) for arriba, abajo in franjas]


def entradas_del_indice(columna, cifras):
    """Los renglones que terminan en el número de otra página del día, como los del índice."""
    return [
        lugar
        for lugar, renglon in enumerate(columna)
        if cifras and (hallada := PAGINA_IMPRESA.search(renglon)) and abs(int(hallada[1]) - median(cifras)) < ALCANCE_DEL_INDICE
    ]


def sin_indice(columnas, cifras):
    """Quita de cada columna el índice del día. Un cuadro puede partirlo y dejar una sola entrada en un tramo."""
    entradas = [entradas_del_indice(columna, cifras) for columna in columnas]
    if sum(map(len, entradas)) < ENTRADAS_DE_UN_INDICE:
        return columnas
    return [columna[lugares[-1] + 1:] if lugares else columna for columna, lugares in zip(columnas, entradas)]


def leer_pagina(ancho, palabras):
    """Los renglones de la página: la columna izquierda y luego la derecha, por tramos si algo las interrumpe."""
    medio = canal(ancho, palabras)
    cabecera = fin_de_cabecera(palabras)
    cifras = [int(p[4]) for p in palabras if altura(p) <= cabecera + 4 and re.fullmatch(r"\d{5,6}", p[4])]
    cuerpo = [palabra for palabra in palabras if altura(palabra) > cabecera]

    columnas, desde = [], 0
    franjas = bloques_a_todo_lo_ancho([p for p in cuerpo if p[0] < medio - 2 and p[2] > medio + 2])
    for arriba, abajo in [*franjas, (float("inf"), float("inf"))]:
        tramo = [palabra for palabra in cuerpo if desde <= altura(palabra) < arriba]
        columnas.append(renglones([palabra for palabra in tramo if palabra[0] < medio]))
        columnas.append(renglones([palabra for palabra in tramo if palabra[0] >= medio]))
        columnas.append(renglones([palabra for palabra in cuerpo if max(desde, arriba) <= altura(palabra) < abajo]))
        desde = max(desde, abajo)
    return [renglon for columna in sin_indice(columnas, cifras) for renglon in columna]


def leer(pdf):
    """El texto de la edición: un renglón por línea y un salto de página entre páginas."""
    return "\f".join("\n".join(leer_pagina(ancho, palabras)) for ancho, palabras in paginas(pdf) if palabras)


# El acto


def encabezado(acto):
    clase = next(clase for clase in sorted(CLASES, key=len, reverse=True) if acto.startswith(f"{clase}-"))
    cifras = acto.removeprefix(f"{clase}-")
    if cifras.isdigit() and len(cifras) > 3:
        cifras = rf"{cifras[:-3]}\.?{cifras[-3:]}"
    return re.compile(rf"^\W*{CLASES[clase]}\s*(?:N\s?[{GRADO}.]{{0,3}})?\s*{cifras}(?:/[A-Z]+)?\W*$", re.IGNORECASE)


def comienzos(acto, lineas):
    """Los renglones donde empieza el acto. Su encabezado puede ir partido en dos: la clase y debajo el número."""
    rectificado = acto.removeprefix(FE_DE_ERRATAS)
    patron = encabezado(rectificado)
    for lugar, linea in enumerate(lineas):
        if not patron.match(linea) and not patron.match(" ".join(lineas[lugar:lugar + 2])):
            continue
        if rectificado == acto:
            yield lugar
            continue
        cerca = range(max(0, lugar - 3), min(len(lineas), lugar + RENGLONES_DE_UN_TITULO))
        if anuncio := [otro for otro in cerca if re.search(r"fe de erratas", lineas[otro], re.IGNORECASE)]:
            yield min(lugar, anuncio[0])


def finales(lineas, desde, firmado=True):
    """Los renglones siguientes con el número de un aviso, que cierra lo que el diario imprime de cada acto.

    Una fe de erratas no lleva firma, y el número de su aviso antiguo se reconoce sin ella.
    """
    con_guion = [lugar for lugar, linea in enumerate(lineas) if AVISO.search(linea)]
    numeros = [
        lugar
        for lugar, linea in enumerate(lineas)
        if AVISO_ANTIGUO.match(linea) and not TERMINA_EN_FECHA.search(lineas[lugar - 1])
    ]
    sin_guion = [lugar for lugar in numeros if sigue_a_una_firma(lineas, lugar)]
    if len(sin_guion) > len(con_guion):
        cierres = sin_guion if firmado else numeros
    else:
        cierres = con_guion
    return [lugar for lugar in cierres if lugar > desde]


def sigue_a_una_firma(lineas, lugar):
    return any(FIRMA.match(linea) for linea in lineas[max(0, lugar - RENGLONES_DE_FIRMAS):lugar])


def recortes(acto, edicion):
    """Los tramos de la edición que pueden ser el acto: sus renglones y sus páginas."""
    numeradas = [
        (numero, linea.strip())
        for numero, pagina in enumerate(edicion.split("\f"), 1)
        for linea in pagina.split("\n")
        if linea.strip() and not FECHA_DE_CABECERA.match(linea.strip())
    ]
    lineas = [linea for _, linea in numeradas]
    for desde in comienzos(acto, lineas):
        for hasta in finales(lineas, desde, firmado=not acto.startswith(FE_DE_ERRATAS))[:AVISOS_POR_PROBAR]:
            ultima = AVISO.sub("", lineas[hasta]).strip()
            propias = [*lineas[desde:hasta], *([ultima] if ultima and not AVISO_ANTIGUO.match(ultima) else [])]
            yield "\n".join(propias) + "\n", (numeradas[desde][0], numeradas[hasta][0])
