import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "herramientas"))

import seguimiento

# Renglones de la ficha del Proyecto 00252/2006-CR, que terminó en la Ley 29057.
FICHA = """Período: Periodo de Gobierno 2006- 2011 . Legislatura:. Primera Legislatura Ordinaria 2006
Número: 00252/2006-CR Fecha Presentación: 09/13/2006
Proponente: Congreso
Seguimiento:. 13/09/2006 Decretado a... Justicia y Derechos Humanos - Ac. CONSEJO DIRECTIVO
26/04/2007 Aprobado - 1ra. votación
26/04/2007 Dispensado 2da Votación - Ac. Pleno
17/05/2007 Observado
07/06/2007 Aprobado - 1ra. votación
28/06/2007 Promulgado Ley Nº: 29057""".splitlines()


class SeguimientoTest(unittest.TestCase):
    def test_la_ficha_completa_el_numero_y_fecha_cada_aprobacion(self):
        ficha = seguimiento.leer(FICHA)

        self.assertEqual((ficha["anio"], ficha["sufijo"]), (2006, "CR"))
        self.assertEqual(
            [(paso["fecha"], paso["estado"]) for paso in ficha["aprobaciones"]],
            [
                ("2007-04-26", "APROBADO EN PRIMERA VOTACIÓN"),
                ("2007-04-26", "EXONERADO DE SEGUNDA VOTACIÓN"),
                ("2007-06-07", "APROBADO EN PRIMERA VOTACIÓN"),
            ],
        )

    def test_un_proponente_desconocido_deja_el_numero_sin_sufijo(self):
        renglones = [renglon.replace("Proponente: Congreso", "Proponente: Colegio Profesional") for renglon in FICHA]

        self.assertIsNone(seguimiento.leer(renglones)["sufijo"])
