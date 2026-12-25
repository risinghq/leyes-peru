from datetime import date

from leyes import compilacion, normas, proyectos
from leyes.corpus import leer_json

ARCHIVO = "catalogo/expedientes.json"
PERIODO = "2021"
INICIO_DEL_PERIODO = "2021-07-27"
PUBLICADA = "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO"


def catalogo():
    return leer_json(ARCHIVO)


def expediente(ley):
    if ley not in catalogo():
        raise ValueError(f"ley sin expediente vinculado: {ley}")
    return catalogo()[ley]


def enlace(ley):
    return proyectos.enlace(PERIODO, expediente(ley)["proyecto"])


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
    return [paso for paso in expediente(ley)["seguimientos"] if "VOTACI" in paso["detalle"].upper()]


def vinculacion(clave):
    recientes = {
        acto
        for acto, publicacion in actos_modificatorios(clave).items()
        if acto.startswith("ley-") and publicacion >= INICIO_DEL_PERIODO
    }
    return sorted(recientes & catalogo().keys()), sorted(recientes - catalogo().keys())


def publicaciones(registro):
    return {paso["fecha"] for paso in registro["seguimientos"] if paso["estado"] == PUBLICADA}


def revisar():
    leyes, registrados = leyes_modificatorias(), proyectos.por_numero(PERIODO)
    for ley, registro in catalogo().items():
        if ley not in leyes:
            raise ValueError(f"expediente de una ley que no modifica ningún código: {ley}")
        for numero in (registro["proyecto"], *registro["acumulados"]):
            if registrados.get(proyectos.numero(numero), {}).get("proyecto") != numero:
                raise ValueError(f"proyecto ausente del registro {PERIODO}: {numero}")
        for paso in registro["seguimientos"]:
            date.fromisoformat(paso["fecha"])
        if (leyes[ley] in publicaciones(registro)) == ("diferencia" in registro):
            raise ValueError(f"fecha de publicación sin conciliar entre SPIJ y el Congreso: {ley}")
    return len(catalogo())
