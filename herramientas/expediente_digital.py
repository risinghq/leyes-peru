"""Lectura de los expedientes digitales del archivo histórico del Congreso (www2)."""

import re
from html import unescape
from urllib.parse import urljoin

ENLACE = re.compile(r"\[(https?:\S+)\]\s*([^\[]*)")
FECHA = re.compile(r"(\d\d)/(\d\d)/(\d\d)")
NUMERO = re.compile(r"\d{3,5}")
SERVIDOR = re.compile(r"^http://(?:w2kleg01\.congreso\.net|www2\.congreso\.gob\.pe)/")
SIN_CIFRAR = re.compile(r"^http://(?=www\.leyes\.congreso\.gob\.pe/)")

VOTACION = re.compile(r"asistencia|votaci|reconsideraci|decreto de votaci|cuesti", re.IGNORECASE)
DEBATE = re.compile(r"(transcripci|diario de los debates).*(pleno|comisión permanente)", re.IGNORECASE)


def lineas(pagina, url):
    """El texto de la página, con cada enlace entre corchetes delante de su título."""
    pagina = re.sub(r"(?is)<(script|style)\b.*?</\1\s*>?", " ", pagina)
    pagina = re.sub(r"(?i)<a\b[^>]*?href=[\"']?([^\"' >]+)[^>]*>", lambda m: f" [{urljoin(url, unescape(m[1]))}] ", pagina)
    pagina = re.sub(r"(?i)</?(tr|p|br|div|table)\b[^>]*>", "\n", pagina)
    texto = unescape(re.sub(r"<[^>]*>", " ", pagina))
    return [limpia for linea in texto.splitlines() if (limpia := " ".join(linea.split()))]


def iso(dia, mes, anio):
    return f"{'19' if int(anio) > 50 else '20'}{anio}-{mes}-{dia}"


def enlaces(linea, anterior):
    for url, titulo in ENLACE.findall(linea):
        titulo = titulo.strip()
        # Un formato pone el título en la línea anterior a su enlace "Ver Documento".
        if titulo in ("", "Ver Documento"):
            titulo = "" if anterior.startswith("[") else anterior
        if titulo:
            yield titulo, SIN_CIFRAR.sub("https://", SERVIDOR.sub("https://www2.congreso.gob.pe/", url))


def unir_numero(linea):
    """Junta el número de proyecto que la página parte en varias etiquetas: `05 [enlace] 9 82` es 05982."""
    primero = ENLACE.search(linea)
    trozos = re.sub(r"\[\S+\]", " ", linea).split()
    partido = primero and len(trozos) > 1 and NUMERO.fullmatch("".join(trozos))
    return f"[{primero[1]}] {''.join(trozos)}" if partido else linea


def leer(renglones):
    """Los proyectos, por número, y los demás documentos que lista el expediente."""
    proyectos, documentos = {}, []
    fecha, numero, anterior, en_proyectos = None, None, "", False

    for linea in renglones:
        if en_proyectos:
            linea = unir_numero(linea)

        # Una lista sin el título "Proyectos de Ley" empieza en su encabezado "Número de / Proyecto".
        if re.fullmatch(r"Proyectos? de [Ll]ey|Proyecto", linea):
            en_proyectos = True
        elif re.match(r"Document(ación|os) Anex", linea):
            en_proyectos = False
        elif hallada := FECHA.fullmatch(linea):
            fecha = iso(*hallada.groups())
        elif en_proyectos and NUMERO.fullmatch(linea):
            numero = int(linea)
            proyectos.setdefault(numero, None)
        else:
            for titulo, url in enlaces(linea, anterior):
                # Otro formato enlaza el número mismo del proyecto.
                if en_proyectos and NUMERO.fullmatch(titulo):
                    proyectos[int(titulo)] = {"fecha": fecha, "url": url}
                elif en_proyectos and numero and not proyectos[numero]:
                    proyectos[numero] = {"fecha": fecha, "url": url}
                else:
                    documentos.append({"fecha": fecha, "titulo": titulo, "url": url})
        anterior = linea
    return proyectos, documentos


def es_votacion(documento):
    return bool(VOTACION.match(documento["titulo"]))


def es_debate(documento):
    return bool(DEBATE.search(documento["titulo"]))
