import re
from datetime import date
from urllib.parse import urlsplit

from leyes import compilacion, normas, proyectos, vinculos
from leyes import votaciones as recuentos
from leyes.corpus import exigir_https, registros

DIRECTORIO = "catalogo/expedientes"
INICIO_DEL_PERIODO = "2021-07-27"
PUBLICADA = "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO"
APROBACION = re.compile(r"\bAPROBAD[OA]\b|^EXONERADO DE SEGUNDA VOTACIÓN")


def catalogo():
    return registros(DIRECTORIO)


def expediente(ley):
    if ley not in catalogo():
        raise ValueError(f"ley sin expediente vinculado: {ley}")
    return catalogo()[ley]


def enlace(ley):
    registro = expediente(ley)
    if "fuente" in registro:
        return registro["fuente"]
    if "proyecto" in registro:
        return proyectos.enlace(proyectos.periodo_de(registro["proyecto"]), registro["proyecto"])
    return None


def actos_modificatorios(clave):
    return {cambio.acto.id: cambio.acto.publicacion.isoformat() for cambio in compilacion.lectura(clave).cambios}


def reunir_publicaciones(por_norma):
    """Give each act its publication date, which must be the same in every text the act modifies."""
    halladas = {}
    for clave, actos in por_norma:
        for acto, publicacion in actos.items():
            anterior, donde = halladas.setdefault(acto, (publicacion, clave))
            if anterior != publicacion:
                raise ValueError(f"{acto} con dos fechas de publicación: {anterior} en {donde}, {publicacion} en {clave}")
    return {acto: publicacion for acto, (publicacion, _) in halladas.items()}


def publicaciones_de_actos():
    return reunir_publicaciones((clave, actos_modificatorios(clave)) for clave in normas.codigos())


def leyes_modificatorias():
    return {acto: publicacion for acto, publicacion in publicaciones_de_actos().items() if acto.startswith("ley-")}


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
    """Exige recuentos posibles y que el último apruebe lo que el paso da por aprobado.

    El último es `votos_finales`, que suma los votos orales, y solo consta si el electrónico no basta para aprobar.
    """
    if not APROBACION.search(paso["estado"]):
        raise ValueError(f"recuento en un paso que no es una aprobación en {ley}, {paso['fecha']}: {paso['estado']}")
    verificar_recuento(ley, paso, paso["votos"])
    if "votos_finales" not in paso:
        if not aprueba(paso["votos"]):
            raise ValueError(f"recuento contrario a la aprobación en {ley}, {paso['fecha']}: {paso['votos']}")
        return

    verificar_recuento(ley, paso, paso["votos_finales"])
    if aprueba(paso["votos"]) or not aprueba(paso["votos_finales"]):
        raise ValueError(f"votos finales que no deciden la aprobación en {ley}, {paso['fecha']}: {paso['votos_finales']}")


def aprueba(votos):
    return votos["favor"] > votos.get("contra", 0)


def verificar_recuento(ley, paso, votos):
    """Exige un recuento bien formado, que quepa en el número legal y coincida con el detalle del paso.

    Si la fuente no imprime los votos en contra o las abstenciones, el recuento omite esa cifra.
    """
    ajenos = votos.keys() - set(recuentos.SENTIDOS)
    if "favor" not in votos or ajenos or any(type(total) is not int or total < 0 for total in votos.values()):
        raise ValueError(f"recuento mal formado en {ley}, {paso['fecha']}: {votos}")
    if sum(votos.values()) > recuentos.numero_legal(ley, paso["fecha"], paso.get("camara")):
        raise ValueError(f"recuento mayor que el número legal de miembros en {ley}, {paso['fecha']}: {votos}")
    if not {total for total in votos.values() if total > 1} <= {int(cifra) for cifra in re.findall(r"\d+", paso["detalle"])}:
        raise ValueError(f"recuento distinto de su detalle en {ley}, {paso['fecha']}: {votos}")


def verificar_brecha(ley, registro):
    """Exige que se explique por qué falta el proyecto y que cada paso conocido cite su propia fuente."""
    brecha = registro.get("brecha")
    if not brecha or not brecha.get("detalle") or not brecha.get("fuentes"):
        raise ValueError(f"ley sin proyecto ni brecha documentada: {ley}")
    for url in brecha["fuentes"]:
        verificar_fuente(url)
    if any("fuente" not in paso for paso in registro["seguimientos"]):
        raise ValueError(f"paso sin fuente en una ley sin proyecto: {ley}")


def verificar_proyectos(registro):
    if "fuente" in registro:
        verificar_fuente(registro["fuente"])
    for numero in numeros(registro):
        proyectos.verificar(numero)


def verificar_pasos(ley, registro, publicacion):
    for paso in registro["seguimientos"]:
        date.fromisoformat(paso["fecha"])
        if "fuente" in paso:
            verificar_fuente(paso["fuente"])
        if "votos" in paso:
            verificar_votos(ley, paso)
        elif "sin_lista" in paso:
            raise ValueError(f"motivo de una lista ausente en un paso sin recuento en {ley}, {paso['fecha']}")
    if publicacion not in publicaciones(registro):
        raise ValueError(f"fecha de publicación sin conciliar entre SPIJ y el Congreso: {ley}")


def numeros(registro):
    if "proyecto" not in registro:
        return ()
    revision = [registro["revision"]] if "revision" in registro else []
    return (registro["proyecto"], *registro["acumulados"], *revision)


def revisar(registros):
    leyes = leyes_modificatorias()
    for ley, registro in registros.items():
        if ley not in leyes:
            raise ValueError(f"expediente de una ley que no modifica ningún código: {ley}")

        if "proyecto" in registro:
            verificar_proyectos(registro)
        else:
            verificar_brecha(ley, registro)
        vinculos.verificar(ley, numeros(registro))
        if "proyecto" in registro or registro["seguimientos"]:
            verificar_pasos(ley, registro, leyes[ley])
    return len(registros)
