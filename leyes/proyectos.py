import csv
import re
from collections import Counter
from datetime import date
from functools import cache

from leyes.corpus import ROOT, exigir_https, leer_json, plano, registros

CAMPOS = ("proyecto", "presentacion", "estado", "titulo")
CAMPOS_DE_INDICE = (*CAMPOS, "autores", "fecha_impresa", "pagina")
IDENTIFICADOR = re.compile(r"(\d{5})(?:/(\d{4})|-(\d{4})-\d{4})-[A-Z]+")
# Los registros antiguos imprimen el número solo, o con un sufijo incompleto.
IMPRESO = re.compile(r"(\d{5})(?:[/-].*)?")
# Los índices de 1980 a 1992 numeran por cámara, con copias, prefijos, números de oficio
# (64/81-CD-SEN) y proyectos sin número (SN).
DE_INDICE = re.compile(r"(?:SN|[A-Z]+/\d+|\d+(?:-[A-Z])?/\d\d-[A-Za-z.-]+|\d{5}(?:-\d+|[A-Z])?)/(\d{4})-[SD]")
PORTAL = "https://wb2server.congreso.gob.pe/spley-portal/#"
CAMARAS = {"C": "Congreso", "S": "Senado", "D": "Cámara de Diputados"}
RUTAS = {"C": "congreso", "S": "senado", "D": "diputados"}
# Desde 2026 cada cámara numera sus proyectos. Los del Congreso en pleno y los anteriores llevan otros sufijos.
SUFIJOS = {"S": "S", "CD": "D"}


def catalogo():
    return leer_json("catalogo/proyectos.json")


def periodos():
    return catalogo()["periodos"]


def periodo(clave):
    if clave not in periodos():
        raise ValueError(f"período fuera de la cobertura: {clave}")
    return periodos()[clave]


def es_indice(camara):
    """Un índice del Archivo solo lista los expedientes que conserva y no indica su resultado."""
    return "indice" in camara


def periodos_con_registro():
    """Los períodos cuyo registro sirve para confirmar un número de proyecto."""
    return [clave for clave, datos in periodos().items() if not any(map(es_indice, datos["camaras"].values()))]


def leer_registro(ruta, campos=CAMPOS):
    with ruta.open(encoding="utf-8", newline="") as flujo:
        lector = csv.DictReader(flujo)
        if tuple(lector.fieldnames or ()) != campos:
            raise ValueError(f"encabezado de registro inválido: {ruta.name}")
        yield from lector


def filas(clave):
    for codigo, camara in periodo(clave)["camaras"].items():
        campos = CAMPOS_DE_INDICE if es_indice(camara) else CAMPOS
        for fila in leer_registro(ROOT / camara["archivo"], campos):
            yield codigo, fila


def disposicion(estado):
    for clase, estados in catalogo()["disposiciones"].items():
        if estado in estados:
            return clase
    raise ValueError(f"estado de proyecto sin clasificar: {estado}")


def numero(proyecto):
    hallazgo = IDENTIFICADOR.fullmatch(proyecto)
    if hallazgo is None:
        raise ValueError(f"número de proyecto inválido: {proyecto}")
    return int(hallazgo[1])


def anio_de(proyecto):
    hallazgo = IDENTIFICADOR.fullmatch(proyecto)
    if not hallazgo:
        raise ValueError(f"identificador de proyecto inválido: {proyecto}")
    return int(hallazgo[2] or hallazgo[3])


def numero_impreso(proyecto):
    return int(IMPRESO.fullmatch(proyecto)[1])


def camara_de(proyecto):
    return SUFIJOS.get(proyecto.rpartition("-")[2], "C")


def enlace_del_portal(clave, camara, numero):
    return f"{PORTAL}/{RUTAS[camara]}/expediente/{clave}/{numero}"


def enlace(clave, proyecto):
    if "pagina" in periodo(clave):
        return f"{periodo(clave)['pagina']}{numero_impreso(proyecto):05d}"
    return enlace_del_portal(clave, camara_de(proyecto), numero(proyecto))


def enlace_de_fila(clave, codigo, fila):
    camara = periodo(clave)["camaras"][codigo]
    if es_indice(camara):
        return f"{camara['indice']}#page={fila['pagina']}"
    return enlace(clave, fila["proyecto"])


def buscar(consulta="", estado=None, clase=None, clave=None):
    if clase is not None and clase not in catalogo()["disposiciones"]:
        raise ValueError(f"disposición desconocida: {clase}. Opciones: {', '.join(catalogo()['disposiciones'])}")

    aguja = plano(consulta)
    for elegido in [clave] if clave else periodos():
        for codigo, fila in filas(elegido):
            if estado and fila["estado"].casefold() != estado.casefold():
                continue
            if clase and disposicion(fila["estado"]) != clase:
                continue
            if aguja in plano(f'{fila["proyecto"]} {fila["titulo"]}'):
                yield elegido, codigo, fila


@cache
def por_numero(clave, camara="C"):
    return {
        numero_impreso(fila["proyecto"]): fila
        for codigo, fila in filas(clave)
        if codigo == camara and not de_otro_periodo(fila["proyecto"], clave)
    }


def de_otro_periodo(impreso, clave):
    """El registro de 2006 imprime 44 proyectos de 2011 en lugar de los suyos."""
    return bool(IDENTIFICADOR.fullmatch(impreso)) and periodo_de(impreso) != clave


def periodo_de(proyecto):
    """El período del Congreso que numeró el proyecto, o None si no tiene registro."""
    # El Congreso Constituyente siguió con su propia numeración hasta julio de 1995, cuando empezó otro período.
    if proyecto.endswith("-CCD"):
        return None
    return periodo_del_anio(anio_de(proyecto))


def periodo_del_anio(anio):
    return max((clave for clave in periodos_con_registro() if int(clave) <= anio), default=None)


def anios_posibles(presentacion):
    # El año del número es el primero de la legislatura, que empieza entre fines de julio y agosto.
    dia = date.fromisoformat(presentacion)
    if (7, 20) <= (dia.month, dia.day) <= (8, 15):
        return {dia.year - 1, dia.year}
    return {dia.year if dia.month >= 8 else dia.year - 1}


def verificar(proyecto):
    """Rechaza un número que el registro de su Congreso no tiene o contradice."""
    clave = periodo_de(proyecto)
    if clave is not None and proyecto not in periodo(clave).get("leidos", {}):
        contrastar(proyecto, clave)


def contrastar(proyecto, clave):
    fila = por_numero(clave, camara_de(proyecto)).get(numero(proyecto))
    if fila is None:
        raise ValueError(f"proyecto ausente del registro {clave}: {proyecto}")
    impreso = fila["proyecto"]
    if IDENTIFICADOR.fullmatch(impreso):
        if impreso != proyecto:
            raise ValueError(f"proyecto distinto del registro {clave}: {proyecto}, impreso {impreso}")
    elif anio_de(proyecto) not in anios_posibles(fila["presentacion"]):
        raise ValueError(f"año de proyecto contrario a su presentación el {fila['presentacion']}: {proyecto}")


def fichas():
    return registros("proyectos")


def ficha(clave):
    if clave not in fichas():
        raise ValueError(f"expediente fuera de la cobertura: {clave}")
    return fichas()[clave]


def recuento(clave):
    cuentas = {codigo: Counter() for codigo in periodo(clave)["camaras"]}
    for codigo, fila in filas(clave):
        cuentas[codigo][disposicion(fila["estado"])] += 1
    return cuentas


def comparar(anteriores, nuevas):
    viejas = {fila["proyecto"]: fila for fila in anteriores}
    recientes = {fila["proyecto"]: fila for fila in nuevas}
    ausentes = sorted(viejas.keys() - recientes.keys())
    if ausentes:
        raise ValueError(f"la captura omite proyectos ya registrados: {ausentes[:5]}")

    for clave, fila in recientes.items():
        anterior = viejas.get(clave)
        if anterior is None:
            yield clave, "nuevo", "", fila["estado"]
            continue
        for campo in CAMPOS[1:]:
            if anterior[campo] != fila[campo]:
                yield clave, campo, anterior[campo], fila[campo]


def revisar_leidos(clave):
    """Exige que cada número leído en el propio proyecto falte en el registro o lo contradiga."""
    for proyecto, fuente in periodo(clave).get("leidos", {}).items():
        exigir_https(fuente)
        try:
            contrastar(proyecto, clave)
        except ValueError:
            continue
        raise ValueError(f"proyecto leído que el registro {clave} ya confirma: {proyecto}")


def revisar_registros():
    exigir_https(catalogo()["fuente"])
    for clave, captura in periodos().items():
        revisar_leidos(clave)
        for codigo, camara in captura["camaras"].items():
            date.fromisoformat(camara["captura"])
            if es_indice(camara):
                exigir_https(camara["indice"])
                total = revisar_indice(ROOT / camara["archivo"], clave)
            else:
                total = revisar_registro(ROOT / camara["archivo"], historico="vista" in captura)
            if total != camara["registros"]:
                raise ValueError(f"total de proyectos distinto del publicado para {clave}, {CAMARAS[codigo]}")
            yield clave, CAMARAS[codigo], total


def revisar_registro(ruta, historico):
    vistos = set()
    for fila in leer_registro(ruta):
        proyecto = fila["proyecto"]
        date.fromisoformat(fila["presentacion"])
        disposicion(fila["estado"])
        forma = IMPRESO if historico else IDENTIFICADOR
        sin_titulo = not fila["titulo"] and not historico
        if not forma.fullmatch(proyecto) or proyecto in vistos or sin_titulo:
            raise ValueError(f"registro de proyecto incompleto o duplicado: {proyecto}")
        vistos.add(proyecto)
    return len(vistos)


def revisar_indice(ruta, clave):
    """Cuenta las filas de un índice, que repite números y deja celdas vacías."""
    total = 0
    for fila in leer_registro(ruta, CAMPOS_DE_INDICE):
        disposicion(fila["estado"])
        if fila["presentacion"]:
            date.fromisoformat(fila["presentacion"])
        for proyecto in fila["proyecto"].split(","):
            forma = DE_INDICE.fullmatch(proyecto)
            if forma is None or forma[1] != clave:
                raise ValueError(f"número inválido en el índice {ruta.name}: {proyecto}")
        total += 1
    return total


def revisar_fichas(votaciones):
    for clave, expediente in fichas().items():
        exigir_https(expediente["fuente"])
        for votacion in expediente.get("votaciones", ()):
            if votacion not in votaciones:
                raise ValueError(f"votación sin registro en el proyecto {clave}: {votacion}")
        presentacion, resultado = expediente["presentacion"], expediente["resultado_fecha"]
        if None in (presentacion, resultado) and not expediente.get("brechas"):
            raise ValueError(f"proyecto sin fecha y sin brecha declarada: {clave}")
        if presentacion and resultado and date.fromisoformat(resultado) < date.fromisoformat(presentacion):
            raise ValueError(f"resultado anterior a la presentación del proyecto: {clave}")
    return len(fichas())
