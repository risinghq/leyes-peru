import json
import unittest

from laws import bill_files, bills
from tests.support import WithCopy, ask, run_module
from tools import capture_historical_docket

PUBLISHED = "Publicada en el Diario Oficial El Peruano"
LAW_25291 = "https://www2.congreso.gob.pe/ley/25291"
LAW_29282 = "https://www2.congreso.gob.pe/ley/29282"
PUBLICATION_OF_29282 = {"date": "2008-11-27", "state": PUBLISHED.upper(), "detail": "Ley 29282"}
BILL_FILE_OF_29282 = {"bill": "00155/2006-CR", "joined_bills": [], "source": LAW_29282}


class WithBillFiles(WithCopy):
    def bill_files(self):
        return {path.stem: self.read(path) for path in (self.copy / "catalog/bill-files").glob("*.json")}


class ImportTest(WithBillFiles):
    def capture(self, bill, *steps, chamber="C", revises=None):
        """Save a docket of the portal. Each step is (date, state, detail, files)."""
        general = {"proyectoLey": bill}
        if revises:
            general |= {"remitidaSentido": "POR", "remitidaProyectoLey": revises}
        docket = {
            "general": general,
            "acumulados": None,
            "seguimientos": [
                {
                    "desComisiones": None,
                    "codTipoParl": chamber,
                    "fecha": date,
                    "desEstado": state,
                    "detalle": detail,
                    "archivos": files,
                }
                for date, state, detail, files in steps
            ],
        }

        captures = self.folder / "captures"
        captures.mkdir(exist_ok=True)
        (captures / f'{bill.replace("/", "-")}.json').write_text(json.dumps(docket), encoding="utf-8")

    def import_captures(self):
        return run_module("tools.import_dockets", self.folder / "captures", root=self.copy)

    def test_it_joins_the_dockets_of_the_two_chambers(self):
        published = ("2026-12-24T09:00:00.000-05:00", PUBLISHED, "LEY N° 32758", None)
        approved = ("2026-12-03T15:46:00.000-05:00", "Aprobado", "ASISTENCIA Y VOTACIÓN", None)

        self.capture("00041-2026-2031-S", published, chamber="S", revises="00535-2026-2031-CD")
        without_origin = self.import_captures()
        self.capture("00535-2026-2031-CD", approved, chamber="D")
        complete = self.import_captures()
        record = self.read("catalog/bill-files/ley-32758.json")

        self.assertEqual(without_origin.returncode, 1)
        self.assertIn("00535-2026-2031-CD is not captured", without_origin.stderr)
        self.assertEqual(complete.returncode, 0, complete.stderr)
        self.assertEqual((record["bill"], record["review"]), ("00535-2026-2031-CD", "00041-2026-2031-S"))
        self.assertEqual(
            [(step["date"], step["chamber"]) for step in record["steps"]],
            [("2026-12-24", "S"), ("2026-12-03", "D")],
        )

    def test_importing_a_joined_bill_keeps_the_registered_file(self):
        earlier = self.bill_files()

        self.capture("06505/2023-CR", ("2025-05-12T09:00:00.000-05:00", PUBLISHED, "LEY N° 32331", None))
        result = self.import_captures()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.bill_files(), earlier)

    def test_it_dates_in_lima_and_keeps_the_count_that_was_read(self):
        earlier = self.read("catalog/bill-files/ley-31751.json")["steps"]
        was_read, unread = ({"proyectoArchivoId": number, "publico": True} for number in (95251, 1))

        self.capture(
            "03991/2022-CR",
            ("2023-05-25T09:00:00.000-05:00", PUBLISHED, "LEY N° 31751", None),
            ("2023-05-11T01:30:00.000+00:00", "Aprobado 1era. votación", "ASISTENCIA Y VOTACIÓN", [unread]),
            ("2023-04-14T01:30:00.000+00:00", "Aprobado 1era. votación", "ASISTENCIA Y VOTACIÓN", [unread, was_read]),
        )
        result = self.import_captures()

        self.assertEqual(result.returncode, 0, result.stderr)
        _, new, again = self.read("catalog/bill-files/ley-31751.json")["steps"]
        self.assertEqual(new["date"], "2023-05-10")
        self.assertTrue(new["source"].endswith("/archivo/MQ==/pdf"))
        self.assertNotIn("tally", new)
        self.assertEqual(again["tally"], {"in_favor": 76, "against": 19, "abstain": 2})
        self.assertIn(again, earlier)


class AddTest(WithBillFiles):
    def add(self, record, law="ley-25291"):
        (self.folder / f"{law}.json").write_text(json.dumps(record), encoding="utf-8")
        return run_module("tools.add_bill_files", self.folder, root=self.copy)

    def test_it_adds_a_valid_record_and_rejects_one_that_is_not_reconciled(self):
        earlier = self.bill_files()
        step = {"date": "1990-12-24", "state": PUBLISHED.upper(), "detail": "Ley 25291"}
        record = {"bill": "00263/1990-CR", "joined_bills": [], "source": LAW_25291, "steps": [step]}

        rejected = self.add(record | {"steps": [step | {"date": "1990-12-25"}]})
        after_the_rejection = self.bill_files()
        accepted = self.add(record)

        self.assertEqual(rejected.returncode, 1)
        self.assertIn("not reconciled between SPIJ and Congress: ley-25291", rejected.stderr)
        self.assertEqual(after_the_rejection, earlier)
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertEqual(self.bill_files(), earlier | {"ley-25291": record})

    def test_a_law_without_a_bill_keeps_the_steps_that_cite_their_source(self):
        published = {"date": "1990-12-24", "state": PUBLISHED.upper(), "detail": "Ley 25291"}
        approved = {"date": "1990-11-29", "state": "APROBADO EN EL PLENO", "detail": "El Pleno aprobó el texto."}
        record = {"gap": {"detail": "El índice no nombra el proyecto.", "sources": [LAW_25291]}}

        without_source = self.add(record | {"steps": [published | {"source": LAW_25291}, approved]})
        cited = [step | {"source": LAW_25291} for step in (published, approved)]
        accepted = self.add(record | {"steps": cited})
        report = ask("bill-file", "ley-25291", root=self.copy)

        self.assertIn("step without a source in a law without a bill: ley-25291", without_source.stderr)
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertIn("Gap · El índice no nombra el proyecto.", report.stdout)
        self.assertIn("1990-11-29\tAPROBADO EN EL PLENO", report.stdout)

    def test_it_rejects_a_bill_that_its_register_contradicts(self):
        record = BILL_FILE_OF_29282 | {"steps": [PUBLICATION_OF_29282]}

        other_year = self.add(record | {"bill": "00155/2008-CR"}, "ley-29282")
        absent = self.add(record | {"joined_bills": ["09999/2006-CR"]}, "ley-29282")
        foreign = self.add(record | {"bill": "00311/2006-CR"}, "ley-29282")

        self.assertIn("bill different from the register 2006: 00155/2008-CR, printed 00155/2006-CR", other_year.stderr)
        self.assertIn("bill missing from the register 2006: 09999/2006-CR", absent.stderr)
        self.assertIn("bill 00155 of period 2006 missing from the record of ley-29282", foreign.stderr)

    def test_it_rejects_a_count_that_does_not_approve_or_is_not_the_one_of_its_detail(self):
        cases = {
            "count contrary to the approval": {"in_favor": 20, "against": 44, "abstain": 0},
            "count greater than the legal number": {"in_favor": 99, "against": 20, "abstain": 2},
            "count different from its detail": {"in_favor": 65, "against": 0, "abstain": 0},
            "malformed count": {"against": 2, "abstain": 0},
        }
        step = {
            "date": "2008-11-06",
            "state": "APROBADO EN PRIMERA VOTACIÓN",
            "detail": "20 votos a favor y 44 en contra",
        }

        for reason, votes in cases.items():
            with self.subTest(reason):
                steps = [step | {"tally": votes}, PUBLICATION_OF_29282]
                result = self.add(BILL_FILE_OF_29282 | {"steps": steps}, "ley-29282")
                self.assertIn(reason, result.stderr)

    def test_it_rejects_an_approval_later_than_the_law(self):
        step = {"date": "2008-11-28", "state": "APROBADO EN PRIMERA VOTACIÓN", "detail": "Otro proyecto."}

        result = self.add(BILL_FILE_OF_29282 | {"steps": [step, PUBLICATION_OF_29282]}, "ley-29282")

        self.assertEqual(result.returncode, 1)
        self.assertIn("approval after the publication of ley-29282: 2008-11-28", result.stderr)

    def test_the_oral_votes_explain_an_approval_that_the_board_does_not_give(self):
        detail = "35 votos a favor y 35 en contra; con los votos orales, 43 a favor y 37 en contra"
        step = {"date": "2008-11-06", "state": "APROBADO EN PRIMERA VOTACIÓN", "detail": detail}
        tie, approved = {"in_favor": 35, "against": 35}, {"in_favor": 43, "against": 37}

        def add_with(votes):
            steps = [step | {"tally": votes, "final_tally": approved}, PUBLICATION_OF_29282]
            return self.add(BILL_FILE_OF_29282 | {"steps": steps}, "ley-29282")

        explained, redundant = add_with(tie), add_with(approved)

        self.assertNotIn("count", explained.stderr)
        self.assertNotIn("final votes", explained.stderr)
        self.assertIn("final votes that do not decide the approval", redundant.stderr)


class ReportTest(WithCopy):
    def test_the_coverage_counts_the_approvals_and_not_the_committee_reports(self):
        for law, state, detail in [
            ("ley-25291", "APROBADO EN EL PLENO", "El Pleno aprobó el texto por unanimidad."),
            ("ley-25372", "CON DICTAMEN", "Justicia · Por unanimidad, después de la votación."),
        ]:
            step = {"date": "1990-11-29", "state": state, "detail": detail}
            record = {"bill": "00263/1990-CR", "joined_bills": [], "steps": [step]}
            self.write(f"catalog/bill-files/{law}.json", record)

        result = ask("coverage", root=self.copy)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"pe-codigo-civil-dl-295\t1990-1992\t4\t2\t2/2 [^\t]+\t1/2 ")


class DocketTest(unittest.TestCase):
    def test_a_bill_of_an_earlier_congress_keeps_its_own_number(self):
        """Both registers have a bill 4255, and a docket of 2011 joins the one filed in 2010."""
        filed_earlier = bills.by_number("2006")[4255]["filed"]

        self.assertEqual(capture_historical_docket.identifier(4255, "2011", filed_earlier), "04255/2010-PE")
        self.assertEqual(capture_historical_docket.identifier(4255, "2011", "2015-03-03"), "04255/2014-CR")


class ApprovalTest(unittest.TestCase):
    def test_on_the_portal_the_detail_tells_which_steps_approved_something(self):
        for date, detail, approves in (
            ("2023-05-11", "ASISTENCIA Y VOTACIÓN", True),
            ("2023-05-11", "ASISTENCIA Y VOTACIÓN - RECONSIDERACIÓN (RECHAZADA)", False),
            ("2023-05-11", "ASISTENCIA Y VOTACIÓN - EXONERACIÓN DE LA SEGUNDA VOTACIÓN (NO ALCANZÓ EL NÚMERO DE VOTOS)", False),
            ("2023-05-11", "OFICIO DEL CONGRESISTA", False),
            ("2008-05-22", "La ficha de seguimiento imprime «Aprobado».", True),
        ):
            with self.subTest(date=date, detail=detail):
                step = {"date": date, "state": "APROBADO EN PRIMERA VOTACIÓN", "detail": detail}
                self.assertEqual(bill_files.is_approval(step), approves)


class LinkTest(unittest.TestCase):
    def test_an_act_has_the_same_publication_date_in_every_text(self):
        property_tax = ("tributacion", {"ley-27616": "2001-12-29", "ley-27305": "2000-07-14"})

        self.assertEqual(
            bill_files.gather_publications([property_tax, ("municipalidades", {"ley-27616": "2001-12-29"})]),
            {"ley-27616": "2001-12-29", "ley-27305": "2000-07-14"},
        )
        with self.assertRaisesRegex(ValueError, "ley-27616.*2001-12-29 in tributacion, 2004-12-29 in municipalidades"):
            bill_files.gather_publications([property_tax, ("municipalidades", {"ley-27616": "2004-12-29"})])

    def test_a_law_whose_annotation_only_announces_the_text_is_among_those_that_amend(self):
        for law, amended in (
            ("ley-26182", "pe-ley-beneficios-sociales-dl-688 · 11"),
            ("ley-28577", "pe-codigo-penal-dl-635 · 47"),
            ("ley-26827", "pe-codigo-procesal-civil-dl-768 · 65"),
        ):
            with self.subTest(law=law):
                self.assertIn(amended, ask("bill-file", law).stdout.splitlines())
