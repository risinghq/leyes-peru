import re
from collections import Counter
from datetime import date
from functools import cache

from leyes import compilacion, cotejo, fuentes, spij
from leyes.compilacion import CONSTITUCION
from leyes.corpus import ROOT, exigir_https, leer_json

IDENTIFICADOR = re.compile(r"[a-z0-9-]+")
ESTADOS_DE_REVISION = (spij.POR_REVISAR, spij.SIN_FECHA, spij.POR_REGLAMENTAR, spij.SIN_EFECTO)
CAMPOS_DE_REVISION = ("unidad", "estado", "linea", "motivo", "anotacion")


def compilaciones():
    registros = leer_json("catalogo/fundacionales.json")["records"]
    indice = {registro["id"]: registro for registro in registros}
    if not indice or len(indice) != len(registros):
        raise ValueError("catálogo de normas vacío o con identificadores duplicados")
    return indice


def compilada(clave):
    if clave not in compilaciones():
        raise ValueError(f"norma fuera de la cobertura: {clave}")
    return compilaciones()[clave]


def texto_compilado(clave):
    registro = compilada(clave)
    ubicacion = f"ediciones/fundacionales/{clave}.txt"
    if registro["location"] != ubicacion:
        raise ValueError(f"ubicación inválida: {clave}")
    return (ROOT / ubicacion).read_text(encoding="utf-8")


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
    cuerpo = entrada["texto"] or f'Derogado desde {entrada["desde"]} por [{entrada["actos"][-1]}]({entrada["fuente"]}).'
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
    for pendiente in compilacion.lectura(clave).pendientes:
        if pendiente.unidad == identificador:
            yield f"Anotación {pendiente.estado} en {pendiente.linea}: {pendiente.motivo.rstrip('.')}. «{pendiente.anotacion}»"


def cuenta_de_revision(clave):
    cuentas = Counter(pendiente.estado for pendiente in compilacion.lectura(clave).pendientes)
    return [cuentas[estado] for estado in ESTADOS_DE_REVISION]


def cola(clave):
    filas = ["\t".join(CAMPOS_DE_REVISION)]
    for pendiente in compilacion.lectura(clave).pendientes:
        campos = (getattr(pendiente, campo) for campo in CAMPOS_DE_REVISION)
        filas.append("\t".join(" ".join(campo.split()) for campo in campos))
    return "\n".join(filas) + "\n"


def discrepancias(clave):
    _, distintos = acuerdo(clave)
    filas = ["unidad\tparrafo"]
    filas += [f"{unidad}\t{' '.join(parrafo.split())}" for unidad, parrafo in distintos]
    return "\n".join(filas) + "\n"


def derivados(clave):
    return {
        ROOT / "revision" / f"{clave}.tsv": cola(clave),
        ROOT / "revision" / f"{clave}-contraste.tsv": discrepancias(clave),
    }


def al_dia(ruta, contenido):
    return ruta.is_file() and ruta.read_text(encoding="utf-8") == contenido


def construir():
    archivos = {ruta: contenido for clave in codigos() for ruta, contenido in derivados(clave).items()}
    cambiados = [ruta for ruta, contenido in archivos.items() if not al_dia(ruta, contenido)]
    for ruta in cambiados:
        ruta.write_text(archivos[ruta], encoding="utf-8")
    return len(archivos), len(cambiados)


@cache
def acuerdo(clave):
    contraste = compilacion.instrumento(clave)["contraste"]
    impreso = texto_compilado(contraste["compilacion"]) if "compilacion" in contraste else fuentes.texto(contraste["fuente"])
    corrido = f" {' '.join(cotejo.palabras(impreso))} "

    iguales, distintos = 0, []
    for unidad in compilacion.lectura(clave).unidades:
        for parrafo in cotejo.parrafos_vigentes(unidad, contraste["fecha"]):
            if f" {' '.join(cotejo.palabras(parrafo))} " in corrido:
                iguales += 1
            else:
                distintos.append((unidad.id, parrafo))
    return iguales, distintos


def revisar_compilaciones():
    for clave, registro in compilaciones().items():
        if not IDENTIFICADOR.fullmatch(clave):
            raise ValueError(f"identificador de norma inválido: {clave}")
        exigir_https(registro["source"]["url"])
        date.fromisoformat(registro["source"]["text_cutoff_date"])
        cuerpo = texto_compilado(clave)
        if not cuerpo.strip() or "\ufffd" in cuerpo:
            raise ValueError(f"transcripción ilegible: {clave}")
        if fuentes.resumen(cuerpo.encode("utf-8")) != registro["sha256"]:
            raise ValueError(f"la transcripción no coincide con su huella: {clave}")
    return len(compilaciones())


def revisar_codigo(clave):
    registro = compilacion.instrumento(clave)
    articulos = {unidad.id for unidad in compilacion.lectura(clave).unidades if unidad.clase == "articulo"}
    ausentes = [str(numero) for numero in range(1, registro["articulos"] + 1) if str(numero) not in articulos]
    if ausentes:
        raise ValueError(f"artículos ausentes de {clave}: {ausentes[:5]}")
    if registro["estado"] == "verificado" and compilacion.lectura(clave).por_revisar:
        raise ValueError(f"{clave} figura como verificado y conserva anotaciones sin resolver")

    for ruta, contenido in derivados(clave).items():
        if not al_dia(ruta, contenido):
            raise ValueError(f"{ruta.name} no se reproduce desde la captura: ejecute «construir»")
    return len(articulos)
