"""How each act changes the text: partial changes, repeals, rulings, corrections and renumbering."""

import unittest

from tests.support import LawTest, WithCopy, ask

CIVIL = "pe-codigo-civil-dl-295"
CIVIL_PROCEDURE = "pe-codigo-procesal-civil-dl-768"
CRIMINAL = "pe-codigo-penal-dl-635"
CRIMINAL_PROCEDURE = "pe-codigo-procesal-penal-dl-957"
CHILDREN = "pe-codigo-ninos-adolescentes-ley-27337"
ENFORCEMENT = "pe-codigo-ejecucion-penal-dl-654"
MILITARY = "pe-codigo-penal-militar-policial-dleg-1094"
TAX = "pe-codigo-tributario-dl-816"
JUDICIARY = "pe-ley-organica-poder-judicial-tuo-ds-017-93-jus"
ELECTIONS = "pe-ley-organica-elecciones-ley-26859"
ELECTORAL_BOARD = "pe-ley-organica-jurado-nacional-elecciones-ley-26486"
COMPTROLLER = "pe-ley-organica-contraloria-ley-27785"
MUNICIPALITIES = "pe-ley-organica-municipalidades-ley-27972"
CAREER = "pe-reglamento-carrera-administrativa-ds-005-90-pcm"
RECEIPTS = "pe-reglamento-comprobantes-pago-rs-007-99-sunat"
TRAFFIC = "pe-reglamento-nacional-transito-tuo-ds-016-2009-mtc"
VEHICLES = "pe-reglamento-registro-propiedad-vehicular-res-039-2013-sunarp"
CUSTOMS = "pe-ley-general-aduanas-dleg-1053"


class PartialChangeTest(LawTest):
    """An act replaces a part of the unit and the rest stays."""

    def test_the_partial_reforms_keep_the_items_of_article_36(self):
        for day in ("2007-10-19", "2009-11-20", "2013-01-18", "2013-01-19"):
            with self.subTest(day=day):
                text = self.text(CRIMINAL, "36", day)

                self.assertEqual(text.count("1. Privación de la función"), 1)
                self.assertEqual(text.count("7. Suspensión o cancelación"), 1)
                self.assertEqual("9. Incapacidad definitiva" in text, day == "2013-01-19")

    def test_the_procedural_reforms_keep_the_neighbouring_paragraphs(self):
        for article, eve, start, changed, neighbour in (
            ("TP-III", "2026-07-21", "2026-07-22", "No podrán seguirse", "La excepción a esta norma"),
            ("68", "2023-12-21", "2023-12-22", "l. Recibir la manifestación", "m) Reunir"),
            ("261", "2025-03-10", "2025-03-11", "a) No se presente", "b) El sorprendido"),
            ("289", "2024-10-10", "2024-10-11", "La calidad y cantidad", "No podrá imponerse"),
            ("472", "2026-02-12", "2026-02-13", "1. El Fiscal está facultado", "2. El Fiscal requerirá"),
            ("476-A", "2018-03-12", "2018-03-13", "1. Si la información proporcionada", "2. El Fiscal decide"),
        ):
            with self.subTest(article=article):
                result = self.difference(CRIMINAL_PROCEDURE, article, eve, start)
                added = [line[1:] for line in result.stdout.splitlines() if line.startswith("+")]

                self.assertEqual(sum(line.startswith(changed) for line in added), 1)
                self.assertIn(f"\n {neighbour}", result.stdout)
                self.assertNotIn("Annotation", result.stderr)

    def test_an_act_that_changes_an_item_leaves_its_neighbours(self):
        law = "pe-ley-modernizacion-seguridad-social-salud-ley-26790"
        port_workers = "a.4) Los trabajadores portuarios"
        self.check_texts(law, [
            ("12", "2002-11-16", None, port_workers),
            ("12", "2002-11-17", port_workers, None),
            ("12", "2002-11-17", "remuneraciones de los últimos 4 meses", None),
            ("12", "2006-11-18", "remuneraciones de los últimos 12 meses", "remuneraciones de los últimos 4 meses"),
            ("12", "2006-11-18", "a) Subsidios por incapacidad temporal\n", None),
            ("12", "2006-11-18", "a.1) Tienen derecho", None),
            ("12", "2006-11-18", "a.3) El derecho", None),
            ("12", "2006-11-18", port_workers, None),
        ])

    def test_a_law_changes_only_the_subsection_that_it_cites(self):
        self.check_texts(MUNICIPALITIES, [
            ("73", "2018-04-18", None, "frente al cambio climático"),
            ("73", "2018-04-19", "frente al cambio climático", None),
            ("73", "2018-04-19", "3.2. Proponer la creación de áreas", None),
        ])
        text = self.text(MUNICIPALITIES, "73", "2018-04-19")
        self.assertEqual(text.count("Formular, aprobar, ejecutar y monitorear los planes"), 1)

    def test_a_partial_replacement_leaves_what_does_not_change_after_it(self):
        text = self.text(CRIMINAL, "20", "2026-12-25")

        places = [text.index(words) for words in (
            "b) Necesidad racional del medio",
            "c) Falta de provocación suficiente",
            "4. El que, ante un peligro actual",
        )]
        self.assertEqual(places, sorted(places))

    def test_two_identical_annotations_change_one_paragraph_each(self):
        law = "pe-regimen-pensiones-servicios-civiles-dl-20530"

        self.assertEqual(self.text(law, "32", "2005-06-12").count("de viudez"), 2)
        self.check_texts(law, [("32", "2005-06-13", "La pensión se otorga de acuerdo a las normas siguientes", "de viudez")])

    def test_an_annotation_on_the_last_two_paragraphs_dates_both(self):
        for paragraph in ("No pueden ser candidatos a los cargos de Congresista", "Tampoco pueden ser candidatos a los cargos"):
            self.check_texts(ELECTIONS, [
                ("113", "2018-01-09", None, paragraph),
                ("113", "2018-01-10", paragraph, None),
            ])

    def test_a_title_and_its_opening_are_replaced_together(self):
        before, after = "deberán ser entregados en la oportunidad", "deberán ser emitidos y otorgados en la oportunidad"
        self.check_texts(RECEIPTS, [
            ("5", "2008-12-31", before, after),
            ("5", "2009-01-01", after, before),
        ])

    def test_a_rewritten_opening_does_not_date_the_next_articles(self):
        for article in ("50", "52", "55"):
            with self.subTest(article=article):
                self.assertRegex(self.history(TAX, article), r"\A2013-06-23\t")

    def test_the_law_of_the_judiciary_changes_only_the_matter_that_each_law_quotes(self):
        requirements = "con la cuantía y los requisitos señalados por el Consejo Ejecutivo"
        self.check_texts(JUDICIARY, [
            ("57", "1996-09-21", "2.- De las acciones individuales sobre cese de hostilidad;", None),
            ("57", "1996-09-22", requirements, "cese de hostilidad"),
            ("57", "2004-12-29", "4. De los procesos referidos al derecho alimentario", requirements),
        ])

    def test_each_law_leaves_one_item_on_electoral_education(self):
        for day, current, removed in (
            ("2005-07-20", "no será ejercida durante los procesos", "permanente e ininterrumpida"),
            ("2005-07-21", "permanente e ininterrumpida sin perjuicio", "no será ejercida durante los procesos"),
            ("2011-05-21", "Escuela Electoral y de Gobernabilidad", "permanente e ininterrumpida sin perjuicio"),
        ):
            self.check_texts(ELECTORAL_BOARD, [("5", day, current, removed)])
            text = self.text(ELECTORAL_BOARD, "5", day)
            self.assertEqual(text.count("Desarrollar programas de educación electoral"), 1)

    def test_a_law_also_changes_what_the_capture_does_not_annotate(self):
        self.check_texts("pe-ley-organica-gobiernos-regionales-ley-27867", [
            ("21", "2022-03-06", "El Presidente Regional tiene las siguientes atribuciones:", None),
            ("21", "2022-03-07", "El Gobernador Regional tiene las siguientes atribuciones:", "El Presidente Regional tiene"),
        ])
        self.check_texts(CIVIL_PROCEDURE, [
            ("122", "2001-10-06", "salvo los decretos que no requerirán", None),
            ("122", "2001-10-07", "salvo los decretos que no requieren cumplir", None),
            ("827", "2018-09-04", "La solicitud será formulada por:", None),
            ("827", "2018-09-05", "La solicitud es formulada por:", None),
        ])

    def test_an_annotation_is_read_although_spij_joins_a_notice_to_it(self):
        self.check_texts(CHILDREN, [
            ("77", "2015-05-07", None, "183-B"),
            ("77", "2015-05-08", "183-B", None),
        ])
        self.assertIn("*Apoyo de de las Fuerzas Armadas y la Policía Nacional*", self.text(MILITARY, "231"))


class AdditionTest(LawTest):
    """A unit or a paragraph starts with the act that adds it."""

    def test_an_added_item_appears_on_the_date_of_its_act(self):
        for law, unit, eve, start, item in (
            ("pe-reglamento-recursos-hidricos-ds-001-2010-ag", "103", "2017-11-16", "2017-11-17", "103.4 El Marco Metodológico es aprobado"),
            ("pe-tuo-reglamento-general-registros-publicos-res-126-2012-sunarp", "43-A", "2025-07-31", "2025-08-01", "\n43.a.2 En los supuestos antes mencionados"),
            ("pe-ley-policia-nacional-dleg-1267", "2", "2018-09-16", "2018-09-17", "\n7-A) Prevenir e investigar"),
            (MUNICIPALITIES, "133", "2025-06-16", "2025-06-17", "deben ser como mínimo el 75 %"),
            ("pe-ley-27444-tuo", "44", "2023-05-26", "2023-05-27", "\n44.3. El TUPA y la norma de aprobación"),
        ):
            self.check_texts(law, [(unit, eve, None, item), (unit, start, item, None)])

    def test_an_added_item_does_not_close_or_date_its_neighbours(self):
        police = "pe-ley-policia-nacional-dleg-1267"
        for day in ("2018-09-16", "2018-09-17"):
            self.assertIn("\n7) Prevenir, combatir, investigar", self.text(police, "2", day))

        for day in ("2025-06-16", "2025-06-17"):
            text = self.text(MUNICIPALITIES, "133", day)
            self.assertEqual(text.count("Son recursos de la municipalidad de centro poblado"), 1)
            self.assertEqual(text.count("4. Otros recursos que resulten de convenios"), 1)

    def test_an_added_item_keeps_the_date_of_each_later_change(self):
        self.check_texts(TAX, [
            ("87", "2016-12-31", None, "asistencia administrativa mutua, para lo cual"),
            ("87", "2018-08-02", "para lo cual los administrados deben:", "15.4 Realizar"),
            ("87", "2018-08-02", "15.2 Concurrir a las oficinas de la SUNAT", None),
            ("87", "2018-08-03", "para lo cual los administrados, entre otros, deben:", None),
            ("87", "2018-08-03", "15.4 Realizar", None),
        ])

    def test_an_added_unit_says_from_when_it_exists(self):
        ombudsman = "pe-ley-organica-defensoria-pueblo-ley-26520"
        for law, unit, eve, start, act, text in (
            ("pe-reglamento-ley-gas-natural-ds-040-99-em", "19", "2009-06-09", "2009-06-10", "decreto-supremo-048-2009-em", "*Prohibición del venteo de Gas Natural*"),
            ("pe-reglamento-cas-ds-075-2008-pcm", "complementarias-transitorias-quinta", "2011-07-27", "2011-07-28", "decreto-supremo-065-2011-pcm", "*Competencia del Tribunal del Servicio Civil*"),
            (ombudsman, "9-A", "2015-12-22", "2015-12-23", "ley-30394", "implementa y ejecuta el Mecanismo"),
        ):
            with self.subTest(law=law):
                before = self.show(law, unit, eve)

                self.assertIn(f"added from {start} by {act}", before.stdout + before.stderr)
                self.assertIn(text, self.text(law, unit, start))

        self.assertNotIn("INICIACION DE LA INVESTIGACION", self.text(ombudsman, "9-A", "2015-12-23"))

    def test_an_added_title_starts_and_ends_with_its_acts(self):
        lines = self.history("pe-ley-igv-isc-tuo-ds-055-99-ef", "titulo-iv").splitlines()

        added, repealed = (line.split("\t") for line in lines)
        self.assertEqual(added[:2] + added[-1:], ["2000-11-01", "ley-27350", "incorporado"])
        self.assertEqual(repealed[:2] + repealed[-1:], ["2001-05-01", "decreto-legislativo-918", "derogado"])

    def test_the_added_articles_follow_the_numbering_of_the_consolidated_text(self):
        self.check_texts(ENFORCEMENT, [
            ("71-A", "2025-05-11", "\n71-A.2 El tratamiento penitenciario busca mejorar capacidades", None),
            ("71-A", "2026-12-20", "Derogado desde 2026-12-20 por [decreto-legislativo-1761]", None),
        ])

    def test_a_provision_with_its_own_label_is_a_unit_with_its_date(self):
        self.check_texts(ELECTIONS, [
            ("transitorias-decimoctava", "2025-01-15", "La convocatoria a Elecciones Generales 2026", "porcentaje de libre designación"),
            ("transitorias-decimoctava", "2025-01-16", "porcentaje de libre designación", None),
            ("titulo-xvii", "2026-05-16", None, "La convocatoria a Elecciones Generales 2026"),
        ])
        self.check_texts(ELECTORAL_BOARD, [
            ("transitorias-tercera", "1995-07-06", "la Oficina General de Racionalización", None),
            ("transitorias-tercera", "1995-07-07", None, "la Oficina General de Racionalización"),
            ("complementaria-unica", "1995-07-06", "La renovación alternada de los miembros", None),
        ])

    def test_an_item_that_the_capture_omits_is_recovered_from_the_publication(self):
        self.check_texts(CRIMINAL, [("129-F", "2026-12-25", "5. La víctima tenga discapacidad, sea adulta mayor", None)])


class QuotationTest(LawTest):
    """The quoted text of an act can hold quotation marks of its own."""

    def test_a_quotation_inside_another_does_not_close_the_article(self):
        self.check_texts(CRIMINAL, [("105", "2007-07-23", "4. Prohibición a la sociedad, fundación, asociación, cooperativa", None)])
        self.check_texts("pe-ley-cas-dl-1057", [("6", "2012-04-07", "d) Un tiempo de refrigerio", None)])

    def test_a_quoted_paragraph_does_not_close_the_block_that_quotes_it(self):
        for article in ("45", "47", "60"):
            with self.subTest(article=article):
                self.assertRegex(self.history(COMPTROLLER, article), r"\A2011-04-06\tley-29622\t")

    def test_the_repeal_of_the_quoted_item_removes_the_whole_quotation(self):
        changes = self.difference(CRIMINAL_PROCEDURE, "modificatorias-y-derogatorias-segunda", "2004-11-23", "2004-11-24").stdout

        self.assertIn("\n-1. Si al concluir los procesos", changes)
        self.assertIn("\n-2. El haber procedido", changes)
        self.assertIn("\n 2. “Artículo 4", changes)


class RepealTest(LawTest):
    def test_a_repealed_article_says_which_act_repealed_it(self):
        for law, article, start, act in (
            (CIVIL, "2030", "1995-07-13", "ley-26497"),
            (CIVIL_PROCEDURE, "703", "2008-06-29", "decreto-legislativo-1069"),
            (CIVIL_PROCEDURE, "835", "2025-06-08", "ley-32377"),
            (JUDICIARY, "69", "2001-10-26", "ley-27539"),
            (JUDICIARY, "111", "1996-04-12", "ley-26586"),
            (JUDICIARY, "223", "1994-12-08", "ley-26397"),
            (JUDICIARY, "254", "1996-04-12", "ley-26586"),
        ):
            self.check_texts(law, [(article, start, f"Derogado desde {start} por [{act}]", None)])
        self.check_texts(JUDICIARY, [("252", "2026-01-01", "Para ser Secretario de Juzgado", None)])

    def test_an_article_repealed_and_added_again_shows_its_new_text(self):
        self.check_texts(CIVIL, [
            ("2030", "1996-04-19", "\n1. Las resoluciones en que se declare la incapacidad", None),
            ("2030", "1996-04-19", "\n2. Las resoluciones que declaren la desaparición", None),
        ])
        self.assertNotIn("Annotation", self.notices(CIVIL, "2030", "1996-04-19"))

    def test_the_repeal_of_a_chapter_closes_all_its_articles(self):
        for law, articles, eve, start, text in (
            (CAREER, ("67", "73"), "2010-01-17", "2010-01-18", "capacitación"),
            ("pe-ley-conciliacion-ley-26872", ("31", "32"), "2008-08-26", "2008-08-27", "Junta Nacional"),
        ):
            for article in articles:
                self.check_texts(law, [(article, eve, text, None), (article, start, f"Derogado desde {start}", None)])

    def test_the_repeal_of_only_the_title_of_a_chapter_keeps_its_articles(self):
        self.check_texts(CRIMINAL, [("129", "2000-01-01", "Formas agravadas", "Derogado")])

    def test_the_repeal_of_the_act_that_added_a_text_removes_it(self):
        benefits = "pe-reglamento-cts-ds-004-97-tr"
        self.check_texts(benefits, [
            ("complementaria-final-unica", "2014-06-13", "depósitos semestrales", None),
            ("complementaria-final-unica", None, "Derogado desde 2014-06-14", None),
        ])
        self.check_texts(CAREER, [
            ("139", "1999-06-16", "patrocinio", None),
            ("139", "1999-06-17", None, "patrocinio"),
        ])

    def test_a_resolution_of_the_registry_repeals_the_article(self):
        last = self.history(VEHICLES, "18").splitlines()[-1]

        self.assertRegex(last, r"\A2014-09-19\tresolucion-226-2014-sunarp-sn\t.*derogado\Z")

    def test_a_subitem_repealed_before_it_starts_does_not_close_its_item(self):
        self.check_texts(RECEIPTS, [(
            "20", "2015-11-02",
            "\n1.4 El traslado de bienes correspondiente a diferentes destinatarios",
            "(iii) La representación impresa de la factura electrónica",
        )])

    def test_an_annotation_joined_to_the_text_is_cut_and_repeals_the_provision(self):
        diplomats = "pe-ley-servicio-diplomatico-ley-28091"

        self.check_texts(diplomats, [("transitorias-segunda", "2009-01-20", "a partir del quinto proceso anual de ascensos", "(*)")])
        self.assertRegex(self.history(diplomats, "transitorias-segunda"), r"2009-01-21\tley-29318\t.*derogado")

    def test_a_double_repeal_restores_article_404_and_closes_article_296_a(self):
        self.check_texts(CRIMINAL, [
            ("296-A", "1991-12-12", "ni mayor de diez años", None),
            ("296-A", "1992-02-11", "Derogado desde 1992-02-11 por [ley-25399]", None),
            ("296-A", "1992-04-12", "ni mayor de dieciocho años", None),
            ("404", "1992-02-10", "ni mayor de quince años", None),
            ("404", "1992-02-11", "ni mayor de cuatro años", None),
            ("404", "1992-04-12", "ni mayor de seis años", None),
        ])

    def test_a_reused_number_keeps_the_period_in_which_it_was_repealed(self):
        self.check_texts(CRIMINAL, [
            ("323", "1992-05-06", "tengan por resultado su desaparición", None),
            ("323", "1992-05-07", "Derogado desde 1992-05-07", None),
            ("323", "2000-05-30", "por su diferencia racial", None),
        ])


class RenumberingTest(LawTest):
    def test_a_relocated_text_stays_under_its_old_number_until_then(self):
        two_people = "6. El hecho es cometido por dos o más personas."
        self.check_texts(CRIMINAL, [
            ("153-A", "2021-03-30", two_people, "estado de gestación"),
            ("129-B", "2021-03-30", None, "El hecho es cometido"),
            ("129-B", "2021-03-31", two_people, None),
            ("129-B", "2021-03-31", "7. La víctima se encuentra en estado de gestación.", None),
        ])

    def test_the_sole_article_becomes_article_1(self):
        self.check_texts("pe-ley-atencion-preferente-ley-27408", [
            ("unico", "2006-03-11", "Dispóngase que en los lugares de atención", None),
            ("1", "2006-03-11", None, "lugares de atención"),
            ("1", "2006-03-12", "Dispónese que en los lugares de atención", None),
            ("unico", "2006-03-12", None, "lugares de atención"),
        ])


class RulingTest(LawTest):
    def test_a_ruling_removes_only_the_unconstitutional_words(self):
        for law, cases in {
            CRIMINAL: [
                ("20", "2026-01-23", "con excepción de los adolescentes", "2. El menor de dieciocho años.\n"),
                ("20", "2026-01-24", "2. El menor de dieciocho años.\n", "adolescentes"),
                ("22", "2026-01-23", "entre dieciséis y menos de veintiún", "cuando el agente tenga menos"),
                ("22", "2026-01-24", "cuando el agente tenga menos de veintiún", "entre dieciséis"),
            ],
            "pe-codigo-responsabilidad-penal-adolescentes-dl-1348": [
                ("TP-I", "2026-01-24", "características personales.\n", "responsabilidad penal ordinaria"),
            ],
            CHILDREN: [
                ("75", "2022-12-03", "Decreto Ley 25475", "183-B del Código Penal.\n"),
                ("75", "2022-12-04", "182-A, 183, 183-A y 183-B del Código Penal.\n", "Decreto Ley 25475"),
            ],
            CIVIL: [
                ("337", "1996-01-01", "La sevicia, la injuria grave y", "La injuria grave son"),
                ("337", "2000-01-01", "La injuria grave son apreciadas", "La sevicia, la injuria"),
            ],
            CIVIL_PROCEDURE: [
                ("648", "1997-03-07", "1. Los Bienes del Estado", None),
                ("648", "1997-03-08", "2. Los bienes constituidos en patrimonio familiar", "1. Los Bienes del Estado"),
            ],
        }.items():
            self.check_texts(law, cases)

    def test_the_electoral_rulings_remove_only_the_unconstitutional_phrase(self):
        for article, eve, start, removed, kept in (
            ("107", "2022-12-03", "2022-12-04", "violación de la libertad sexual; el impedimento", "violación de la libertad sexual."),
            ("113", "2022-12-03", "2022-12-04", "violación de la libertad sexual; el impedimento", "violación de la libertad sexual."),
            ("191", "2001-04-05", "2001-04-06", "sólo se pueden difundir proyecciones", "En caso de incumplimiento, se sancionará"),
        ):
            self.check_texts(ELECTIONS, [(article, eve, removed, None), (article, start, kept, removed)])

    def test_the_law_of_the_comptroller_follows_the_rulings_and_the_law_that_rewrites_it(self):
        self.check_texts(COMPTROLLER, [
            ("11", "2024-08-01", "señalados en las normas reglamentarias", "que se hayan considerado.\n"),
            ("11", "2024-08-02", "que se hayan considerado.\n", "señalados en las normas reglamentarias"),
            ("46", "2019-04-26", "Constituyen conductas infractoras graves", "Declarado inconstitucional"),
            ("46", "2019-04-27", "Declarado inconstitucional, sin efecto desde 2019-04-27", "Derogado"),
            ("46", "2024-08-01", "6. El incumplimiento funcional, en situaciones de emergencia", "Declarado inconstitucional"),
            ("46", "2024-08-02", "Si el perjuicio es económico, la infracción es muy grave.", "grave afectación al servicio público"),
            ("46", "2024-08-02", "7. Actuar sin diligencia debida", "6. El incumplimiento funcional"),
            ("29", "2018-03-28", "g) Haber sido durante", "h) Mantener afiliación"),
            ("29", "2018-03-29", "h) Mantener afiliación", "\ny) "),
            ("22", "2018-03-29", "de la Contraloría General de la República, las siguientes:", "COMUNICADO"),
            ("17", "2018-03-29", "El Titular de la entidad tiene la obligación", "COMUNICADO"),
        ])

    def test_a_ruling_that_prints_the_remaining_text_replaces_the_old_one(self):
        self.check_texts(MILITARY, [
            ("68", "2015-08-22", "delitos de rebelión, sedición o motín", None),
            ("68", "2015-08-23", "delitos de sedición o motín", "rebelión"),
        ])
        self.check_texts("pe-ley-pensiones-personal-militar-policial-dleg-1133", [
            ("complementarias-finales-tercera", "2019-05-17", "Mayor | Capitán de Corbeta | Mayor | Mayor | 30%", None),
            ("complementarias-finales-tercera", "2019-05-18", "además del ingreso por el trabajo desempeñado, su pensión.", "Capitán de Corbeta"),
        ])

    def test_a_paragraph_that_a_ruling_annulled_is_rewritten_when_the_later_law_governs(self):
        annulled = "Los conflictos de competencia entre el Fuero Militar Policial y el Poder Judicial"
        rewritten = "Las contiendas de competencia entre el Fuero Militar Policial y el Poder Judicial"
        self.check_texts("pe-ley-fuero-militar-policial-ley-29182", [
            ("4", "2009-12-25", annulled, rewritten),
            ("4", "2009-12-26", None, annulled),
            ("4", "2009-12-26", None, rewritten),
            ("4", "2011-01-01", rewritten, annulled),
        ])

    def test_the_annulment_of_a_regulation_brings_back_the_previous_text(self):
        outsourcing = "pe-reglamento-tercerizacion-ds-006-2008-tr"
        original, annulled, restored = (self.text(outsourcing, "5", day) for day in ("2022-02-23", "2026-05-24", "2026-05-25"))

        self.assertIn("núcleo del negocio", annulled)
        self.assertNotIn("núcleo del negocio", restored)
        self.assertEqual(restored, original)

    def test_the_interpretation_of_a_ruling_is_announced_from_the_day_it_binds(self):
        for article, law, interpretation, eve, start in (
            ("20", CIVIL, "orden de prelación entre los apellidos", "2021-10-13", "2021-10-14"),
            ("1", "pe-ley-cas-dl-1057", "régimen “especial” de contratación laboral", "2010-09-20", "2010-09-21"),
            ("6", "pe-ley-presupuesto-2013-ley-29951", "beneficios de toda índole", "2017-07-27", "2017-07-28"),
        ):
            with self.subTest(law=law):
                self.assertNotIn(interpretation, self.notices(law, article, eve))
                self.assertIn(interpretation, self.notices(law, article, start))

    def test_the_ruling_on_age_is_announced_while_the_text_that_it_affects_governs(self):
        before, after, rewritten = (self.show(ENFORCEMENT, "TP-IV", day) for day in ("2026-01-23", "2026-01-24", "2026-12-20"))

        self.assertIn("internos de dieciséis a veintiún años", before.stdout)
        self.assertNotIn("Tribunal Constitucional", before.stderr)
        self.assertNotIn("dieciséis", after.stdout)
        self.assertIn("desde los 18 años", after.stderr)
        self.assertIn("4.1 La ejecución penal se rige", rewritten.stdout)
        self.assertNotIn("Tribunal Constitucional", rewritten.stderr)


class CorrectionTest(LawTest):
    """Official corrections of a publication (fe de erratas) and texts without a publication."""

    def test_an_amendment_takes_the_passage_from_the_correction(self):
        law = "pe-ley-sancion-certificacion-origen-ley-28412"
        self.check_texts(law, [
            ("6", "2008-07-01", "en los plazos que se otorguen", "posplazos"),
            ("6", "2008-07-01", "información clasificada como confidencial", None),
        ])

    def test_a_correction_made_by_law_changes_the_decree_that_was_repealed(self):
        self.check_texts(CHILDREN, [
            ("complementarias-primera", "2001-06-06", "Nº 044-99-JUS", None),
            ("complementarias-primera", "2001-06-07", "Nº 004-99-JUS", None),
        ])

    def test_the_consolidated_text_of_2026_keeps_its_numbering_and_its_correction(self):
        law = "pe-ley-27444-tuo-2026"
        early = ask("show", "143", "--law", law, "--date", "2026-04-30")
        self.assertEqual(early.returncode, 1, early.stdout)
        self.assertIn("date before the coverage", early.stderr)

        self.check_texts(law, [
            ("143", "2026-05-01", "\n143.1 El incumplimiento injustificado", None),
            ("143", "2026-05-01", "\n143.2 También alcanza solidariamente", None),
            ("154", "2026-05-01", "\n154.1 Las entidades disponen", None),
        ])
        self.assertIn("fe de erratas del 13 de mayo", self.notices(law, "143", "2026-05-01"))

    def test_a_text_without_a_publication_is_announced_only_while_it_governs(self):
        budget = "pe-ley-financiamiento-presupuesto-1982-ley-23337"
        act = "decreto-supremo-008-85-ef"

        self.assertNotIn(act, self.notices(budget, "3", "1983-01-01"))
        self.assertIn(f"publication of {act}", self.notices(budget, "3", "1986-01-01"))


class TableChangeTest(LawTest):
    def test_an_act_that_changes_only_the_table_keeps_its_footnote(self):
        text = self.text("pe-ley-fondo-compensacion-social-electrica-ley-27510", "3", "2017-01-01")

        self.assertIn("Sistema Interconectado | Urbano-Rural y Rural | 50,0% | 15,0\n", text)
        self.assertNotIn("62% del cargo", text)
        self.assertLess(text.index("23,25"), text.index("*El sector será considerado"))

    def test_the_tables_of_penalties_change_row_by_row(self):
        changes = self.difference(TAX, "tabla-2", "2023-06-30", "2023-07-01").stdout

        self.assertIn("\n+No solicitar o no verificar el número de RUC", changes)
        self.assertIn("| Numeral 8 | 50% de la UIT", changes)
        self.assertIn("\n No inscribirse en los registros", changes)

    def test_the_tables_of_traffic_change_by_infraction_code(self):
        changes = self.difference(TRAFFIC, "anexo-1-conductores", "2021-07-17", "2021-07-18").stdout

        self.assertIn("eventos no autorizados | Muy grave | Multa 24% UIT | 100 |", changes)
        self.check_texts(TRAFFIC, [
            ("anexo-2-peatones", "2010-08-16", "G.1 | Cruzar la calzada por lugar prohibido", None),
            ("anexo-2-peatones", "2026-04-22", "A.1 | Cruzar la calzada sin respetar las normas", None),
            ("anexo-1-conductores", "2026-04-22", "a) Superar el límite máximo establecido hasta en 10 km/h", "\nL.3 |"),
        ])


class SourceTest(LawTest):
    def test_the_history_links_each_change_to_its_publication(self):
        for law, unit, line in (
            ("pe-ley-27444-tuo", "218", "2024-08-31\tdecreto-legislativo-1633\thttps://busquedas.elperuano.pe/dispositivo/NL/2320348-1"),
            (TAX, "tabla-2", "2023-07-01\tdecreto-legislativo-1524\thttps://busquedas.elperuano.pe/dispositivo/NL/2040462-2"),
        ):
            with self.subTest(law=law):
                self.assertIn(line, self.history(law, unit))


class PartOfCaptureTest(WithCopy):
    def test_a_replaced_section_keeps_the_article_that_it_left_out(self):
        history = ask("history", "111", "--law", CUSTOMS)

        self.assertEqual(history.returncode, 0, history.stderr)
        self.assertRegex(history.stdout, r"2016-06-23\tdecreto-legislativo-1235\t\S+\tderogado\n")

    def test_a_correction_outside_the_parts_that_are_read_is_rejected(self):
        file = f"catalogo/normas/{CUSTOMS}/correcciones.json"
        corrections = self.read(file)
        self.write(file, [*corrections, {**corrections[0], "linea": "H967619:1"}])

        result = ask("show", "1", "--law", CUSTOMS, root=self.copy)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("['H967619:1']", result.stderr)


if __name__ == "__main__":
    unittest.main()
