import re
from datetime import date
from urllib.parse import urlsplit

from leyes import compilacion, normas, proyectos
from leyes.corpus import exigir_https, leer_json

ARCHIVO = "catalogo/expedientes.json"
PERIODO = "2021"
INICIO_DEL_PERIODO = "2021-07-27"
PUBLICADA = "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO"
EN_AGENDA = "PASÓ A LA ORDEN DEL DÍA"
VOTO = re.compile(r"VOTACI|\bVOTOS?\b|UNANIM|ABSTENCI")


def catalogo():
    return leer_json(ARCHIVO)


def expediente(ley):
    if ley not in catalogo():
        raise ValueError(f"ley sin expediente vinculado: {ley}")
    return catalogo()[ley]


def enlace(ley):
    registro = expediente(ley)
    if "fuente" in registro:
        return registro["fuente"]
    if "proyecto" in registro:
        return proyectos.enlace(PERIODO, registro["proyecto"])
    return None


def actos_modificatorios(clave):
    return {cambio.acto.id: cambio.acto.publicacion.isoformat() for cambio in compilacion.lectura(clave).cambios}


def leyes_modificatorias():
    halladas = {}
    for clave in normas.codigos():
        for acto, publicacion in actos_modificatorios(clave).items():
            if acto.startswith("ley-"):
                halladas.setdefault(acto, publicacion)
    return halladas


def unidades(ley):
    for clave in normas.codigos():
        afectadas = [cambio.unidad for cambio in compilacion.lectura(clave).cambios if cambio.acto.id == ley]
        if afectadas:
            yield clave, list(dict.fromkeys(afectadas))


def votaciones(ley):
    return [
        paso
        for paso in expediente(ley)["seguimientos"]
        if paso["estado"] != EN_AGENDA and VOTO.search(paso["detalle"].upper())
    ]


def vinculacion(clave):
    recientes = {
        acto
        for acto, publicacion in actos_modificatorios(clave).items()
        if acto.startswith("ley-") and publicacion >= INICIO_DEL_PERIODO
    }
    return sorted(recientes & catalogo().keys()), sorted(recientes - catalogo().keys())


def publicaciones(registro):
    return {paso["fecha"] for paso in registro["seguimientos"] if paso["estado"] == PUBLICADA}


def verificar_fuente(url):
    servidor = urlsplit(exigir_https(url)).hostname or ""
    if servidor != "congreso.gob.pe" and not servidor.endswith(".congreso.gob.pe"):
        raise ValueError(f"fuente ajena al Congreso: {url}")


def revisar(registros):
    leyes, registrados = leyes_modificatorias(), proyectos.por_numero(PERIODO)
    for ley, registro in registros.items():
        if ley not in leyes:
            raise ValueError(f"expediente de una ley que no modifica ningún código: {ley}")

        if "proyecto" not in registro:
            brecha = registro.get("brecha")
            if not brecha or not brecha.get("detalle") or not brecha.get("fuentes"):
                raise ValueError(f"ley sin proyecto ni brecha documentada: {ley}")
            if registro.get("seguimientos"):
                raise ValueError(f"ley sin proyecto con pasos de seguimiento: {ley}")
            for url in brecha["fuentes"]:
                verificar_fuente(url)
            continue

        legado = "fuente" in registro
        if legado:
            verificar_fuente(registro["fuente"])
        for numero in (registro["proyecto"], *registro["acumulados"]):
            indice = proyectos.numero(numero)
            if not legado and registrados.get(indice, {}).get("proyecto") != numero:
                raise ValueError(f"proyecto ausente del registro {PERIODO}: {numero}")
        for paso in registro["seguimientos"]:
            date.fromisoformat(paso["fecha"])
            if "fuente" in paso:
                verificar_fuente(paso["fuente"])
        if (leyes[ley] in publicaciones(registro)) == ("diferencia" in registro):
            raise ValueError(f"fecha de publicación sin conciliar entre SPIJ y el Congreso: {ley}")
    return len(registros)
