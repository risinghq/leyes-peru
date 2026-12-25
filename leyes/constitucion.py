import re
from datetime import date

from leyes import compilacion, spij
from leyes.compilacion import CONSTITUCION
from leyes.corpus import ROOT, a_json, exigir_https, leer_json

VERSIONES = "versiones/constitucion/1993"
VIGENTE = "normas/constitucion/1993"
CARPETAS = {
    "articulo": "articulos",
    "disposicion": "disposiciones",
    "nivel": "niveles",
    "seccion": "secciones",
}
UNIDAD = re.compile(r"[0-9a-z]+(?:-[0-9a-zA-Z]+)*")


def texto_de(encabezado, cuerpo):
    return f"# {encabezado}\n\n{cuerpo}\n"


def texto_derogado(encabezado, entrada):
    return texto_de(encabezado, f'Derogado desde {entrada["desde"]} por [{entrada["actos"][-1]}]({entrada["fuente"]}).')


def entradas(norma, unidad, base):
    resultado = []
    for posicion, version in enumerate(spij.versiones(unidad)):
        entrada = {"desde": version["desde"], "actos": version["actos"]}
        if not version["texto"]:
            entrada["estado"] = "derogado"
        elif posicion == 0 and version["desde"] > base:
            entrada["estado"] = "incorporado"
        evidencia = compilacion.evidencia(norma, unidad, version)
        entrada |= compilacion.procedencia(version["actos"][-1], CONSTITUCION, evidencia) | {"evidencia": evidencia}
        resultado.append((entrada, version["texto"]))
    return resultado


def derivar():
    norma = compilacion.lectura(CONSTITUCION)
    if norma.pendientes:
        raise ValueError(f"la Constitución conserva anotaciones sin resolver: {norma.pendientes[0]}")

    base = compilacion.instrumento(CONSTITUCION)["desde"]
    archivos = {}
    for unidad in norma.unidades:
        encabezado = compilacion.titulo(unidad)
        historia = entradas(norma, unidad, base)
        carpeta = f"{VERSIONES}/{unidad.id}"
        indice = {"titulo": encabezado, "clase": unidad.clase, "versiones": [entrada for entrada, _ in historia]}
        archivos[f"{carpeta}/indice.json"] = a_json(indice)
        for entrada, cuerpo in historia:
            if cuerpo:
                archivos[f'{carpeta}/{entrada["desde"]}.md'] = texto_de(encabezado, cuerpo)
        archivos[f"{VIGENTE}/{CARPETAS[unidad.clase]}/{unidad.id}.md"] = proyectar(encabezado, *historia[-1])
    archivos[f"{VERSIONES}/orden.json"] = a_json([unidad.id for unidad in norma.unidades])
    return archivos


def proyectar(encabezado, entrada, cuerpo):
    return texto_de(encabezado, cuerpo) if cuerpo else texto_derogado(encabezado, entrada)


def archivados():
    return {
        str(ruta.relative_to(ROOT))
        for carpeta in (VERSIONES, VIGENTE)
        for ruta in (ROOT / carpeta).rglob("*")
        if ruta.is_file()
    }


def construir():
    archivos = derivar()
    for sobrante in archivados() - archivos.keys():
        (ROOT / sobrante).unlink()
    cambiados = 0
    for nombre, contenido in archivos.items():
        ruta = ROOT / nombre
        if ruta.is_file() and ruta.read_text(encoding="utf-8") == contenido:
            continue
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(contenido, encoding="utf-8")
        cambiados += 1
    return len(archivos), cambiados


def revisar():
    archivos = derivar()
    if archivados() != archivos.keys():
        raise ValueError(f"archivos ajenos a la compilación: {sorted(archivados() ^ archivos.keys())[:5]}")
    for nombre, contenido in archivos.items():
        if (ROOT / nombre).read_text(encoding="utf-8") != contenido:
            raise ValueError(f"el archivo no se reproduce desde la captura: {nombre}")
    for unidad in orden():
        revisar_versiones(unidad)
    return len(orden()), sum(len(historia(unidad)["versiones"]) for unidad in orden())


def revisar_versiones(unidad):
    fechas = []
    for entrada in historia(unidad)["versiones"]:
        exigir_https(entrada["fuente"])
        fechas.append(date.fromisoformat(entrada["desde"]))
        for clave in entrada["actos"]:
            if entrada["desde"] <= compilacion.actos()[clave]["publicacion"]:
                raise ValueError(f"vigencia anterior a la publicación: {unidad} desde {entrada['desde']}")
    if not fechas or fechas != sorted(set(fechas)):
        raise ValueError(f"fechas vacías, duplicadas o fuera de orden: {unidad}")


def orden():
    return leer_json(f"{VERSIONES}/orden.json")


def historia(unidad):
    if not UNIDAD.fullmatch(unidad):
        raise ValueError(f"identificador de artículo inválido: {unidad}")
    if not (ROOT / VERSIONES / unidad / "indice.json").is_file():
        raise ValueError(f"artículo fuera de la cobertura: {unidad}")
    return leer_json(f"{VERSIONES}/{unidad}/indice.json")


def texto_en(unidad, dia):
    registro = historia(unidad)
    entrada = compilacion.version_en(registro["versiones"], dia)
    if entrada is None:
        return None, None
    if entrada.get("estado") == "derogado":
        return entrada, texto_derogado(registro["titulo"], entrada)
    ruta = ROOT / VERSIONES / unidad / f'{entrada["desde"]}.md'
    return entrada, ruta.read_text(encoding="utf-8")


def textos_vigentes(dia):
    for unidad in orden():
        entrada, texto = texto_en(unidad, dia)
        if entrada is not None and entrada.get("estado") != "derogado":
            yield unidad, texto


def unidades_del_acto(acto):
    for unidad in orden():
        for entrada in historia(unidad)["versiones"]:
            if acto in entrada["actos"]:
                yield unidad, entrada
