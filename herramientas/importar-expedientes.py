import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import expedientes
from leyes.corpus import ROOT, a_json

PROYECTO = re.compile(r"^PROYECTO DE LEY N° (\d{5}/\d{4}-\w+)$", re.MULTILINE)
SEGUIMIENTOS = re.compile(
    r"^SEGUIMIENTOS\n[^\n]*\n(.*?)(?=^PROYECTOS ACUMULADOS|^DOCUMENTACIÓN ANEXA|^ESTUDIO EN COMISIONES)", re.MULTILINE | re.DOTALL
)
ACUMULADOS = re.compile(
    r"^PROYECTOS ACUMULADOS\n(.*?)(?=^DOCUMENTACIÓN ANEXA|^ESTUDIO EN COMISIONES)", re.MULTILINE | re.DOTALL
)
PASO = re.compile(r"^(\d{2}/\d{2}/\d{4})\t([^\t\n]+)", re.MULTILINE)
PUBLICADA = "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO"
LEY = re.compile(r"^(?:LEY\s+N[^\d]{0,6})?(\d{5})\b(?!.*ERRATAS)")


def en_iso(fecha):
    return datetime.strptime(fecha, "%d/%m/%Y").date().isoformat()


def leer_pasos(tabla):
    marcas = list(PASO.finditer(tabla))
    finales = [marca.start() for marca in marcas[1:]] + [len(tabla)]
    for marca, fin in zip(marcas, finales):
        detalle = " · ".join(" ".join(linea.split()) for linea in tabla[marca.end() : fin].splitlines() if linea.strip())
        yield {"fecha": en_iso(marca[1]), "estado": marca[2].strip(), "detalle": detalle}


def leer_expediente(texto):
    proyecto, seguimientos = PROYECTO.search(texto), SEGUIMIENTOS.search(texto)
    if proyecto is None or seguimientos is None:
        raise ValueError("página de expediente incompleta")
    pasos = list(leer_pasos(seguimientos[1]))
    tabla = ACUMULADOS.search(texto)
    acumulados = re.findall(r"^(\d{5}/\d{4}-\w+)\t", tabla[1], re.MULTILINE) if tabla else []
    leyes = {hallazgo[1] for paso in pasos if paso["estado"] == PUBLICADA and (hallazgo := LEY.match(paso["detalle"]))}
    return {"proyecto": proyecto[1], "acumulados": sorted(acumulados), "seguimientos": pasos}, leyes


def reunir(directorio, vinculables):
    porley = {}
    for ruta in sorted(directorio.glob("*.txt")):
        try:
            expediente, leyes = leer_expediente(ruta.read_text(encoding="utf-8"))
        except ValueError as error:
            sys.exit(f"Error: {ruta.name}: {error}")
        for ley in leyes:
            if f"ley-{ley}" in vinculables:
                porley.setdefault(f"ley-{ley}", []).append(expediente)
    return porley


def elegir(hallados):
    return max(hallados, key=lambda expediente: (len(expediente["seguimientos"]), expediente["proyecto"]))


def unir(anterior, hallados):
    principal = anterior or elegir(hallados)
    releido = next((expediente for expediente in hallados if expediente["proyecto"] == principal["proyecto"]), principal)
    vinculados = {
        numero for expediente in (principal, *hallados) for numero in (expediente["proyecto"], *expediente["acumulados"])
    }
    return principal | {
        "acumulados": sorted(vinculados - {principal["proyecto"]}),
        "seguimientos": releido["seguimientos"],
    }


def main():
    analizador = argparse.ArgumentParser(description="Vincular leyes con los expedientes capturados del portal del Congreso.")
    analizador.add_argument("directorio", type=Path, help="Carpeta con el texto de cada página de expediente.")
    directorio = analizador.parse_args().directorio

    anteriores = expedientes.catalogo() if (ROOT / expedientes.ARCHIVO).is_file() else {}
    hallados = reunir(directorio, expedientes.leyes_modificatorias())
    nuevos = {ley: unir(anteriores.get(ley), candidatos) for ley, candidatos in hallados.items()}
    unidos = dict(sorted((anteriores | nuevos).items()))
    (ROOT / expedientes.ARCHIVO).write_text(a_json(unidos), encoding="utf-8")
    cambiados = sum(anteriores.get(ley) != registro for ley, registro in unidos.items())
    print(f"Leyes vinculadas: {len(unidos)}. Cambios: {cambiados}.", file=sys.stderr)


if __name__ == "__main__":
    main()
