import csv
from collections import Counter
from datetime import date
from functools import cache

from leyes.corpus import ROOT, exigir_https, plano, registros

CAMPOS = {
    "fecha", "organo", "sesion", "etapa", "texto", "resultado", "fuente",
    "recuentos", "nominal", "constancias", "brecha", "camara",
}
METODOS = {"texto del Diario", "llamado oral transcrito en el Diario", "OCR", "lectura visual"}
RESULTADOS = {"aprobado", "rechazado", "no alcanzó la votación requerida"}
RONDAS = {"primera votación", "segunda votación", "votación previa al referéndum"}
ETAPAS = RONDAS | {"cuestión previa", "reconsideración", "remisión a referéndum", "acuerdo de trámite"}
SENTIDOS = ("favor", "contra", "abstencion")
ROTULOS = {"favor": "a favor", "contra": "en contra", "abstencion": "de abstención"}
# Hasta 1992 el tope es el de la cámara mayor, la de Diputados.
NUMERO_LEGAL = (("1992-12-30", 180), ("1995-07-26", 80), ("2011-07-26", 120), ("2026-07-26", 130))
BICAMERAL = NUMERO_LEGAL[-1][0]
MIEMBROS_DE_CAMARA = {"D": 130, "S": 60}


@cache
def catalogo():
    return registros("votaciones")


def votacion(clave):
    if clave not in catalogo():
        raise ValueError(f"votación fuera de la cobertura: {clave}")
    return catalogo()[clave]


def lista(clave):
    ruta = ROOT / "votaciones" / f"{clave}.csv"
    with ruta.open(encoding="utf-8", newline="") as flujo:
        lector = csv.DictReader(flujo)
        if lector.fieldnames != ["name", "vote"]:
            raise ValueError(f"encabezado nominal inválido: {ruta.name}")
        return [(fila["name"].strip(), fila["vote"]) for fila in lector]


def identidad(nombre):
    return " ".join(plano(nombre).replace(",", " ").split())


def palabras(nombre):
    return set(identidad(nombre).split())


def constancias(registro):
    for sentido in SENTIDOS:
        for nombre in registro.get("constancias", {}).get(sentido, ()):
            yield nombre, sentido


def votos_de(congresista):
    buscado = palabras(congresista)
    for clave, registro in catalogo().items():
        votos = [(*voto, "registro") for voto in lista(clave)] if "nominal" in registro else []
        votos += [(*voto, "constancia") for voto in constancias(registro)]
        for nombre, voto, origen in votos:
            if buscado <= palabras(nombre):
                yield clave, registro, nombre, voto, origen


def titular(clave, nombre, miembros):
    if identidad(nombre) in miembros:
        return identidad(nombre)

    coincidentes = [miembro for miembro in miembros if palabras(nombre) <= palabras(miembro)]
    if len(coincidentes) > 1:
        raise ValueError(f"constancia que corresponde a varios miembros de la lista: {clave}, {nombre}")
    return coincidentes[0] if coincidentes else identidad(nombre)


def votos_finales(clave):
    votos = {identidad(nombre): voto for nombre, voto in lista(clave)}
    miembros = tuple(votos)
    for nombre, voto in constancias(votacion(clave)):
        votos[titular(clave, nombre, miembros)] = voto
    return Counter(votos.values())


def recuento_que_rige(registro):
    return next((recuento for recuento in registro.get("recuentos", ()) if recuento.get("rige")), None)


def favorables(clave):
    registro = votacion(clave)
    if recuento_que_rige(registro):
        return recuento_que_rige(registro)["favor"]
    if "nominal" in registro:
        return votos_finales(clave)["favor"]
    return max((recuento["favor"] for recuento in registro.get("recuentos", ())), default=None)


def camaras_en(fecha):
    """Las cámaras que deben aprobar una reforma votada en FECHA. El Congreso de una sola cámara no se nombra."""
    return tuple(MIEMBROS_DE_CAMARA) if fecha >= BICAMERAL else (None,)


def numero_legal(clave, fecha, camara=None):
    if camara:
        return MIEMBROS_DE_CAMARA[camara]
    for limite, total in NUMERO_LEGAL:
        if fecha < limite:
            return total
    raise ValueError(f"número legal de miembros sin registrar para la votación {clave}, del {fecha}")


def votos_exigidos(clave, registro):
    if registro["etapa"] not in RONDAS:
        return None
    miembros = numero_legal(clave, registro["fecha"], registro.get("camara"))
    if registro["etapa"] == "votación previa al referéndum":
        return miembros // 2 + 1
    return miembros * 2 // 3 + 1


def revisar_forma(clave, registro):
    if registro.keys() - CAMPOS:
        raise ValueError(f"campos desconocidos en la votación {clave}: {sorted(registro.keys() - CAMPOS)}")
    date.fromisoformat(registro["fecha"])
    if registro["fecha"] not in clave:
        raise ValueError(f"la fecha no coincide con el identificador: {clave}")
    if registro.get("camara") not in camaras_en(registro["fecha"]):
        raise ValueError(f"cámara ausente o impropia de la fecha en la votación {clave}: {registro.get('camara')}")
    if registro["etapa"] not in ETAPAS or registro["resultado"] not in RESULTADOS:
        raise ValueError(f"etapa o resultado desconocido: {clave}")
    if "nominal" not in registro and not registro.get("brecha"):
        raise ValueError(f"votación sin lista nominal y sin brecha declarada: {clave}")


def revisar_fuentes(registro):
    exigir_https(registro["fuente"])
    for recuento in registro.get("recuentos", ()):
        exigir_https(recuento["fuente"])
    for parte in ("nominal", "constancias"):
        if parte in registro:
            exigir_https(registro[parte]["fuente"])


def revisar_lista(clave, registro):
    nominal = registro["nominal"]
    filas = lista(clave)
    if nominal.get("metodo") not in METODOS:
        raise ValueError(f"método de lectura desconocido: {clave}")
    if any(voto not in SENTIDOS or not nombre for nombre, voto in filas):
        raise ValueError(f"nombre vacío o voto desconocido: {clave}")

    explicada = "diferencia" in nominal
    if len({identidad(nombre) for nombre, _ in filas}) != len(filas) and not explicada:
        raise ValueError(f"nombres duplicados: {clave}")
    if Counter(voto for _, voto in filas) != Counter(nominal["recuento"]):
        raise ValueError(f"el recuento nominal no coincide: {clave}")
    if not coincide_con_un_recuento(registro) and not explicada:
        raise ValueError(f"la lista no coincide con ningún recuento anunciado ni explica la diferencia: {clave}")
    return len(filas)


def coincide_con_un_recuento(registro):
    propio = [registro["nominal"]["recuento"].get(sentido, 0) for sentido in SENTIDOS]
    return any(
        [recuento.get(sentido, 0) for sentido in SENTIDOS] == propio for recuento in registro.get("recuentos", ())
    )


def revisar_recuento_que_rige(clave, registro):
    marcas = [recuento["rige"] for recuento in registro.get("recuentos", ()) if "rige" in recuento]
    if not marcas:
        return
    if marcas != [True]:
        raise ValueError(f"solo un recuento puede regir, marcado con true: {clave}")
    if "diferencia" not in registro.get("nominal", {}):
        raise ValueError(f"un recuento solo rige si la lista nominal explica su diferencia: {clave}")

    rige, reunidos = recuento_que_rige(registro), votos_finales(clave)
    totales = [rige.get(sentido, -1) for sentido in SENTIDOS]
    if sum(totales) <= reunidos.total() or any(
        total < reunidos[sentido] for sentido, total in zip(SENTIDOS, totales)
    ):
        raise ValueError(f"el recuento que rige no completa la lista nominal y sus constancias: {clave}")


def revisar_umbral(clave, registro):
    exigidos, reunidos = votos_exigidos(clave, registro), favorables(clave)
    if exigidos is None or reunidos is None:
        return
    if (registro["resultado"] == "aprobado") != (reunidos >= exigidos):
        raise ValueError(f"resultado incompatible con los votos: {clave}, {reunidos} de {exigidos} exigidos")


def revisar(leyes_ordinarias=frozenset()):
    individuales = 0
    for clave, registro in catalogo().items():
        revisar_forma(clave, registro)
        revisar_fuentes(registro)
        if "nominal" in registro:
            individuales += revisar_lista(clave, registro)
        revisar_recuento_que_rige(clave, registro)
        if clave not in leyes_ordinarias:
            revisar_umbral(clave, registro)
    listas = {ruta.stem for ruta in (ROOT / "votaciones").glob("*.csv")}
    previstas = {clave for clave, registro in catalogo().items() if "nominal" in registro}
    if listas != previstas:
        raise ValueError(f"listas nominales sin registro: {sorted(listas ^ previstas)}")
    return len(catalogo()), len(listas), individuales
