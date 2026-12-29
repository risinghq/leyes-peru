import argparse
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException, IncompleteRead
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import expediente_digital as digital
import seguimiento

from leyes import expedientes, proyectos, vinculos
from leyes.corpus import a_json

# El servidor deja de responder con más pedidos a la vez.
A_LA_VEZ = 5
INTENTOS = 4
LEY = re.compile(r"\bLey\D{1,8}(\d{5})\b")
PROGRAMAS = ("pdftoppm", "pdftotext")
PAGINAS_DE_VOTACION = "8"


def pedir(url):
    """El contenido de una página. Repite el pedido si el servidor, que falla a ratos, lo deja a medias."""
    for restantes in reversed(range(INTENTOS)):
        try:
            with urlopen(quote(url, safe="/:?&=$%"), timeout=120) as respuesta:
                return respuesta.read()
        except (HTTPError, IncompleteRead) as error:
            pasajero = isinstance(error, IncompleteRead) or error.code >= 500
            if not pasajero or not restantes:
                raise


def pagina(url):
    crudo = pedir(url)
    try:
        return crudo.decode("utf-8")
    except UnicodeDecodeError:
        return crudo.decode("latin-1")


def periodo_de(url):
    for clave, datos in proyectos.periodos().items():
        if url.lower().startswith(datos.get("expedientes", "-").lower() + "/"):
            return clave
    raise ValueError(f"expediente fuera del archivo histórico del Congreso: {url}")


def ubicar(ley):
    paginas = vinculos.paginas(ley)
    if not paginas:
        raise ValueError(f"el archivo histórico no da el expediente de {ley}. Indica su página con --expediente")
    if len(paginas) > 1:
        raise ValueError(f"{ley} tiene varios expedientes. Elige uno con --expediente: {' '.join(paginas)}")
    return paginas[0]


def seguir(numero, clave):
    """La ficha de seguimiento de un proyecto, con su dirección, o None si el registro no la tiene."""
    url = seguimiento.ubicar(proyectos.periodo(clave)["vista"], numero, pedir)
    if url is None:
        return None
    ficha = seguimiento.leer(digital.lineas(pagina(url), url))
    # Algunas fichas de 2006 son de un proyecto de 2011 con el mismo número.
    if ficha["anio"] and proyectos.periodo_del_anio(ficha["anio"]) != clave:
        return None
    return {"url": url, **ficha}


def identificador(numero, clave, presentado):
    """El número oficial, o uno con "??" que incorporar-expedientes.py rechaza hasta que alguien lo lea."""
    leidos = {proyectos.numero(proyecto): proyecto for proyecto in proyectos.periodo(clave).get("leidos", {})}
    fila = proyectos.por_numero(clave).get(numero)
    if numero in leidos:
        return leidos[numero]
    if fila and proyectos.IDENTIFICADOR.fullmatch(fila["proyecto"]):
        return fila["proyecto"]

    ficha = seguir(numero, clave) or {}
    presentacion = fila["presentacion"] if fila else presentado
    anios = proyectos.anios_posibles(presentacion) if presentacion else set()
    anio = ficha.get("anio") or (anios.pop() if len(anios) == 1 else "????")
    return f"{numero:05d}/{anio}-{ficha.get('sufijo') or '??'}"


def con_agrupados(numeros, documentos, clave):
    """Los proyectos del expediente y los que agrupa su ficha.

    Un expediente a veces omite proyectos de la ley, incluso el que le da su nombre.
    """
    ficha = seguir(principal(numeros, documentos), clave) or {"agrupados": ()}
    return numeros | {numero: identificador(numero, clave, None) for numero in ficha["agrupados"] if numero not in numeros}


def aprobaciones(proyecto, numero, clave):
    ficha = seguir(numero, clave) or {"aprobaciones": ()}
    return [
        {
            "fecha": paso["fecha"],
            "estado": paso["estado"],
            "detalle": f"La ficha de seguimiento del Proyecto {proyecto} imprime «{paso['impreso']}».",
            "fuente": ficha["url"],
        }
        for paso in ficha["aprobaciones"]
    ]


def principal(numeros, documentos):
    """El proyecto que da nombre a las hojas de votación o, si ninguno lo hace, el primero del expediente."""
    archivos = " ".join(documento["url"].rsplit("/", 1)[-1] for documento in documentos if digital.es_votacion(documento))
    nombrados = (numero for numero in numeros if re.search(rf"(?<!\d){numero:05d}[-_]?\d{{6}}", archivos))
    return next(nombrados, next(iter(numeros), None))


def registro(ley, url, hallados, documentos):
    clave = periodo_de(url)
    numeros = {numero: identificador(numero, clave, datos and datos["fecha"]) for numero, datos in hallados.items()}
    if not numeros:
        raise ValueError(f"expediente sin proyectos: {url}")

    publicaciones = [documento for documento in documentos if documento["titulo"].startswith("Publicación")]
    impresas = {hallada[1] for documento in publicaciones if (hallada := LEY.search(documento["titulo"]))}
    # Algún título cita mal la ley que su propio enlace nombra.
    enlazada = any(ley.removeprefix("ley-") in documento["url"].rsplit("/", 1)[-1] for documento in publicaciones)
    if impresas and ley.removeprefix("ley-") not in impresas and not enlazada:
        raise ValueError(f"el expediente publica otra ley: {', '.join(sorted(impresas))}")

    numeros = con_agrupados(numeros, documentos, clave)
    cabeza = principal(numeros, documentos)
    publicacion = {
        "fecha": expedientes.leyes_modificatorias()[ley],
        "estado": expedientes.PUBLICADA,
        "detalle": f"Ley {ley.removeprefix('ley-')}",
    }
    if publicaciones:
        publicacion["fuente"] = publicaciones[0]["url"]
    return {
        "proyecto": numeros[cabeza],
        "acumulados": sorted(numero for corto, numero in numeros.items() if corto != cabeza),
        "fuente": url,
        "seguimientos": [*aprobaciones(numeros[cabeza], cabeza, clave), publicacion],
    }


def guardar(documento, carpeta):
    """Descarga un documento y lo deja legible: imágenes para una hoja de votación, texto para un debate."""
    url = documento["url"]
    # Dos documentos de una ley pueden compartir nombre. El código anterior a $FILE los distingue.
    codigo = url.split("/$FILE")[0].rsplit("/", 1)[-1][:8]
    pdf = carpeta / f"{codigo}-{re.sub(r'[^\w.-]', '_', url.rsplit('/', 1)[-1])}"
    if not pdf.exists():
        contenido = pedir(url)
        if not contenido.startswith(b"%PDF"):
            raise ValueError("la respuesta no es un PDF")
        pdf.write_bytes(contenido)

    if digital.es_votacion(documento):
        orden = ["pdftoppm", "-r", "100", "-gray", "-l", PAGINAS_DE_VOTACION, "-png", pdf, pdf.with_suffix("")]
    else:
        orden = ["pdftotext", "-layout", pdf, pdf.with_suffix(".txt")]
    subprocess.run(orden, check=True)
    return pdf


def guardar_todos(documentos, carpeta):
    fallidos = 0
    with ThreadPoolExecutor(A_LA_VEZ) as grupo:
        pedidos = [(documento, grupo.submit(guardar, documento, carpeta)) for documento in documentos]
        for documento, pedido in pedidos:
            try:
                resultado = pedido.result().name
            except (OSError, ValueError, HTTPException, subprocess.CalledProcessError) as error:
                resultado = f"FALLÓ: {error}"
                fallidos += 1
            print(documento["fecha"], documento["titulo"], documento["url"], resultado, sep="\t")
    return fallidos


def main():
    analizador = argparse.ArgumentParser(
        description="Captura un expediente del archivo histórico del Congreso: sus votaciones y el borrador de su registro."
    )
    analizador.add_argument("directorio", type=Path, help="Carpeta que después lee incorporar-expedientes.py.")
    analizador.add_argument("ley", help="Por ejemplo, ley-26832.")
    analizador.add_argument("--expediente", metavar="URL", help="Página del expediente digital, si el archivo no la da.")
    opciones = analizador.parse_args()

    ruta, carpeta = opciones.directorio / f"{opciones.ley}.json", opciones.directorio / opciones.ley
    if opciones.ley not in expedientes.leyes_modificatorias():
        sys.exit(f"Error: ley que no modifica ningún código: {opciones.ley}")
    if faltantes := [programa for programa in PROGRAMAS if not shutil.which(programa)]:
        sys.exit(f"Error: instala poppler-utils, que trae {' y '.join(faltantes)}")

    try:
        url = opciones.expediente or ubicar(opciones.ley)
        hallados, documentos = digital.leer(digital.lineas(pagina(url), url))
        # Un expediente ya vinculado conserva lo leído: solo le faltan pasos o votos.
        vinculado = expedientes.catalogo().get(opciones.ley, {})
        borrador = vinculado if "proyecto" in vinculado else registro(opciones.ley, url, hallados, documentos)
    except (OSError, ValueError, HTTPException) as error:
        sys.exit(f"Error: {error}")

    carpeta.mkdir(parents=True, exist_ok=True)
    if ruta.exists():
        print(f"{ruta} ya existe y no cambia.", file=sys.stderr)
    else:
        ruta.write_text(a_json(borrador), encoding="utf-8")

    utiles = {d["url"]: d for d in documentos if digital.es_votacion(d) or digital.es_debate(d)}
    if fallidos := guardar_todos(utiles.values(), carpeta):
        sys.exit(f"Error: faltan {fallidos} documentos. Repite la orden para pedir solo esos.")


if __name__ == "__main__":
    main()
