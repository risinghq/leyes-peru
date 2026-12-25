import argparse
import subprocess
from pathlib import Path


def columna(pdf, pagina, inicio, ancho, alto=696):
    texto = subprocess.run(
        [
            "pdftotext", "-f", str(pagina), "-l", str(pagina),
            "-x", str(inicio), "-W", str(ancho), "-y", "70", "-H", str(alto),
            "-layout", "-nopgbrk", str(pdf), "-",
        ],
        check=True, capture_output=True, text=True,
    ).stdout
    return "\n".join(linea.strip() for linea in texto.splitlines()).strip()


def decreto(pdf):
    promulgacion = columna(pdf, 17, 0, 244) + "\n" + columna(pdf, 17, 244, 245)
    _, cuerpo = promulgacion.split("DECRETO LEGISLATIVO\nNº 295", 1)
    return "DECRETO LEGISLATIVO N.° 295" + cuerpo.split("LEY N° 23403", 1)[0].rstrip()


def civil(pdf):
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


def penal(pdf):
    partes = ["DECRETO LEGISLATIVO N.° 635"]
    for pagina in range(9, 60):
        # The PDF presents facing pages in one sheet, with two columns per page.
        inicios = (0, 244, 489, 733)
        if pagina == 9:
            inicios = inicios[1:]
        if pagina == 59:
            inicios = inicios[:2]
        for inicio in inicios:
            partes.append(columna(pdf, pagina, inicio, 245, alto=680))
    return "\n".join(partes) + "\n"


def procesal_penal(pdf):
    partes = [columna(pdf, 2, 0, 237), columna(pdf, 2, 237, 252)]
    partes[-1] = partes[-1].split("ÍNDICE GENERAL", 1)[0].rstrip()
    for pagina in range(6, 129):
        separacion = 244 if pagina % 2 else 237
        if pagina != 6:
            partes.append(columna(pdf, pagina, 0, separacion))
        partes.append(columna(pdf, pagina, separacion, 489 - separacion))
    return "\n".join(partes) + "\n"


def main():
    ediciones = {"civil": civil, "penal": penal, "procesal-penal": procesal_penal}
    argumentos = argparse.ArgumentParser(description="Transcribir los códigos publicados por El Peruano.")
    argumentos.add_argument("pdf", type=Path)
    argumentos.add_argument("destino", type=Path)
    argumentos.add_argument("--edicion", choices=ediciones, default="civil")
    opciones = argumentos.parse_args()
    opciones.destino.write_text(ediciones[opciones.edicion](opciones.pdf), encoding="utf-8")


if __name__ == "__main__":
    main()
