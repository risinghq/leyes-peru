import argparse
import re
import subprocess
from pathlib import Path

PALABRA = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="[\d.]+">(.*?)</word>')
CABECERA = 70
PIE_MAS_ALTO = 700
# Algunas ediciones imprimen el título 12 puntos por encima del enlace «Inicio» y cruzan con él las dos columnas.
RENGLON_DEL_TITULO = 13
FIN_DE_PAGINA = 779
ANCHO = 489
CENTRO = range(225, 266)
AVISOS = (
    "USO DEL SISTEMA", "¿DESEAS MANTENER A", "Publicidad web para", "Normas Legales NLA",
    "• Información noticiosa", "Portal de Gestión",
)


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


def leer_palabras(pdf, pagina):
    plano = subprocess.run(
        ["pdftotext", "-bbox", "-f", str(pagina), "-l", str(pagina), str(pdf), "-"],
        check=True, capture_output=True, text=True,
    ).stdout
    return [(*map(float, medidas), palabra) for *medidas, palabra in PALABRA.findall(plano)]


def borde_del_pie(palabras):
    """La altura donde empieza el pie: el título del código y el enlace «Inicio»."""
    enlaces = [arriba for _, arriba, _, palabra in palabras if palabra == "Inicio" and arriba > PIE_MAS_ALTO]
    if not enlaces:
        raise ValueError("la página no tiene el enlace «Inicio» en el pie")
    return int(min(enlaces)) - 1


def borde_del_aviso(palabras):
    """La altura del aviso de la editorial, que cruza las dos columnas al final de algunas normas."""
    alturas = [
        arriba for lugar, (_, arriba, _, _) in enumerate(palabras)
        if " ".join(palabra for *_, palabra in palabras[lugar:lugar + 3]) in AVISOS
    ]
    return int(min(alturas)) - 1 if alturas else FIN_DE_PAGINA


def corredor(palabras, pie):
    """El centro del corredor sin palabras entre las dos columnas, o None si la página va a una sola."""
    cuerpo = [(izquierda, derecha) for izquierda, arriba, derecha, _ in palabras if CABECERA < arriba < pie]
    libres = [x for x in CENTRO if not any(izquierda < x < derecha for izquierda, derecha in cuerpo)]
    return libres[len(libres) // 2] if libres else None


def es_indice(palabras):
    """El índice de cada norma ocupa una página propia, a veces entre dos páginas de otra norma."""
    return "Tabla de Contenido" in " ".join(palabra for *_, palabra in palabras)


def codigo(pdf, primera, ultima, con_pie=True):
    partes = []
    for pagina in range(primera, ultima + 1):
        palabras = leer_palabras(pdf, pagina)
        if es_indice(palabras):
            continue

        pie = min(borde_del_aviso(palabras), borde_del_pie(palabras) if con_pie else FIN_DE_PAGINA)
        separacion = corredor(palabras, pie)
        if separacion is None and (separacion := corredor(palabras, pie - RENGLON_DEL_TITULO)):
            pie -= RENGLON_DEL_TITULO

        cortes = [(0, separacion), (separacion, ANCHO - separacion)] if separacion else [(0, ANCHO)]

        partes += [columna(pdf, pagina, inicio, ancho, alto=pie - CABECERA) for inicio, ancho in cortes]
    return "\n".join(partes) + "\n"


def main():
    ediciones = {"civil": civil, "penal": penal, "procesal-penal": procesal_penal}
    argumentos = argparse.ArgumentParser(description="Transcribir los códigos publicados por El Peruano.")
    argumentos.add_argument("pdf", type=Path)
    argumentos.add_argument("destino", type=Path)
    modo = argumentos.add_mutually_exclusive_group(required=True)
    modo.add_argument("--edicion", choices=ediciones)
    modo.add_argument("--paginas", type=int, nargs=2, metavar=("PRIMERA", "ULTIMA"))
    argumentos.add_argument("--sin-pie", action="store_true", help="La edición no imprime un pie en sus páginas.")
    opciones = argumentos.parse_args()

    if opciones.paginas:
        texto = codigo(opciones.pdf, *opciones.paginas, con_pie=not opciones.sin_pie)
    else:
        texto = ediciones[opciones.edicion](opciones.pdf)
    opciones.destino.write_text(texto, encoding="utf-8")


if __name__ == "__main__":
    main()
