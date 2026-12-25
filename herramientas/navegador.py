import os
import shlex
import subprocess
import time

ENVOLTURA_INICIAL = "--- AGENT_BROWSER_PAGE_CONTENT"
ENVOLTURA_FINAL = "--- END_AGENT_BROWSER_PAGE_CONTENT"
LIMITE_DE_SALIDA = "20000000"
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


def capturar(direccion, extraer):
    navegar("open", direccion)
    navegar("reload")

    anterior = None
    for _ in range(INTENTOS):
        time.sleep(1)
        reciente = extraer(texto_visible())
        if reciente and reciente == anterior:
            return reciente
        anterior = reciente
    raise PaginaSinCargar(f"{direccion} no terminó de cargar en {INTENTOS} intentos")
