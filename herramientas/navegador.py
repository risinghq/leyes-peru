import os
import shlex
import subprocess
import time

ENVOLTURA_INICIAL = "--- AGENT_BROWSER_PAGE_CONTENT"
ENVOLTURA_FINAL = "--- END_AGENT_BROWSER_PAGE_CONTENT"
LIMITE_DE_SALIDA = "20000000"
SOLICITUDES = "performance.getEntriesByType('resource').map(recurso => recurso.name).join(' ')"
INTENTOS = 40


class PaginaSinCargar(Exception):
    pass


def navegar(*orden):
    navegador = shlex.split(os.environ.get("NAVEGADOR", "agent-browser"))
    return subprocess.run([*navegador, *orden], check=True, capture_output=True, text=True).stdout


def texto_visible():
    pagina = navegar("get", "text", "body", "--max-output", LIMITE_DE_SALIDA)
    lineas = [linea.rstrip() for linea in pagina.split("\n")]
    return "\n".join(
        linea for linea in lineas if not linea.startswith((ENVOLTURA_INICIAL, ENVOLTURA_FINAL))
    )


def lecturas(direccion, leer):
    """Abre la página y entrega una lectura por segundo, hasta que quien llama encuentra lo que busca."""
    navegar("open", direccion)
    navegar("reload")

    for _ in range(INTENTOS):
        time.sleep(1)
        yield leer()
    raise PaginaSinCargar(f"{direccion} no terminó de cargar en {INTENTOS} intentos")


def capturar(direccion, extraer, leer=texto_visible):
    anterior = None
    for pagina in lecturas(direccion, leer):
        reciente = extraer(pagina)
        if reciente and reciente == anterior:
            return reciente
        anterior = reciente


def solicitud(direccion, patron):
    """La dirección que cumple el patrón, entre las que pide la página al cargar."""
    for pedidas in lecturas(direccion, lambda: navegar("eval", SOLICITUDES)):
        if hallada := patron.search(pedidas):
            return hallada[0]
