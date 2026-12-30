"""Vigencia de una norma que comenzó en fechas distintas según el distrito judicial.

Las versiones de un artículo dicen cuál era su texto. El calendario dice dónde se
aplicaba ese texto en una fecha.
"""

from leyes import carpeta
from leyes.corpus import exigir_https


def tiene_calendario(clave):
    return carpeta.leer(clave, "calendario") is not None


def calendario(clave):
    if not tiene_calendario(clave):
        raise ValueError(f"la norma no tiene un calendario por distrito judicial: {clave}")
    return carpeta.leer(clave, "calendario")


def buscar_distrito(clave, nombre):
    distritos = calendario(clave)["distritos"]
    for distrito in distritos:
        nombres = [distrito["nombre"], *distrito.get("otros_nombres", ())]
        if nombre.casefold() in (conocido.casefold() for conocido in nombres):
            return distrito
    conocidos = ", ".join(sorted(distrito["nombre"] for distrito in distritos))
    raise ValueError(f"distrito judicial desconocido: {nombre}. Son: {conocidos}")


def adelantos_en(clave, unidad, dia):
    """Las leyes que ya aplicaban la unidad en todo el país en esa fecha."""
    return [
        adelanto for adelanto in calendario(clave)["adelantos"]
        if unidad in adelanto["unidades"] and adelanto["desde"] <= dia < adelanto.get("hasta", "9999")
    ]


def materias_en(clave, distrito, dia):
    for materia in calendario(clave)["materias"]:
        desde = materia["desde"].get(distrito["nombre"], materia["demas"])
        if desde <= dia:
            yield materia | {"desde": desde}


def avisos(clave, unidad, dia, nombre=None):
    if nombre is None and not tiene_calendario(clave):
        return
    distrito = nombre and buscar_distrito(clave, nombre)
    distritos = calendario(clave)["distritos"]
    vigentes = [registro for registro in distritos if registro["desde"] <= dia]

    if distrito in vigentes:
        yield f'La norma rige en {distrito["nombre"]} desde {distrito["desde"]}, por {distrito["acto"]}: {distrito["fuente"]}'
    if distrito in vigentes or len(vigentes) == len(distritos):
        return

    adelantos = adelantos_en(clave, unidad, dia)
    for adelanto in adelantos:
        alcance = f', {adelanto["alcance"]}' if "alcance" in adelanto else ""
        yield f'El artículo se aplicaba en todo el país desde {adelanto["desde"]}{alcance}, por {adelanto["acto"]}: {adelanto["fuente"]}'
    if any("alcance" not in adelanto for adelanto in adelantos):
        return

    if distrito is None:
        yield (
            f"En esta fecha la norma regía en {len(vigentes)} de {len(distritos)} distritos judiciales. "
            "Indique uno con --distrito."
        )
        return
    yield (
        f'En esta fecha la norma todavía no regía en {distrito["nombre"]}. '
        f'Rige allí desde {distrito["desde"]}, por {distrito["acto"]}: {distrito["fuente"]}'
    )
    for materia in materias_en(clave, distrito, dia):
        yield f'Se aplicaba {materia["alcance"]} desde {materia["desde"]}, por {materia["acto"]}: {materia["fuente"]}'


def lista(clave):
    for distrito in calendario(clave)["distritos"]:
        yield distrito["desde"], distrito["nombre"], distrito["acto"], distrito["fuente"], distrito.get("nota", "")


def revisar(clave, unidades):
    """Comprueba el calendario de la norma. Devuelve el número de distritos."""
    if not tiene_calendario(clave):
        return 0
    registro = calendario(clave)
    nombres = [distrito["nombre"] for distrito in registro["distritos"]]
    if len(set(nombres)) != len(nombres):
        raise ValueError(f"distritos repetidos en el calendario de {clave}")

    for entrada in (*registro["distritos"], *registro["materias"], *registro["adelantos"]):
        exigir_https(entrada["fuente"])
    for materia in registro["materias"]:
        if ajenos := set(materia["desde"]) - set(nombres):
            raise ValueError(f"distritos desconocidos en el calendario de {clave}: {sorted(ajenos)}")
    for adelanto in registro["adelantos"]:
        if ajenas := set(adelanto["unidades"]) - set(unidades):
            raise ValueError(f"artículos desconocidos en el calendario de {clave}: {sorted(ajenas)}")
    return len(nombres)
