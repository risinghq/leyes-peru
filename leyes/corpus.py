import json
from functools import cache
from pathlib import Path

from leyes.gramatica import SIN_TILDE

ROOT = Path(__file__).resolve().parents[1]


@cache
def leer_json(ruta):
    return json.loads((ROOT / ruta).read_text(encoding="utf-8"))


def leer_lista(ruta):
    """Las decisiones de una norma o de una captura; las que no necesitan ninguna no tienen archivo."""
    return leer_json(ruta) if (ROOT / ruta).is_file() else []


def registros(directorio):
    return {ruta.stem: leer_json(ruta.relative_to(ROOT)) for ruta in sorted((ROOT / directorio).glob("*.json"))}


def exigir_https(url):
    if not url.startswith("https://"):
        raise ValueError(f"fuente sin URL HTTPS: {url}")
    return url


def a_json(objeto):
    return json.dumps(objeto, ensure_ascii=False, indent=2) + "\n"


def plano(texto):
    """El texto sin tildes ni mayúsculas, para comparar palabras escritas de distinta forma."""
    return texto.translate(SIN_TILDE).casefold()


def coincidencias(consulta, textos):
    aguja = plano(consulta)
    for clave, cuerpo in textos:
        for linea in cuerpo.splitlines():
            if aguja in plano(linea):
                yield clave, linea
