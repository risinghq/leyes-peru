import re
from datetime import date
from urllib.parse import urlsplit

from leyes import compilacion, normas, proyectos, vinculos
from leyes import votaciones as recuentos
from leyes.corpus import exigir_https, leer_json

ARCHIVO = "catalogo/expedientes.json"
PERIODO = "2021"
INICIO_DEL_PERIODO = "2021-07-27"
PUBLICADA = "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO"
APROBACION = re.compile(r"\bAPROBAD[OA]\b|^EXONERADO DE SEGUNDA VOTACIÓN")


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


def aprobaciones(ley):
    return [paso for paso in expediente(ley).get("seguimientos", ()) if APROBACION.search(paso["estado"])]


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


def verificar_votos(ley, paso):
    """Exige un recuento posible, que apruebe lo que el paso da por aprobado y coincida con su detalle.

    Si la fuente no imprime los votos en contra o las abstenciones, el recuento omite esa cifra.
    """
    votos = paso["votos"]
    ajenos = votos.keys() - set(recuentos.SENTIDOS)
    if not APROBACION.search(paso["estado"]):
        raise ValueError(f"recuento en un paso que no es una aprobación en {ley}, {paso['fecha']}: {paso['estado']}")
    if "favor" not in votos or ajenos or any(type(total) is not int or total < 0 for total in votos.values()):
        raise ValueError(f"recuento mal formado en {ley}, {paso['fecha']}: {votos}")
    if sum(votos.values()) > recuentos.numero_legal(ley, paso["fecha"]):
        raise ValueError(f"recuento mayor que el número legal de miembros en {ley}, {paso['fecha']}: {votos}")
    if votos["favor"] <= votos.get("contra", 0):
        raise ValueError(f"recuento contrario a la aprobación en {ley}, {paso['fecha']}: {votos}")
    if not {total for total in votos.values() if total > 1} <= {int(cifra) for cifra in re.findall(r"\d+", paso["detalle"])}:
        raise ValueError(f"recuento distinto de su detalle en {ley}, {paso['fecha']}: {votos}")


def revisar(registros):
    leyes = leyes_modificatorias()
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
            vinculos.verificar(ley, ())
            continue

        if "fuente" in registro:
            verificar_fuente(registro["fuente"])
        numeros = (registro["proyecto"], *registro["acumulados"])
        for numero in numeros:
            proyectos.verificar(numero)
        vinculos.verificar(ley, numeros)
        for paso in registro["seguimientos"]:
            date.fromisoformat(paso["fecha"])
            if "fuente" in paso:
                verificar_fuente(paso["fuente"])
            if "votos" in paso:
                verificar_votos(ley, paso)
        if (leyes[ley] in publicaciones(registro)) == ("diferencia" in registro):
            raise ValueError(f"fecha de publicación sin conciliar entre SPIJ y el Congreso: {ley}")
    return len(registros)
