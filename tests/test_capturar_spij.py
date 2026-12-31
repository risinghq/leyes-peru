import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

NAVEGADOR_FINGIDO = """
import sys
from pathlib import Path

if sys.argv[2:4] == ["get", "text"]:
    print(Path(sys.argv[1]).read_text(encoding="utf-8"))
"""


def capturar(pagina):
    """Corre la herramienta con un navegador que siempre muestra esa página, y entrega el resultado y lo guardado."""
    with tempfile.TemporaryDirectory() as carpeta:
        guion, visible, destino = (Path(carpeta) / nombre for nombre in ("navegador.py", "pagina.txt", "captura.txt"))
        guion.write_text(NAVEGADOR_FINGIDO, encoding="utf-8")
        visible.write_text(pagina, encoding="utf-8")

        resultado = subprocess.run(
            [sys.executable, "herramientas/capturar-spij.py", "H1", destino],
            cwd=ROOT,
            capture_output=True,
            text=True,
            env={**os.environ, "NAVEGADOR": shlex.join([sys.executable, str(guion), str(visible)])},
        )
        return resultado, destino.read_text(encoding="utf-8") if destino.exists() else None


class CapturaDelSpijTest(unittest.TestCase):
    def test_guarda_el_texto_entre_la_fecha_y_el_buscador(self):
        articulos = "\n".join(f"Artículo {numero}.- Texto." for numero in range(1, 21))
        resultado, guardado = capturar(f"home\nFecha de Publicación: 4 de julio de 1962\n{articulos}\nCRTL+F para buscar\npalabra")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(guardado, f"Fecha de Publicación: 4 de julio de 1962\n{articulos}\n")

    def test_una_norma_para_suscriptores_no_se_confunde_con_una_pagina_que_no_cargo(self):
        resultado, guardado = capturar("Fecha de Publicación:\nInformación accesible para suscriptores del SPIJ. Para informes")

        self.assertEqual(resultado.returncode, 1)
        self.assertIn("H1: el SPIJ la muestra solo a sus suscriptores", resultado.stderr)
        self.assertIsNone(guardado)

    def test_una_norma_que_solo_enlaza_su_imagen_lo_dice(self):
        resultado, guardado = capturar(
            "Fecha de Publicación: 4 de julio de 1962\nLEY Nº 14104\n"
            "(Enlace Web: Hacer clic aquí para visualizar el texto en formato PDF)\nCRTL+F para buscar"
        )

        self.assertEqual(resultado.returncode, 1)
        self.assertIn("H1: el SPIJ solo enlaza la imagen en PDF", resultado.stderr)
        self.assertIsNone(guardado)


if __name__ == "__main__":
    unittest.main()
