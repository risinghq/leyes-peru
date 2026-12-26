import argparse
import json
import re
import sys
from base64 import b64encode
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import expedientes
from leyes.corpus import ROOT, a_json

DOCUMENTO = "https://api.congreso.gob.pe/spley-portal-service/archivo/{}/pdf"
LEY = re.compile(r"^(?:LEY\s+N[^\d]{0,6})?(\d{5})\b(?!.*ERRATAS)")
LIMA = timezone(timedelta(hours=-5))


def enlace(documento):
    return DOCUMENTO.format(b64encode(str(documento["proyectoArchivoId"]).encode()).decode())


def leer_detalle(seguimiento):
    comisiones = (seguimiento["desComisiones"] or "").split(";")
    partes = [*comisiones, *(seguimiento["detalle"] or "").splitlines()]
    return " · ".join(" ".join(parte.split()) for parte in partes if parte.strip())


def leer_paso(seguimiento, recuentos):
    """Un paso del portal. Si ya se leyó el recuento de una de sus hojas de votación, conserva esa lectura."""
    paso = {
        "fecha": datetime.fromisoformat(seguimiento["fecha"]).astimezone(LIMA).date().isoformat(),
        "estado": seguimiento["desEstado"].strip().upper(),
        "detalle": leer_detalle(seguimiento),
    }
    hojas = [enlace(documento) for documento in seguimiento["archivos"] or [] if documento["publico"]]
    if not hojas or not expedientes.APROBACION.search(paso["estado"]):
        return paso
    return paso | next((recuentos[hoja] for hoja in hojas if hoja in recuentos), {"fuente": hojas[0]})


def leer_expediente(datos, recuentos):
    pasos = [leer_paso(seguimiento, recuentos) for seguimiento in datos["seguimientos"]]
    publicaciones = [paso["detalle"] for paso in pasos if paso["estado"] == expedientes.PUBLICADA]
    expediente = {
        "proyecto": datos["general"]["proyectoLey"],
        "acumulados": sorted(acumulado["proyectoLey"] for acumulado in datos["acumulados"] or []),
        "seguimientos": pasos,
    }
    return expediente, {hallazgo[1] for detalle in publicaciones if (hallazgo := LEY.match(detalle))}


def recuentos_leidos(registros):
    """Lo que se leyó en cada hoja de votación: su recuento, el detalle que lo cita y por qué no da nombres."""
    return {
        paso["fuente"]: {campo: paso[campo] for campo in ("detalle", "fuente", "sin_lista", "votos") if campo in paso}
        for registro in registros.values()
        for paso in registro.get("seguimientos", ())
        if "votos" in paso
    }


def reunir(directorio, vinculables, recuentos):
    porley = {}
    for ruta in sorted(directorio.glob("*.json")):
        expediente, leyes = leer_expediente(json.loads(ruta.read_text(encoding="utf-8")), recuentos)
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
    analizador.add_argument("directorio", type=Path, help="Carpeta con los datos de cada expediente.")
    directorio = analizador.parse_args().directorio

    anteriores = expedientes.catalogo() if (ROOT / expedientes.ARCHIVO).is_file() else {}
    hallados = reunir(directorio, expedientes.leyes_modificatorias(), recuentos_leidos(anteriores))
    nuevos = {ley: unir(anteriores.get(ley), candidatos) for ley, candidatos in hallados.items()}
    unidos = dict(sorted((anteriores | nuevos).items()))
    (ROOT / expedientes.ARCHIVO).write_text(a_json(unidos), encoding="utf-8")
    cambiados = sum(anteriores.get(ley) != registro for ley, registro in unidos.items())
    print(f"Leyes vinculadas: {len(unidos)}. Cambios: {cambiados}.", file=sys.stderr)


if __name__ == "__main__":
    main()
