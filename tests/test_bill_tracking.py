"""The reading of the bill pages of Congress: the sheets since 1995 and the digital dockets."""

import unittest

from tools import bill_tracking, digital_docket

# Lines of the sheet of bill 00252/2006-CR, which became Ley 29057.
SHEET = """Período: Periodo de Gobierno 2006- 2011 . Legislatura:. Primera Legislatura Ordinaria 2006
Número: 00252/2006-CR Fecha Presentación: 09/13/2006
Proponente: Congreso
Seguimiento:. 13/09/2006 Decretado a... Justicia y Derechos Humanos - Ac. CONSEJO DIRECTIVO
26/04/2007 Aprobado - 1ra. votación
26/04/2007 Dispensado 2da Votación - Ac. Pleno
17/05/2007 Observado
07/06/2007 Aprobado - 1ra. votación
28/06/2007 Promulgado Ley Nº: 29057
Iniciativas Agrupadas: 00253, 00514, 01214, 00541""".splitlines()

DOCKET = "https://www2.congreso.gob.pe/sicr/tradocestproc/TraDoc_expdig_2001.nsf/ProyectosExpDigital/05982"
BILL = "https://www2.congreso.gob.pe/Sicr/TraDocEstProc/TraDoc_condoc_2001.nsf/0/df92/$FILE/05982.pdf"
UNRELATED = "https://www2.congreso.gob.pe/Sicr/TraDocEstProc/TraDoc_condoc_2006.nsf/0/930d/$FILE/AU02291030408.pdf"


class SheetTest(unittest.TestCase):
    def proposed_by(self, proponent):
        return bill_tracking.read([line.replace("Proponente: Congreso", f"Proponente: {proponent}") for line in SHEET])

    def test_the_sheet_completes_the_number_and_dates_each_approval(self):
        sheet = bill_tracking.read(SHEET)

        self.assertEqual((sheet["year"], sheet["suffix"]), (2006, "CR"))
        self.assertEqual(sheet["grouped"], [253, 514, 1214, 541])
        self.assertEqual(
            [(step["date"], step["state"]) for step in sheet["approvals"]],
            [
                ("2007-04-26", "APROBADO EN PRIMERA VOTACIÓN"),
                ("2007-04-26", "EXONERADO DE SEGUNDA VOTACIÓN"),
                ("2007-06-07", "APROBADO EN PRIMERA VOTACIÓN"),
            ],
        )

    def test_it_locates_the_bill_although_its_summary_cites_a_law(self):
        entry = (
            '<viewentry position="3900" unid="C91DF2DC" siblings="5420"><entrydata name="$35"><text>'
            "[&lt;A title=&apos;Modifica el artículo 66 de la Ley 29751, Código&apos;&gt;"
            "&lt;font size=2&gt;01524/2012-CR&lt;/font&gt;&lt;/A&gt;]</text></entrydata></viewentry>"
        )

        self.assertEqual(bill_tracking.locate("view", 1524, lambda url: entry.encode()), "view/C91DF2DC")
        self.assertIsNone(bill_tracking.locate("view", 1523, lambda url: entry.encode()))

    def test_a_municipal_bill_has_the_suffix_gl(self):
        self.assertEqual(self.proposed_by("Municipalidades")["suffix"], "GL")

    def test_an_unknown_proponent_leaves_the_number_without_a_suffix(self):
        self.assertIsNone(self.proposed_by("Colegio Profesional")["suffix"])


class DigitalDocketTest(unittest.TestCase):
    def check_single_bill(self, page):
        bills, documents = digital_docket.read(digital_docket.lines(page, DOCKET))

        self.assertEqual(bills, {5982: {"date": "2003-05-07", "url": BILL}})
        self.assertEqual(documents, [])

    def test_it_reads_a_bill_number_split_over_several_tags(self):
        self.check_single_bill(f"""
            <table><tr><td>07/05/03</td></tr></table>
            Proyecto de Ley
            <table><tr><td><b>05</b><a href="{BILL}"><b>9</b></a><b>82</b><a href="{UNRELATED}"></a></td></tr></table>
            Documentos Anexos
        """)

    def test_it_reads_a_list_that_only_has_a_heading(self):
        self.check_single_bill(f"""
            <table><tr><td><div>Número de<br>Proyecto</div></td><td><div>Título</div></td></tr>
            <tr><td><div>05982</div></td><td><div>07/05/03</div></td><td><a href="{BILL}">Ley</a></td></tr></table>
        """)


if __name__ == "__main__":
    unittest.main()
