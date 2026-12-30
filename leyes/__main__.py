import argparse
import sys
from datetime import date

from leyes import (
    calendario,
    cobertura,
    compilacion,
    constitucion,
    contraste,
    ediciones,
    historia,
    indice,
    informes,
    ingesta,
    inventario,
    normas,
    resultados,
    validar,
)
from leyes.compilacion import CONSTITUCION
from leyes.corpus import coincidencias, exigir_https, registros


def dia_iso(texto):
    return date.fromisoformat(texto).isoformat()


def hoy():
    return date.today().isoformat()


def filas(tabla):
    for fila in tabla:
        yield "\t".join(str(campo) for campo in fila)


def advertir(avisos):
    for aviso in avisos:
        print(f"Aviso: {aviso}", file=sys.stderr)


def exigir_edicion_de_la_norma(args):
    if args.norma != CONSTITUCION:
        raise ValueError(f"las ediciones impresas son de la Constitución: --edicion no admite --norma {args.norma}")


def ver(args):
    if args.edicion:
        exigir_edicion_de_la_norma(args)
        yield f"# Artículo {args.unidad}\n\n{ediciones.articulo(args.edicion, args.unidad)}"
        return
    dia = args.fecha or hoy()
    texto = informes.ver(args.norma, args.unidad, dia)
    advertir(informes.avisos(args.norma, args.unidad, dia, args.distrito))
    yield texto.removesuffix("\n")


def buscar(args):
    if args.edicion:
        exigir_edicion_de_la_norma(args)
        articulos = ediciones.articulos(ediciones.texto(args.edicion))
        return filas(coincidencias(args.consulta, articulos.items()))
    return filas(informes.buscar(args.norma, args.consulta, args.fecha or hoy()))


def diferencia(args):
    advertir(informes.avisos(args.norma, args.unidad, args.hasta))
    return informes.diferencia(args.norma, args.unidad, args.desde, args.hasta)


def edicion(args):
    if args.identificador:
        yield ediciones.texto(args.identificador).removesuffix("\n")
        return
    for clave, registro in registros("ediciones").items():
        yield f'{clave}\t{registro["titulo"]}\t{exigir_https(registro["fuente"])}'


def norma(args):
    if args.identificador is None:
        yield from listar_compilaciones(args.buscar)
        return

    registro = contraste.compilada(args.identificador)
    origen = registro["source"]
    yield f'{registro["title"]} · {origen["text_cutoff_date"]} · {origen["url"]}'
    texto = contraste.texto_compilado(args.identificador)
    if args.buscar is None:
        yield texto.removesuffix("\n")
    else:
        yield from filas(coincidencias(args.buscar, [(args.identificador, texto)]))


def listar_compilaciones(consulta):
    catalogo = contraste.compilaciones()
    if consulta is not None:
        return filas(coincidencias(consulta, ((clave, contraste.texto_compilado(clave)) for clave in catalogo)))
    return filas(
        (clave, registro["title"], registro["source"]["text_cutoff_date"]) for clave, registro in catalogo.items()
    )


def proyecto(args):
    return informes.proyecto(args.identificador) if args.identificador else filas(informes.lista_de_fichas())


def votaciones(args):
    lista = informes.votos_de(args.congresista) if args.congresista else informes.lista_de_votaciones()
    return filas(lista)


def cobertura_del_corpus(args):
    for titulo, seccion in cobertura.SECCIONES.items():
        yield f"\n# {titulo}\n"
        yield from filas(seccion())


def inventario_nacional(args):
    for fila, estado, clave in inventario.estados():
        if args.estado in (None, estado):
            yield "\t".join((fila["id"], estado, fila["materia"], fila["titulo"], fila["norma"], clave))


def indice_del_spij(args):
    materias = indice.catalogo()["materias"]
    for fila, estado in indice.estados():
        if args.estado in (None, estado):
            nombres = "; ".join(materias[clave] for clave in fila["materias"].split())
            yield "\t".join((fila["identificador"], estado, fila["norma"], fila["titulo"], nombres))


def revision(args):
    if args.norma:
        yield normas.cola(args.norma).removesuffix("\n")
        return
    yield "\t".join(("norma", *normas.ESTADOS_DE_REVISION))
    for clave in compilacion.instrumentos():
        yield "\t".join((clave, *map(str, cobertura.medidas_de(clave)["revision"])))


def construir(args):
    for titulo, componente in (("Constitución", constitucion), ("Colas de revisión", resultados)):
        total, cambiados = componente.construir()
        yield f"{titulo}. Archivos: {total}. Cambiados: {cambiados}."


def exportar_historia(args):
    punta, revisiones = historia.exportar(args.destino)
    yield f"{args.destino}\t{punta}\t{revisiones} revisiones"


def ingerir(args):
    if args.revisado and not args.aplicar:
        raise ValueError("--revisado solo tiene efecto con --aplicar")
    examen, escritos = ingesta.ingerir(args.captura, args.archivo, aplicar=args.aplicar, revisado=args.revisado)

    yield f"{examen.clave}. Cambios de rutina: {len(examen.rutinarios)}. Por revisar: {len(examen.ambiguos)}."
    for grupo, cambios in (("rutina", examen.rutinarios), ("revisar", examen.ambiguos)):
        yield from filas((grupo, *cambio) for cambio in cambios)
    yield f"Líneas que difieren de la captura archivada: {examen.lineas}."
    if escritos is None:
        yield "No se escribió nada. Repita con --aplicar para guardar la captura."
    else:
        yield f"Captura guardada. Archivos derivados que cambiaron: {escritos}."


def orden(ordenes, nombre, accion, ayuda):
    nueva = ordenes.add_parser(nombre, help=ayuda, description=ayuda)
    nueva.set_defaults(accion=accion)
    return nueva


def con_norma(nueva):
    nueva.add_argument("--norma", default=CONSTITUCION, help="Instrumento del catálogo. Por defecto, la Constitución.")
    return nueva


def con_fecha(nueva):
    seleccion = con_norma(nueva).add_mutually_exclusive_group()
    seleccion.add_argument("--fecha", type=dia_iso, help="Día de vigencia, AAAA-MM-DD. Por defecto, hoy.")
    seleccion.add_argument("--edicion", help="Edición impresa del Congreso.")


def ordenes_de_texto(ordenes):
    lectura = orden(ordenes, "ver", ver, "Leer el texto vigente de una unidad en una fecha.")
    lectura.add_argument("unidad")
    lectura.add_argument("--distrito", help="Distrito judicial, para una norma que comenzó por distritos.")
    con_fecha(lectura)

    distritos = orden(
        ordenes, "calendario", lambda args: filas(calendario.lista(args.norma)),
        "Listar los distritos judiciales y el día en que comenzó a regir allí la norma.",
    )
    distritos.add_argument("norma", nargs="?", default="pe-codigo-procesal-penal-dl-957")

    busqueda = orden(ordenes, "buscar", buscar, "Buscar una frase en el texto vigente.")
    busqueda.add_argument("consulta")
    con_fecha(busqueda)

    comparacion = orden(ordenes, "diferencia", diferencia, "Comparar una unidad entre dos fechas.")
    comparacion.add_argument("unidad")
    comparacion.add_argument("desde", type=dia_iso)
    comparacion.add_argument("hasta", type=dia_iso)
    con_norma(comparacion)

    versiones = orden(
        ordenes, "historial", lambda args: filas(informes.historial(args.norma, args.unidad)),
        "Listar las versiones de una unidad.",
    )
    versiones.add_argument("unidad")
    con_norma(versiones)


def ordenes_de_ediciones(ordenes):
    impresa = orden(ordenes, "edicion", edicion, "Listar ediciones o leer una completa.")
    impresa.add_argument("identificador", nargs="?")

    comparacion = orden(
        ordenes, "comparar", lambda args: ediciones.comparar(args.articulo, args.anterior, args.posterior),
        "Comparar un artículo entre dos ediciones.",
    )
    for argumento in ("articulo", "anterior", "posterior"):
        comparacion.add_argument(argumento)

    compilada = orden(ordenes, "norma", norma, "Consultar las compilaciones de El Peruano.")
    compilada.add_argument("identificador", nargs="?")
    compilada.add_argument("--buscar")


def ordenes_de_procedimiento(ordenes):
    lista = orden(
        ordenes, "reformas", lambda args: filas(informes.lista_de_reformas(args.articulo)),
        "Listar las reformas constitucionales.",
    )
    lista.add_argument("--articulo")
    detalle = orden(
        ordenes, "reforma", lambda args: informes.reforma(args.identificador),
        "Consultar los artículos, proyectos y votaciones de una reforma.",
    )
    detalle.add_argument("identificador")

    listado = orden(ordenes, "votaciones", votaciones, "Listar votaciones o los votos de un congresista.")
    listado.add_argument("--congresista")
    una = orden(
        ordenes, "votacion", lambda args: informes.votacion(args.identificador), "Leer una votación y su lista nominal."
    )
    una.add_argument("identificador")
    tramite = orden(
        ordenes, "expediente", lambda args: informes.expediente(args.ley),
        "Consultar el trámite de una ley que modifica un código.",
    )
    tramite.add_argument("ley")


def ordenes_de_proyectos(ordenes):
    registro = orden(
        ordenes, "proyectos",
        lambda args: filas(informes.lista_de_proyectos(args.consulta, args.estado, args.disposicion, args.periodo)),
        "Buscar proyectos en los registros del Congreso.",
    )
    registro.add_argument("consulta", nargs="?", default="")
    registro.add_argument("--estado", help="Estado literal del portal del Congreso.")
    registro.add_argument("--disposicion", help="Clase de resultado: archivado, retirado, rechazado y otras.")
    registro.add_argument("--periodo")

    frustrado = orden(ordenes, "proyecto", proyecto, "Listar o leer las reformas constitucionales frustradas.")
    frustrado.add_argument("identificador", nargs="?")


def ordenes_del_archivo(ordenes):
    orden(ordenes, "check", lambda args: validar.revisar(), "Validar el corpus y sus referencias.")
    orden(ordenes, "construir", construir, "Regenerar los archivos derivados de las capturas.")
    orden(ordenes, "cobertura", cobertura_del_corpus, "Medir la cobertura por norma, período y cámara.")

    nacional = orden(ordenes, "inventario", inventario_nacional, "Listar el inventario nacional y su estado.")
    nacional.add_argument("--estado", choices=inventario.ESTADOS)
    por_materia = orden(ordenes, "indice", indice_del_spij, "Listar las leyes del índice del SPIJ y su estado.")
    por_materia.add_argument("--estado", choices=indice.ESTADOS)
    pendientes = orden(ordenes, "revision", revision, "Contar o listar las anotaciones por revisar.")
    pendientes.add_argument("norma", nargs="?")
    desacuerdos = orden(
        ordenes, "discrepancias", lambda args: filas(informes.lista_de_discrepancias(args.unidad)),
        "Listar los desacuerdos entre fuentes y su resolución.",
    )
    desacuerdos.add_argument("unidad", nargs="?")

    exportacion = orden(ordenes, "historia", exportar_historia, "Escribir la historia Git de la Constitución.")
    exportacion.add_argument("destino")
    ingreso = orden(ordenes, "ingerir", ingerir, "Comparar una captura nueva con la archivada y guardarla.")
    ingreso.add_argument("captura")
    ingreso.add_argument("archivo")
    ingreso.add_argument("--aplicar", action="store_true", help="Guardar la captura y regenerar los derivados.")
    ingreso.add_argument("--revisado", action="store_true", help="Confirmar que se examinaron los cambios ambiguos.")


def analizador():
    raiz = argparse.ArgumentParser(prog="leyes", description="Consultar el archivo legislativo del Perú.")
    ordenes = raiz.add_subparsers(metavar="orden", required=True)
    for grupo in (
        ordenes_de_texto, ordenes_de_ediciones, ordenes_de_procedimiento, ordenes_de_proyectos, ordenes_del_archivo
    ):
        grupo(ordenes)
    return raiz


def main():
    args = analizador().parse_args()
    try:
        for linea in args.accion(args):
            print(linea)
    except (KeyError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
