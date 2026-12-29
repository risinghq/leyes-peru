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
28/06/2007 Promulgado Ley Nº: 29057
Iniciativas Agrupadas: 00253, 00514, 01214, 00541""".splitlines()


class SeguimientoTest(unittest.TestCase):
    def test_la_ficha_completa_el_numero_y_fecha_cada_aprobacion(self):
        ficha = seguimiento.leer(FICHA)

        self.assertEqual((ficha["anio"], ficha["sufijo"]), (2006, "CR"))
        self.assertEqual(ficha["agrupados"], [253, 514, 1214, 541])
        self.assertEqual(
            [(paso["fecha"], paso["estado"]) for paso in ficha["aprobaciones"]],
            [
                ("2007-04-26", "APROBADO EN PRIMERA VOTACIÓN"),
                ("2007-04-26", "EXONERADO DE SEGUNDA VOTACIÓN"),
                ("2007-06-07", "APROBADO EN PRIMERA VOTACIÓN"),
            ],
        )

    def test_ubica_el_proyecto_aunque_su_sumilla_cite_una_ley(self):
        entrada = (
            '<viewentry position="3900" unid="C91DF2DC" siblings="5420"><entrydata name="$35"><text>'
            "[&lt;A title=&apos;Modifica el artículo 66 de la Ley 29751, Código&apos;&gt;"
            "&lt;font size=2&gt;01524/2012-CR&lt;/font&gt;&lt;/A&gt;]</text></entrydata></viewentry>"
        )

        self.assertEqual(seguimiento.ubicar("vista", 1524, lambda url: entrada.encode()), "vista/C91DF2DC")
        self.assertIsNone(seguimiento.ubicar("vista", 1523, lambda url: entrada.encode()))

    def test_un_proyecto_municipal_lleva_el_sufijo_gl(self):
        renglones = [renglon.replace("Proponente: Congreso", "Proponente: Municipalidades") for renglon in FICHA]

        self.assertEqual(seguimiento.leer(renglones)["sufijo"], "GL")

    def test_un_proponente_desconocido_deja_el_numero_sin_sufijo(self):
        renglones = [renglon.replace("Proponente: Congreso", "Proponente: Colegio Profesional") for renglon in FICHA]

        self.assertIsNone(seguimiento.leer(renglones)["sufijo"])
