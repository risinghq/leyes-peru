import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "herramientas"))

import expediente_digital as digital

EXPEDIENTE = "https://www2.congreso.gob.pe/sicr/tradocestproc/TraDoc_expdig_2001.nsf/ProyectosExpDigital/05982"
PROYECTO = "https://www2.congreso.gob.pe/Sicr/TraDocEstProc/TraDoc_condoc_2001.nsf/0/df92/$FILE/05982.pdf"
AJENO = "https://www2.congreso.gob.pe/Sicr/TraDocEstProc/TraDoc_condoc_2006.nsf/0/930d/$FILE/AU02291030408.pdf"
PAGINA = f"""
<table><tr><td>07/05/03</td></tr></table>
Proyecto de Ley
<table><tr><td><b>05</b><a href="{PROYECTO}"><b>9</b></a><b>82</b><a href="{AJENO}"></a></td></tr></table>
Documentos Anexos
"""


class ExpedienteDigitalTest(unittest.TestCase):
    def test_lee_un_numero_de_proyecto_partido_en_varias_etiquetas(self):
        proyectos, documentos = digital.leer(digital.lineas(PAGINA, EXPEDIENTE))

        self.assertEqual(proyectos, {5982: {"fecha": "2003-05-07", "url": PROYECTO}})
        self.assertEqual(documentos, [])


if __name__ == "__main__":
    unittest.main()
