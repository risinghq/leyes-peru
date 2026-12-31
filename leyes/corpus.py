import json
from functools import cache
from pathlib import Path

from leyes.gramatica import SIN_TILDE

ROOT = Path(__file__).resolve().parents[1]
DIARIO_DEL_SPIJ = "https://spij.minjus.gob.pe/Normas/textos/"
"""Es una transcripción del propio SPIJ y repite sus erratas: no prueba lo que dicen sus capturas."""


@cache
def leer_json(ruta):
    return json.loads((ROOT / ruta).read_text(encoding="utf-8"))


@cache
def registros(directorio):
    return {ruta.stem: leer_json(ruta.relative_to(ROOT)) for ruta in sorted((ROOT / directorio).glob("*.json"))}


def guardar_registros(directorio, nuevos):
    """Escribe los registros que cambian, cada uno en su archivo, y devuelve cuántos son."""
    anteriores = registros(directorio)
    cambiados = {clave: registro for clave, registro in nuevos.items() if anteriores.get(clave) != registro}
    for clave, registro in cambiados.items():
        (ROOT / directorio / f"{clave}.json").write_text(a_json(registro), encoding="utf-8")
    olvidar()
    return len(cambiados)


def olvidar():
    leer_json.cache_clear()
    registros.cache_clear()


def exigir_https(url):
    if not url.startswith("https://"):
        raise ValueError(f"fuente sin URL HTTPS: {url}")
    if url.startswith(DIARIO_DEL_SPIJ):
        raise ValueError(f"el diario que sirve el SPIJ no es una publicación: {url}")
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
