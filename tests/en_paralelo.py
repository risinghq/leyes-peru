"""Corre las pruebas en varios procesos a la vez.

Uso: python -m tests.en_paralelo [PROCESOS]

Las pruebas que cambian el repositorio trabajan en su propia copia, así que no se estorban.
"""

import os
import re
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

LOTE = 4


def nombres(suite):
    for prueba in suite:
        if isinstance(prueba, unittest.TestSuite):
            yield from nombres(prueba)
        else:
            yield prueba.id()


def correr(lote):
    hecho = subprocess.run([sys.executable, "-m", "unittest", *lote], capture_output=True, text=True, check=False)
    corridas = re.search(r"^Ran (\d+) test", hecho.stderr, re.MULTILINE)
    return hecho.returncode, int(corridas[1]) if corridas else 0, hecho.stderr


def leer_el_archivo():
    """Sin los resultados guardados, cada lote leería todas las normas a la vez y agotaría la memoria."""
    subprocess.run([sys.executable, "-c", "from leyes import resultados; resultados.todos()"], check=True)


def main():
    procesos = int(sys.argv[1]) if len(sys.argv) > 1 else os.cpu_count()
    inicio = time.monotonic()
    leer_el_archivo()

    todas = list(nombres(unittest.defaultTestLoader.discover("tests", top_level_dir=".")))
    lotes = [todas[primera : primera + LOTE] for primera in range(0, len(todas), LOTE)]
    with ThreadPoolExecutor(procesos) as corredores:
        resultados = list(corredores.map(correr, lotes))

    for codigo, _, salida in resultados:
        if codigo:
            print(salida)
    corridas = sum(cantidad for _, cantidad, _ in resultados)
    fallidos = sum(codigo != 0 for codigo, _, _ in resultados)
    print(f"{corridas} de {len(todas)} pruebas en {time.monotonic() - inicio:.0f} s; lotes con fallas: {fallidos}")
    return 1 if fallidos or corridas != len(todas) else 0


if __name__ == "__main__":
    raise SystemExit(main())
