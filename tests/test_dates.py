"""From which day each change governs the text."""

import unittest

from tests.support import LawTest, ask

CIVIL = "pe-codigo-civil-dl-295"
CIVIL_PROCEDURE = "pe-codigo-procesal-civil-dl-768"
CRIMINAL = "pe-codigo-penal-dl-635"
CRIMINAL_PROCEDURE = "pe-codigo-procesal-penal-dl-957"
TAX = "pe-codigo-tributario-dl-816"
JUDICIARY = "pe-ley-organica-poder-judicial-tuo-ds-017-93-jus"
CUSTOMS = "pe-ley-general-aduanas-dleg-1053"
RECEIPTS = "pe-reglamento-comprobantes-pago-rs-007-99-sunat"


class StartTest(LawTest):
    def check_histories(self, cases):
        """Each case is (law, unit, start of a line of its history)."""
        for law, unit, line in cases:
            with self.subTest(law=law, unit=unit):
                self.assertRegex(self.history(law, unit), rf"(?m)^{line}\b")

    def test_the_commencement_clause_of_the_law_sets_the_date(self):
        self.check_histories([
            (CRIMINAL, "307-A", "2012-03-15\tdecreto-legislativo-1102"),
            (CRIMINAL, "102", "2019-02-02\tdecreto-legislativo-1373"),
            (CRIMINAL, "36", "2020-02-14\tdecreto-de-urgencia-019-2019"),
            (CRIMINAL, "243-B", "2002-03-24\tley-27649"),
            (CRIMINAL_PROCEDURE, "248", "2017-03-30\tdecreto-legislativo-1301"),
        ])

    def test_a_range_of_articles_starts_on_the_date_that_the_law_sets(self):
        law = "pe-codigo-penal-militar-policial-dleg-1094"
        starts = {"142": "2010-09-02", "143": "2011-01-01", "311": "2011-01-01", "312": "2010-09-02"}
        self.check_histories([(law, article, f"{start}\t{law}") for article, start in starts.items()])

    def test_the_constitution_of_1979_gives_sixteen_days_to_the_law_without_a_clause(self):
        self.check_histories([
            (CRIMINAL, "1", "1991-04-24\tpe-codigo-penal-dl-635"),
            (CRIMINAL, "195", "1992-03-13\tley-25404"),
            (CRIMINAL, "20", "1992-06-21\tdecreto-ley-25564"),
            (CIVIL, "1599", "1991-12-13\tdecreto-legislativo-757"),
            (CIVIL, "2", "1993-07-28\tresolucion-ministerial-010-93-jus"),
        ])

    def test_a_law_starts_later_only_in_the_articles_that_its_clause_names(self):
        self.check_histories([
            (TAX, "87", "2022-02-19\tdecreto-legislativo-1523"),
            (TAX, "106", "2023-03-01\tdecreto-legislativo-1523"),
            (CIVIL_PROCEDURE, "419", "2015-02-10\tley-30293"),
            (CIVIL_PROCEDURE, "167", "2015-06-19\tley-30293"),
            (CRIMINAL, "309", "2008-10-03\tley-29263"),
            (CRIMINAL, "310", "2009-01-01\tley-29263"),
            (CRIMINAL, "310-A", "2009-01-01\tley-29263"),
            (CRIMINAL, "310-B", "2009-01-01\tley-29263"),
            (CRIMINAL, "310-C", "2009-01-01\tley-29263"),
        ])

    def test_each_clause_of_an_act_dates_the_articles_of_the_law_that_it_names(self):
        self.check_histories([
            ("pe-ley-responsabilidad-personas-juridicas-ley-30424", "2", "2023-05-14\tley-31740"),
            ("pe-ley-penal-tributaria-dleg-813", "17", "2023-11-13\tley-31740"),
        ])

    def test_the_annotation_says_in_several_ways_when_it_starts_to_govern(self):
        starts = ("3", "2006-05-01"), ("4", "2004-07-15"), ("4", "2017-10-01"), ("1", "2013-06-01")
        self.check_histories([(RECEIPTS, article, start) for article, start in starts])

    def test_an_article_added_again_takes_the_date_of_its_law(self):
        law = "pe-ley-zona-franca-tacna-ley-27688"
        self.check_histories([(law, "8", "2005-07-06\tley-28569"), (law, "8", "2005-08-17\tley-28599")])

    def test_the_clarification_of_a_ruling_is_an_act_of_its_own_with_the_effects_of_the_ruling(self):
        line = "2005-10-31\texpediente-0023-2003-ai-tc-aclaracion"
        self.check_histories([("pe-ley-organica-ministerio-publico-dl-52", "64", line)])

    def test_the_civil_code_respects_the_deferred_starts(self):
        for article, before, after, change in (
            ("510", "2018-02-10", "2018-02-11", "+La tutela de los niños y adolescentes"),
            ("481", "2024-06-04", "2024-06-05", "-No es necesario investigar"),
            ("1130", "2025-03-02", "2025-03-03", "Régimen de Garantía Mobiliaria."),
        ):
            with self.subTest(article=article):
                self.assertIn(change, self.difference(CIVIL, article, before, after).stdout)

    def test_the_articles_of_an_added_chapter_start_with_it(self):
        chapter = self.history(CIVIL, "659-H")
        self.assertIn("2018-09-05\tdecreto-legislativo-1384", chapter)
        self.assertNotIn("1984-11-14", chapter)

        for article in ("437-A", "437-B", "437-C"):
            with self.subTest(article=article):
                self.assertTrue(self.history(CRIMINAL, article).startswith("2026-05-17\tley-32595\t"))

    def test_a_deferred_law_does_not_replace_the_text_of_another_published_later(self):
        for article, day, deferred, later in (
            ("279", "2016-07-06", "ley-30299", "decreto-legislativo-1237"),
            ("296", "2007-11-20", "ley-29037", "decreto-legislativo-982"),
        ):
            with self.subTest(article=article):
                history = self.history(CRIMINAL, article)

                self.assertIn(f"\t{later}\t", history)
                self.assertNotIn(f"\t{deferred}\t", history)
                self.assertIn(f"antes de que {deferred} entrara en vigor", self.notices(CRIMINAL, article, day))

    def test_a_deferred_law_governs_the_items_that_nobody_rewrote(self):
        article = self.text(CRIMINAL_PROCEDURE, "230", "2014-07-01")

        self.assertIn("6. La interceptación no puede durar más de sesenta", article)
        self.assertEqual(article.count("4. Los concesionarios de servicios públicos"), 1)
        self.assertIn("2016-07-06\tley-30299\t", self.history(CRIMINAL, "279-C"))

    def test_a_deferred_paragraph_waits_for_its_date_and_the_rest_of_the_article_governs(self):
        equality = "pe-ley-igualdad-oportunidades-ley-32535"
        before, after = (self.text(equality, "11", day) for day in ("2026-07-05", "2026-07-06"))

        for text in (before, after):
            self.assertIn("a) El Ministerio de la Mujer", text)
        self.assertNotIn("b) La Presidencia del Consejo de Ministros", before)
        self.assertIn("b) La Presidencia del Consejo de Ministros", after)

    def test_a_published_paragraph_that_does_not_govern_yet_is_announced(self):
        elections, paragraph = "pe-ley-organica-elecciones-ley-26859", "De conformidad con lo dispuesto por el artículo 90"
        before = self.show(elections, "21", "2026-08-01")
        after = self.text(elections, "21", "2026-08-02")

        self.assertIn("El Senado está compuesto", before.stdout)
        self.assertNotIn(paragraph, before.stdout)
        self.assertIn("ley-32245 was published before this date and is in force since 2026-08-02", before.stderr)
        self.assertIn("El Senado está compuesto", after)
        self.assertIn(paragraph, after)

    def test_the_last_paragraph_of_a_deferred_item_waits_for_the_date_of_its_law(self):
        text = "cuya ejecución sólo pueda realizarse de forma presencial"

        self.assertNotIn(text, self.text(TAX, "104", "2023-02-28"))
        self.assertIn(text, self.text(TAX, "104", "2023-03-01"))

    def test_a_law_does_not_govern_before_it_is_published_even_if_it_names_an_earlier_day(self):
        ombudsman = "pe-ley-organica-defensoria-pueblo-ley-26520"
        in_force = self.text(ombudsman, "9-A", "2015-12-23")

        self.assertIn("added from 2015-12-23 by ley-30394", self.text(ombudsman, "9-A", "2015-12-22"))
        self.assertIn("implementa y ejecuta el Mecanismo", in_force)
        self.assertNotIn("INICIACION DE LA INVESTIGACION", in_force)

    def test_an_article_starts_before_its_law_without_the_item_that_waits(self):
        before, after = (self.text(CUSTOMS, "31", day) for day in ("2008-07-10", "2009-03-17"))

        self.assertIn("\nc) Contar con", before)
        self.assertNotIn("\nd) Estar localizado", before)
        self.assertIn("\nd) Estar localizado", after)

    def test_an_article_with_a_single_paragraph_in_force_is_not_shown_earlier(self):
        early = self.text(CUSTOMS, "150", "2008-09-01")
        earlier = ask("show", "150", "--law", CUSTOMS, "--date", "2008-07-10")

        self.assertIn("\na) En la importación para el consumo, bajo despacho anticipado", early)
        self.assertNotIn("\nb) ", early)
        self.assertEqual(earlier.returncode, 1)
        self.assertIn("date before the coverage of the article 150", earlier.stderr)


class AwaitingTest(LawTest):
    """Changes whose start depends on another act."""

    def test_a_change_governs_from_the_approval_of_the_regulation_that_it_waits_for(self):
        regional = "pe-ley-organica-gobiernos-regionales-ley-27867"

        self.assertNotIn("respecto de las microempresas", self.text(regional, "48", "2013-08-07"))
        self.assertIn("respecto de las microempresas", self.text(regional, "48", "2013-08-08"))

    def test_a_change_that_waited_for_a_regulation_that_was_never_published_does_not_alter_the_text(self):
        article = self.text("pe-decreto-inversion-proyectos-irrigacion-dleg-994", "3")

        self.assertIn("\n3.2. Para los fines de esta norma, las tierras eriazas", article)
        self.assertEqual(article.count("\n3.2."), 1)

    def test_decree_1757_does_not_change_the_text_the_day_after_its_publication(self):
        for article in ("473", "477", "480"):
            with self.subTest(article=article):
                result = self.difference(CRIMINAL_PROCEDURE, article, "2026-12-15", "2026-12-16")

                self.assertNotIn("+++ 2026-12-16", result.stdout)
                self.assertIn("vigencia pendiente de la publicación del decreto supremo", result.stderr)

    def test_an_article_without_a_start_date_is_not_in_the_original_text(self):
        article = self.text(CRIMINAL, "29-A", "2000-01-01")

        self.assertIn("added by ley-29499, without an established start date", article)
        self.assertNotIn("se cumplirá de la siguiente forma", article)

    def test_a_conditional_addition_stays_pending(self):
        for article in ("271-A", "272-A"):
            with self.subTest(article=article):
                text = self.text(CRIMINAL, article, "2026-12-25")

                self.assertIn("Not in force until its regulation is published.", text)
                self.assertNotIn("pena privativa", text)
                self.assertIn(
                    "not yet in force\tley-32329\thttps://busquedas.elperuano.pe/dispositivo/NL/2398238-3",
                    self.history(CRIMINAL, article),
                )

    def test_a_conditional_amendment_keeps_the_text_in_force(self):
        for article in ("296-A", "299"):
            with self.subTest(article=article):
                self.assertIn("awaiting-regulation", self.notices(CRIMINAL, article))
                self.assertNotIn("ley-32195", self.history(CRIMINAL, article))

        self.assertIn(f"{CRIMINAL} · 296-A, 299", ask("bill-file", "ley-32195").stdout)

    def test_the_text_warns_about_the_annotations_without_a_date(self):
        article = self.show(CRIMINAL, "52")

        self.assertIn("Artículo 52", article.stdout)
        self.assertNotIn("entrada en vigor sin fecha calculable", article.stderr)
        self.assertIn("La Ley 29499 remite el inicio a calendarios", article.stderr)


class TerritoryTest(LawTest):
    def check_notices(self, law, cases):
        """Each case is (article, day, district or None, notice)."""
        for article, day, district, notice in cases:
            with self.subTest(article=article, day=day, district=district, notice=notice):
                place = ("--district", district) if district else ()
                self.assertIn(notice, self.notices(law, article, day, *place))

    def test_it_says_whether_the_code_of_criminal_procedure_governed_in_the_district(self):
        self.check_notices(CRIMINAL_PROCEDURE, [
            ("230", "2017-06-30", "Callao", "the law did not yet apply in Callao"),
            ("230", "2017-06-30", "Callao", "delitos de los artículos 382 a 401 del Código Penal» since 2011-04-01"),
            ("230", "2017-07-01", "Callao", "The law applies in Callao since 2017-07-01"),
            ("268", "2013-08-20", "Lima Centro", "in the whole country since 2013-08-20"),
            ("268", "2013-08-19", "Lima Centro", "did not yet apply in Lima"),
            ("344", "2010-09-15", "Lima", "en los procesos del artículo 2 del Decreto Legislativo 1097"),
            ("230", "2017-06-30", None, "29 of 34 judicial districts"),
        ])

    def test_the_code_for_adolescents_applies_by_parts(self):
        law = "pe-codigo-responsabilidad-penal-adolescentes-dl-1348"
        self.check_notices(law, [
            ("60", "2026-12-26", "Lima Norte", "did not yet apply in Lima Norte. It applies there since 2027-06-01"),
            ("160", "2026-12-26", "Lima Norte", "in the whole country since 2018-03-25"),
            ("181", "2026-12-26", "Lima Norte", "in the whole country since 2026-12-16"),
        ])
        self.assertNotIn("175-A.1", self.text(law, "175-A", "2026-12-26"))

    def test_a_repealed_article_that_still_applies_keeps_its_text_until_the_date_of_the_district(self):
        law = "pe-codigo-ninos-adolescentes-ley-27337"
        self.check_notices(law, [
            ("200", "2026-12-26", "Lima Norte", "It applies in Lima Norte until 2027-06-01"),
            ("200", "2027-06-01", "Lima Norte", "It no longer applies in Lima Norte since 2027-06-01"),
            ("200", "2026-12-26", None, "it applies in 34 of 34 judicial districts"),
        ])
        self.check_texts(law, [
            ("200", "2026-12-26", "sólo podrá ser detenido", None),
            ("200", "2027-06-01", "sólo podrá ser detenido", None),
            ("200", "2033-01-01", "Derogado desde 2018-03-25", None),
            ("229", "2026-12-26", "Derogado desde 2018-03-25", None),
            ("194", "2026-12-26", "Derogado desde 2015-09-24", None),
        ])

    def test_an_unknown_district_or_a_law_without_a_calendar_is_an_error(self):
        for law, district, reason in (
            (CRIMINAL_PROCEDURE, "Narnia", "unknown judicial district"),
            (CRIMINAL, "Lima", "has no calendar"),
        ):
            with self.subTest(law=law):
                result = ask("show", "1", "--law", law, "--district", district)

                self.assertEqual(result.returncode, 1)
                self.assertIn(reason, result.stderr)

    def test_a_requirement_that_starts_by_territory_is_announced(self):
        notice = "decreto-legislativo-1070 is in force since 2008-08-27 only in los distritos conciliatorios de Lima"
        self.check_notices(CIVIL_PROCEDURE, [("491", "2026-12-01", None, notice)])

    def test_a_territorial_notice_only_goes_with_the_articles_that_it_covers(self):
        mining = "pe-reglamento-registro-derechos-mineros-res-052-2004-sunarp"

        self.assertIn("only in la Oficina Registral de Trujillo", self.notices(mining, "10", "2026-06-01"))
        self.assertNotIn("Trujillo", self.notices(mining, "5", "2026-06-01"))


class SuspensionTest(LawTest):
    def test_a_suspended_article_says_so_only_while_the_suspension_lasts(self):
        enforcement = "pe-tuo-ley-ejecucion-coactiva-ds-018-2008-jus"
        for law, article, day, notice in (
            (JUDICIARY, "72", "1999-01-01", "Artículo: suspended since 1998-12-06 by ley-27009"),
            ("pe-ley-organica-ministerio-publico-dl-52", "30", "1997-01-01", "Segundo párrafo: suspended since 1996-06-20 by ley-26623"),
            (enforcement, "3", "2026-12-28", "Tercer párrafo: suspended since 2008-12-07 by decreto-supremo-018-2008-jus"),
        ):
            with self.subTest(law=law):
                self.assertIn(notice, self.notices(law, article, day))

        self.assertNotIn("suspended since", self.notices(JUDICIARY, "72", "2001-01-01"))

    def test_a_temporary_article_says_that_it_expired_until_another_law_extends_it(self):
        for day, expired in (("2010-12-31", False), ("2011-01-01", True), ("2011-06-20", False), ("2015-06-24", True)):
            with self.subTest(day=day):
                notices = self.notices("pe-ley-gratificaciones-ley-27735", "8-A", day)
                self.assertEqual("Artículo: expired since" in notices, expired)


if __name__ == "__main__":
    unittest.main()
