import argparse
import subprocess
from pathlib import Path


def columna(pdf, pagina, inicio, ancho):
    texto = subprocess.run(
        [
            "pdftotext", "-f", str(pagina), "-l", str(pagina),
            "-x", str(inicio), "-W", str(ancho), "-y", "70", "-H", "696",
            "-layout", "-nopgbrk", str(pdf), "-",
        ],
        check=True, capture_output=True, text=True,
    ).stdout
    return "\n".join(linea.strip() for linea in texto.splitlines()).strip()


def decreto(pdf):
    promulgacion = columna(pdf, 17, 0, 244) + "\n" + columna(pdf, 17, 244, 245)
    _, cuerpo = promulgacion.split("DECRETO LEGISLATIVO\nNº 295", 1)
    return "DECRETO LEGISLATIVO N.° 295" + cuerpo.split("LEY N° 23403", 1)[0].rstrip()


def codigo(pdf):
    partes = [decreto(pdf)]
    for pagina in range(19, 182):
        izquierda = columna(pdf, pagina, 0, 244)
        if pagina == 19:
            _, inicio = izquierda.rsplit("TÍTULO PRELIMINAR", 1)
            izquierda = "TÍTULO PRELIMINAR" + inicio
        partes.append(izquierda)
        if pagina != 181:
            partes.append(columna(pdf, pagina, 244, 245))
    return "\n".join(partes) + "\n"


def main():
    argumentos = argparse.ArgumentParser(description="Transcribir la edición de El Peruano del Código Civil del 23 de enero de 2025.")
    argumentos.add_argument("pdf", type=Path)
    argumentos.add_argument("destino", type=Path)
    opciones = argumentos.parse_args()
    opciones.destino.write_text(codigo(opciones.pdf), encoding="utf-8")


if __name__ == "__main__":
    main()
