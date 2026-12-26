from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from leyes import compilacion, constitucion, corpus, fuentes, normas, spij
from leyes.compilacion import CONSTITUCION
from leyes.corpus import ROOT, a_json

RUTINARIOS = ("versión nueva", "unidad nueva")
CAMBIOS_DE_VERSION = {
    "texto": "texto ya registrado que cambia",
    "sumilla": "sumilla ya registrada que cambia",
    "actos": "acto ya registrado que cambia",
}


@dataclass(frozen=True)
class Examen:
    clave: str
    reciente: spij.Norma
    rutinarios: list
    ambiguos: list
    lineas: int


def instrumento_de(captura):
    for clave, registro in compilacion.instrumentos().items():
        if captura in {parte["id"] for parte in registro["capturas"]}:
            return clave
    raise ValueError(f"ningún instrumento usa la captura {captura}")


def versiones(norma):
    return {unidad.id: {v["desde"]: v for v in spij.versiones(unidad)} for unidad in norma.unidades}


def comparar_versiones(viejas, nuevas):
    ultima = max(viejas)
    for desde in sorted(viejas.keys() | nuevas.keys()):
        if desde not in nuevas:
            yield desde, "versión ausente"
        elif desde not in viejas:
            yield desde, "versión nueva" if desde > ultima else "versión intercalada en el pasado"
        else:
            for campo, clase in CAMBIOS_DE_VERSION.items():
                if viejas[desde][campo] != nuevas[desde][campo]:
                    yield desde, clase


def comparar_unidades(anterior, reciente):
    viejas, nuevas = versiones(anterior), versiones(reciente)
    conocidos = {parrafo.acto for unidad in anterior.unidades for parrafo in unidad.parrafos}
    for unidad in viejas.keys() - nuevas.keys():
        yield unidad, "", "unidad ausente"

    for unidad in reciente.unidades:
        propias = nuevas[unidad.id]
        if unidad.id not in viejas:
            agregada = all(parrafo.acto not in conocidos for parrafo in unidad.parrafos)
            yield unidad.id, min(propias, default=""), "unidad nueva" if agregada else "unidad intercalada en el pasado"
        elif viejas[unidad.id]:
            for desde, clase in comparar_versiones(viejas[unidad.id], propias):
                yield unidad.id, desde, clase
        elif propias:
            yield unidad.id, min(propias), "texto donde no había ninguno"


def comparar_ubicacion(anterior, reciente):
    viejas, nuevas = (
        {unidad.id: (compilacion.titulo(unidad), unidad.clase, unidad.ruta, unidad.seccion) for unidad in norma.unidades}
        for norma in (anterior, reciente)
    )
    comunes = viejas.keys() & nuevas.keys()
    for unidad in comunes:
        if viejas[unidad] != nuevas[unidad]:
            yield unidad, "", "título o ubicación que cambia"

    ordenes = ([unidad for unidad in norma if unidad in comunes] for norma in (viejas, nuevas))
    desplazada = next((antes for antes, ahora in zip(*ordenes) if antes != ahora), None)
    if desplazada is not None:
        yield desplazada, "", "orden de las unidades que cambia"


def anotaciones(norma):
    return {(cambio.unidad, cambio.verbo, cambio.acto.id, cambio.acto.publicacion.isoformat()) for cambio in norma.cambios}


def actos_de_rutina(cambios, nuevas):
    for unidad, desde, clase in cambios:
        if clase not in RUTINARIOS:
            continue
        for dia, version in nuevas[unidad].items():
            if clase == "unidad nueva" or dia == desde:
                for acto in version["actos"]:
                    yield unidad, acto


def anotaciones_explicadas(norma, de_rutina):
    con_version = {
        (cambio.linea, cambio.acto.id) for cambio in norma.cambios if (cambio.unidad, cambio.acto.id) in de_rutina
    }
    return {(cambio.unidad, cambio.acto.id) for cambio in norma.cambios if (cambio.linea, cambio.acto.id) in con_version}


def comparar_anotaciones(anterior, reciente, de_rutina):
    viejas, nuevas = anotaciones(anterior), anotaciones(reciente)
    explicadas = anotaciones_explicadas(reciente, de_rutina)
    for unidad, _, acto, publicacion in viejas - nuevas:
        yield unidad, "", f"anotación ya registrada que desaparece: {acto}, {publicacion}"
    for unidad, _, acto, publicacion in nuevas - viejas:
        if (unidad, acto) not in explicadas:
            yield unidad, "", f"anotación sin versión nueva: {acto}, {publicacion}"


def comparar_pendientes(anterior, reciente):
    viejas, nuevas = (
        {(pendiente.unidad, pendiente.motivo, pendiente.anotacion): pendiente for pendiente in norma.pendientes}
        for norma in (anterior, reciente)
    )
    for clave in nuevas.keys() - viejas.keys():
        yield nuevas[clave].unidad, "", f"anotación {nuevas[clave].estado} en {nuevas[clave].linea}: {nuevas[clave].motivo}"
    for clave in viejas.keys() - nuevas.keys():
        yield viejas[clave].unidad, "", f"anotación {viejas[clave].estado} que desaparece: {viejas[clave].motivo}"


def comparar(anterior, reciente):
    de_unidades = list(comparar_unidades(anterior, reciente))
    de_rutina = set(actos_de_rutina(de_unidades, versiones(reciente)))

    yield from de_unidades
    yield from comparar_ubicacion(anterior, reciente)
    yield from comparar_anotaciones(anterior, reciente, de_rutina)
    yield from comparar_pendientes(anterior, reciente)


def lineas_distintas(captura, contenido):
    archivadas, recibidas = (Counter(texto.splitlines()) for texto in (fuentes.texto(captura), contenido))
    return max((archivadas - recibidas).total(), (recibidas - archivadas).total())


def examinar(captura, contenido):
    clave = instrumento_de(captura)
    reciente = compilacion.leer(clave, textos={captura: contenido})
    cambios = sorted(set(comparar(compilacion.lectura(clave), reciente)))

    rutinarios = [cambio for cambio in cambios if cambio[2] in RUTINARIOS]
    ambiguos = [cambio for cambio in cambios if cambio[2] not in RUTINARIOS]
    return Examen(clave, reciente, rutinarios, ambiguos, lineas_distintas(captura, contenido))


def exigir_sin_pendientes(clave, norma):
    registro = compilacion.instrumento(clave)
    if registro["estado"] == "verificado" and norma.por_revisar:
        raise ValueError(
            f"{registro['titulo']} figura como texto verificado y no admite anotaciones sin resolver: "
            f"registre la resolución de {norma.por_revisar[0].unidad} en revision/{clave}.json"
        )


def exigir_actos_registrados(norma):
    desconocidos = {p.acto for unidad in norma.unidades for p in unidad.parrafos} - compilacion.actos().keys()
    if desconocidos:
        raise ValueError(f"registre primero en catalogo/actos.json: {', '.join(sorted(desconocidos))}")


def ingerir(captura, archivo, aplicar=False, revisado=False):
    contenido = Path(archivo).read_text(encoding="utf-8")
    examen = examinar(captura, contenido)
    if not aplicar:
        return examen, None

    if examen.ambiguos and not revisado:
        raise ValueError(f"{len(examen.ambiguos)} cambios necesitan revisión: examínelos y repita con --revisado")
    exigir_sin_pendientes(examen.clave, examen.reciente)
    if examen.clave == CONSTITUCION:
        exigir_actos_registrados(examen.reciente)
    return examen, guardar(captura, contenido)


def guardar(captura, contenido):
    indice = {clave: dict(registro) for clave, registro in fuentes.indice().items()}
    huella = fuentes.resumen(contenido.encode("utf-8"))
    if indice[captura]["sha256"] == huella:
        return 0

    (ROOT / indice[captura]["archivo"]).write_text(contenido, encoding="utf-8")
    indice[captura] |= {"captura": date.today().isoformat(), "sha256": huella}
    (ROOT / "fuentes/indice.json").write_text(a_json(indice), encoding="utf-8")
    olvidar_lecturas()
    return constitucion.construir()[1] + normas.construir()[1]


def olvidar_lecturas():
    corpus.leer_json.cache_clear()
    compilacion.lectura.cache_clear()
    normas.acuerdo.cache_clear()
