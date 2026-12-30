import subprocess
import sys
import unittest
from pathlib import Path

from leyes import indice

ROOT = Path(__file__).resolve().parents[1]


def orden_indice(*argumentos):
    resultado = subprocess.run(
        [sys.executable, "-m", "leyes", "indice", *argumentos], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return {linea.split("\t")[0]: linea.split("\t")[1:] for linea in resultado.stdout.splitlines()}


class IndiceDelSpijTest(unittest.TestCase):
    def test_un_texto_unico_cubre_la_ley_que_ordena(self):
        estados = {fila[1]: fila[0] for fila in orden_indice().values()}

        self.assertEqual(estados["LEY Nº 27444"], "con texto")
        self.assertEqual(estados["DECRETO LEGISLATIVO Nº 654"], "con texto")
        self.assertEqual(estados["LEY N° 9024"], "derogada")

    def test_una_norma_en_dos_materias_da_una_fila_con_su_numero_y_su_titulo(self):
        enlaces = [["H9", "Ley que modifica la Ley N° 100"], ["H9", "DECRETO LEY N° 19990, art. 3"], ["H1", "Volver"]]
        [fila] = indice.reunir({"H1": enlaces, "H2": enlaces[:2]})

        self.assertEqual(fila["norma"], "DECRETO LEY N° 19990")
        self.assertEqual(fila["titulo"], "Ley que modifica la Ley N° 100")
        self.assertEqual(fila["materias"], "H1 H2")
        self.assertEqual(indice.ley(fila), ("ley", 19990))
