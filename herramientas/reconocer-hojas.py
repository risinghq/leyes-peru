"""Lee con tesseract las hojas de votación en PDF y deja las palabras que halla para leer-hojas.py.

Uso: python3 herramientas/reconocer-hojas.py --pendientes
     python3 herramientas/reconocer-hojas.py PDFS LECTURAS [--ppp 400]

--pendientes imprime "DOCUMENTO URL" por cada hoja que falta leer. Descarga cada
URL como PDFS/DOCUMENTO.pdf desde una red a la que responda el Congreso. La
lectura de cada página queda en LECTURAS/DOCUMENTO-PÁGINA.tsv. Las páginas ya
leídas no se repiten: usa otra carpeta de LECTURAS para leer con otros --ppp.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from leyes import hojas


def pendientes():
    fuentes = (paso["fuente"].partition("#")[0] for _, paso in hojas.pasos_sin_lista())
    return {hojas.documento(fuente): fuente for fuente in fuentes if fuente.lower().endswith((".pdf", "/pdf"))}


def paginas(pdf):
    ficha = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout
    return range(1, int(re.search(r"^Pages:\s+(\d+)", ficha, re.MULTILINE)[1]) + 1)


def reconocer(pdf, pagina, lecturas, ppp):
    lectura = lecturas / f"{pdf.stem}-{pagina}.tsv"
    if lectura.exists():
        return

    with tempfile.TemporaryDirectory() as temporal:
        hoja = Path(temporal) / "hoja"
        recorte = ["-f", str(pagina), "-l", str(pagina), "-singlefile"]
        subprocess.run(["pdftoppm", "-r", str(ppp), "-gray", "-png", *recorte, pdf, hoja], check=True)
        # Cada tesseract usa un solo hilo: las páginas ya se leen en paralelo.
        subprocess.run(
            ["tesseract", hoja.with_suffix(".png"), hoja, "-l", "spa", "--psm", "6", "tsv"],
            env=os.environ | {"OMP_THREAD_LIMIT": "1"},
            stderr=subprocess.DEVNULL,
            check=True,
        )

        # La lectura recibe su nombre solo cuando está completa: así una interrupción no deja una a medias.
        parcial = lectura.with_suffix(".parcial")
        shutil.copyfile(hoja.with_suffix(".tsv"), parcial)
        parcial.replace(lectura)


def main():
    analizador = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    analizador.add_argument("pdfs", type=Path, nargs="?")
    analizador.add_argument("lecturas", type=Path, nargs="?")
    analizador.add_argument("--pendientes", action="store_true")
    analizador.add_argument("--ppp", type=int, default=300, help="Puntos por pulgada de la imagen de cada página.")
    opciones = analizador.parse_args()

    if opciones.pendientes:
        for documento, fuente in pendientes().items():
            print(documento, fuente)
        return
    if opciones.lecturas is None:
        analizador.error("faltan PDFS y LECTURAS, o --pendientes")

    opciones.lecturas.mkdir(parents=True, exist_ok=True)
    hojas_en_pdf = [(pdf, pagina) for pdf in sorted(opciones.pdfs.glob("*.pdf")) for pagina in paginas(pdf)]
    with ThreadPoolExecutor(os.cpu_count()) as lectores:
        list(lectores.map(lambda hoja: reconocer(*hoja, opciones.lecturas, opciones.ppp), hojas_en_pdf))
    print(f"{len(hojas_en_pdf)} páginas leídas", file=sys.stderr)


if __name__ == "__main__":
    main()
