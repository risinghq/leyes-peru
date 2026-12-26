"""Escribe las listas de nombres que las actas y el Diario de los Debates imprimen en letra corrida, de 2001 a 2007."""

import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reconocer_nombres import reconocer

from leyes import congresistas, expedientes, hojas
from leyes.votaciones import SENTIDOS, identidad

ENCABEZADO = re.compile(r"congresistas?\s+que\s+(?:(vot\w+)\s+(a\s+favor|en\s+contra)|se\s+abst\w+)\s*:", re.IGNORECASE)
FIN_DE_LISTA = re.compile(r"[.”\"]")
RENGIFO = re.compile(r"(?:(Marciano|Wilmer) Rengifo Ruiz|Rengifo Ruiz \((Marciano|Wilmer)\))")
CABECERA_DE_PAGINA = re.compile(r"^.*(LEGISLATURA ORDINARIA|Diario de los Debates).*$", re.MULTILINE)
# El Diario intercala texto de la otra columna entre las listas de una misma votación.
SEPARACION = 2500
TITULO = 160


def ordenar(texto):
    texto = CABECERA_DE_PAGINA.sub(" ", texto)
    texto = re.sub(r"\xad\s*|(?<=[a-zé])-\s*\n\s*(?=[a-z])", "", texto)
    return re.sub(r"\s+", " ", texto)


def votaciones(texto, miembros):
    """Cada votación nominal del documento: dónde empieza y los nombres que imprime bajo cada sentido."""
    halladas, fin_anterior = [], None
    for encabezado in ENCABEZADO.finditer(texto):
        frase = (encabezado[2] or "abstencion").lower()
        sentido = "favor" if "favor" in frase else "contra" if "contra" in frase else "abstencion"
        fin = FIN_DE_LISTA.search(texto, encabezado.end())
        hasta = fin.start() if fin else len(texto)

        sigue = halladas and encabezado.start() - fin_anterior <= SEPARACION and sentido not in halladas[-1][1]
        if not sigue:
            halladas.append((encabezado.start(), {}))
        halladas[-1][1][sentido] = separar(texto[encabezado.end() : hasta], miembros)
        fin_anterior = hasta
    return halladas


def separar(lista, miembros):
    conocidos = {apellidos(miembro) for miembro in miembros}
    nombres = [nombre.strip() for nombre in re.split(r",| y (?=[A-ZÁÉÍÓÚ])", lista) if nombre.strip()]
    return [completar_inicial(parte) for nombre in nombres for parte in separar_pegados(nombre, conocidos)]


def separar_pegados(nombre, conocidos):
    """Al acta le falta alguna coma: «Villanueva Núñez Yanarico Huanca» son dos congresistas."""
    piezas = nombre.split()
    for corte in range(1, len(piezas)):
        partes = [" ".join(piezas[:corte]), " ".join(piezas[corte:])]
        if all(apellidos(parte) in conocidos for parte in partes):
            return partes
    return [nombre]


def completar_inicial(nombre):
    """Los dos Rengifo Ruiz del período 2001-2006 se distinguen por el nombre de pila, antes o después del apellido."""
    if hallado := RENGIFO.fullmatch(nombre):
        return f"Rengifo Ruiz, {(hallado[1] or hallado[2])[0]}."
    return nombre


def coincide(listas, votos):
    return all(len(listas.get(sentido, ())) == votos.get(sentido, 0) for sentido in SENTIDOS)


def apellidos(nombre):
    return identidad(nombre.partition(",")[0].partition("(")[0])


def identificar(listas, miembros):
    votos, dudas = {}, []
    for sentido, leidos in listas.items():
        for leido, nombre in zip(leidos, reconocer(leidos, miembros)):
            tocayos = [miembro for miembro in miembros if apellidos(miembro) == apellidos(leido)]
            if nombre is None or nombre in votos or (len(tocayos) > 1 and "," not in leido):
                dudas.append(leido)
            else:
                votos[nombre] = sentido
    return votos, dudas


def nombra_el_proyecto(titulo, registro):
    proyectos = [registro.get("proyecto") or "", *registro.get("acumulados", ())]
    numeros = {proyecto.partition("/")[0].lstrip("0") for proyecto in proyectos} - {""}
    return any(re.search(rf"\b{numero}\b", titulo) for numero in numeros)


def elegir(exactas, texto, registro):
    """La votación que suma el recuento; si varias lo suman, la que titula uno de los proyectos de la ley."""
    if len(exactas) > 1:
        exactas = [
            (inicio, listas)
            for inicio, listas in exactas
            if nombra_el_proyecto(texto[max(0, inicio - TITULO) : inicio], registro)
        ]
    return exactas[0] if len(exactas) == 1 else None


def escribir(paso, votos):
    with hojas.ruta(paso).open("w", encoding="utf-8", newline="") as flujo:
        filas = sorted(votos.items(), key=lambda fila: identidad(fila[0]))
        csv.writer(flujo, lineterminator="\n").writerows([("name", "vote"), *filas])


def main():
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("textos", type=Path, help="Carpeta con el texto de cada documento, <documento>.txt.")
    analizador.add_argument("--escribir", action="store_true", help="Escribir las listas; sin esto solo se muestran.")
    opciones = analizador.parse_args()

    catalogo = expedientes.catalogo()
    for ley, paso in hojas.pasos_con_recuento():
        ruta = opciones.textos / f"{hojas.documento(paso['fuente'])}.txt"
        if hojas.tiene_lista(paso) or not ruta.is_file():
            continue
        texto, miembros = ordenar(ruta.read_text(encoding="utf-8")), congresistas.miembros(paso["fecha"])
        todas = votaciones(texto, miembros)
        exactas = [(inicio, listas) for inicio, listas in todas if coincide(listas, paso["votos"])]
        print(f"{hojas.clave(paso)} {ley} {paso['votos']}: {len(exactas)} de {len(todas)} votaciones suman el recuento")
        if not (elegida := elegir(exactas, texto, catalogo[ley])):
            continue

        inicio, listas = elegida
        votos, dudas = identificar(listas, miembros)
        print(f"  «{texto[max(0, inicio - TITULO) : inicio]}» dudas: {dudas}")
        if opciones.escribir and not dudas:
            escribir(paso, votos)


if __name__ == "__main__":
    main()
