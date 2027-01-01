"""How the capture is cut into units: their labels, titles, paragraphs and tables."""

import unittest

from laws import law_texts
from tests.support import LawTest, ask

CRIMINAL = "pe-codigo-penal-dl-635"
CRIMINAL_PROCEDURE = "pe-codigo-procesal-penal-dl-957"
TAX = "pe-codigo-tributario-dl-816"
MILITARY = "pe-codigo-penal-militar-policial-dleg-1094"
JUDICIARY = "pe-ley-organica-poder-judicial-tuo-ds-017-93-jus"
TRAFFIC = "pe-reglamento-nacional-transito-tuo-ds-016-2009-mtc"
HERITAGE = "pe-reglamento-patrimonio-cultural-ds-011-2006-ed"
WATER = "pe-reglamento-recursos-hidricos-ds-001-2010-ag"
VEHICLES = "pe-reglamento-registro-propiedad-vehicular-res-039-2013-sunarp"
REGIONAL = "pe-ley-organica-gobiernos-regionales-ley-27867"
COMMERCE = "pe-codigo-comercio-1902"
BUDGET_2013 = "pe-ley-presupuesto-2013-ley-29951"
INSPECTION = "pe-reglamento-inspeccion-trabajo-ds-019-2006-tr"


class LabelTest(LawTest):
    def check_contains(self, cases):
        """Each case is (law, unit, text that it has)."""
        for law, unit, text in cases:
            with self.subTest(law=law, unit=unit):
                self.assertIn(text, self.text(law, unit))

    def test_each_law_uses_its_own_names_of_units(self):
        self.check_contains([
            (TAX, "TP-IV", "# Norma IV del Título Preliminar"),
            (TAX, "finales-septuagesimo-cuarta", "La mención a convenios internacionales"),
            ("pe-ley-organica-recursos-geotermicos-ley-26848", "TP-I", "La presente Ley Orgánica norma lo relativo al aprovechamiento"),
            ("pe-codigo-justicia-militar-dl-23214", "libro-segundo-seccion-iv-titulo-decimo-cuarto", "DE LA EXTRADICION"),
            ("pe-ley-ministerio-ambiente-dleg-1013", "complementarias-modificatorias-primera", "Modifícase el artículo 2, párrafo segundo"),
            ("pe-reglamento-jornada-trabajo-ds-008-2002-tr", "final", "entrará en vigencia a partir del día siguiente"),
        ])

    def test_the_provisions_go_beyond_the_seventy_ninth(self):
        for ordinal, day in (
            ("octogesima", "2012-12-05"),
            ("nonagesima-sexta", "2013-01-01"),
            ("centesima", "2013-01-01"),
            ("centesima-trigesima", "2013-01-01"),
        ):
            with self.subTest(ordinal=ordinal):
                self.show(BUDGET_2013, f"complementarias-finales-{ordinal}", day)

    def test_the_provisions_without_an_ordinal_form_one_unit(self):
        final = self.text("pe-ley-reeleccion-presidencial-ley-26430", "finales")

        self.assertIn("# Disposiciones finales\n", final)
        self.assertIn("\n1. Los recursos personales y materiales", final)
        self.assertIn("\n6. Ningún candidato", final)

    def test_a_complementary_and_final_provision_is_a_unit(self):
        eighth = self.text(VEHICLES, "complementarias-y-finales-octava")

        self.assertIn("\nEl presente Reglamento entrará en vigencia de manera progresiva", eighth)
        self.assertNotIn("Expedición de publicidad masiva", eighth)

    def test_the_eleventh_provision_ends_where_the_twelfth_starts(self):
        provisions = "transitorias-complementarias-y-finales"
        eleventh, twelfth = (self.text(REGIONAL, f"{provisions}-{ordinal}") for ordinal in ("undecima", "duodecimo"))

        self.assertIn("eligen entre ellos a un Consejero Delegado", eleventh)
        self.assertNotIn("Direcciones Regionales Sectoriales", eleventh)
        self.assertIn("Direcciones Regionales Sectoriales", twelfth)

    def test_a_provision_with_a_letter_does_not_replace_the_one_of_the_same_ordinal(self):
        harassment = "pe-ley-hostigamiento-sexual-27942"
        first = self.text(harassment, "finales-y-complementarias-primera")

        self.assertIn("se investigan y sancionan conforme a la ley sobre la materia", first)
        self.assertIn("2009-11-09\tley-29430", self.history(harassment, "finales-y-complementarias-primera-a"))

    def test_a_heading_of_provisions_in_lower_case_opens_its_section(self):
        inspection = "pe-reglamento-inspeccion-trabajo-ds-020-2001-tr"
        employment = "pe-reglamento-ley-fomento-empleo-ds-001-96-tr"

        self.assertNotIn("Beneficio transitorio", self.text(inspection, "80"))
        self.check_contains([
            (inspection, "finales-segunda", "entra en vigencia el 1 de julio de 2001"),
            (employment, "complementarias-transitorias-derogatorias-y-finales-primera", "Artículo 2122 del Código Civil"),
        ])

    def test_two_articles_with_the_same_number_are_read_apart(self):
        rest = "pe-ley-descansos-remunerados-dl-713"

        self.assertIn("días feriados", self.text(rest, "5-repetido"))
        self.assertNotIn("días feriados", self.text(rest, "5"))

    def test_an_article_with_the_letter_joined_to_its_number_is_a_unit(self):
        self.assertIn("ámbito de aplicación de la sanción", self.text(INSPECTION, "46-A"))
        self.assertNotIn("ámbito de aplicación de la sanción", self.text(INSPECTION, "46"))

    def test_the_commercial_code_recovers_the_articles_that_the_capture_omits(self):
        before, after = (self.show(COMMERCE, "883", day) for day in ("1932-08-27", "1932-08-28"))

        self.assertIn("podrá constituirse en estado de suspensión de pagos", before.stdout)
        self.assertNotIn("suspensión de pagos", after.stdout)
        self.assertIn("private edition, not with the official publication", before.stdout + before.stderr)

        order = [unit for unit in law_texts.units(COMMERCE) if unit.isdigit()]
        self.assertEqual(order[order.index("882") :][:2], ["882", "883"])
        self.assertEqual(order[order.index("952") :][:2], ["952", "953"])


class TitleTest(LawTest):
    def test_the_title_belongs_to_its_article(self):
        for law, unit, title in (
            (TRAFFIC, "108", "Discapacidad posterior"),
            (MILITARY, "411", "Correlación entre sentencia y acusación"),
            (MILITARY, "199", "Derechos del Imputado"),
            (MILITARY, "231", "Apoyo de de las Fuerzas Armadas y la Policía Nacional"),
            (TAX, "171", "PRINCIPIOS DE LA POTESTAD SANCIONADORA"),
            ("pe-ley-generacion-electrica-ley-28832", "1", "Definiciones"),
            ("pe-ley-estibadores-transportistas-manuales-ley-29088", "14", "De las ayudas mecánicas y condiciones similares"),
        ):
            with self.subTest(law=law, unit=unit):
                self.assertIn(f"\n*{title}*\n", self.text(law, unit))

    def test_a_title_that_ends_in_a_period_belongs_to_the_next_article(self):
        title = "Carácter vinculante de las decisiones judiciales"

        self.assertNotIn(title, self.text(JUDICIARY, "3"))
        self.assertIn(title, self.text(JUDICIARY, "4"))

    def test_a_short_sentence_on_the_line_of_the_article_is_its_text(self):
        self.assertIn("\nLa pena, necesariamente, precisa de la lesión", self.text(CRIMINAL, "TP-IV"))

    def test_a_text_without_a_final_period_stays_in_its_article(self):
        for law, article, following, text in (
            (HERITAGE, "73", "74", "Cualquier modalidad de proyecto de investigación relativa a patrimonio cultural subacuático"),
            ("pe-ley-forestal-fauna-silvestre-ley-29763", "56", "57", "evitando prácticas monopólicas"),
        ):
            with self.subTest(law=law):
                self.assertIn(text, self.text(law, article))
                self.assertNotIn(text, self.text(law, following))

    def test_the_name_of_a_division_does_not_enter_its_neighbours(self):
        for law, article, name in (
            (MILITARY, "121", "Omisión de deberes del mando"),
            ("pe-ley-generacion-electrica-ley-28832", "1", "Disposiciones Generales"),
            ("pe-ley-estibadores-transportistas-manuales-ley-29088", "14", "Subcapítulo"),
        ):
            with self.subTest(law=law):
                self.assertNotIn(name, self.text(law, article))

        chapter = self.text("pe-ley-generacion-electrica-ley-28832", "capitulo-segundo")
        self.assertIn("Contratos, Licitaciones e incentivos", chapter)

    def test_an_added_article_with_letter_and_number_keeps_its_title_and_its_items(self):
        article = self.text(HERITAGE, "28-A-1")

        self.assertIn("\n*Autorización sectorial para la ejecución de inversiones en espacios públicos", article)
        self.assertIn("\n28-A-1.2 La autorización del Ministerio de Cultura", article)


class ParagraphTest(LawTest):
    def test_an_item_with_letter_and_number_continues_after_the_cross_references(self):
        article = self.text(WATER, "31")

        for number in range(1, 7):
            self.assertIn(f"\ng.{number} ", article)

    def test_a_list_of_cross_references_does_not_absorb_the_paragraph_that_cites_an_item(self):
        self.check_texts(TAX, [("29", "2013-07-01", "La SUNAT podrá establecer cronogramas de pagos", None)])
        self.check_texts(CRIMINAL_PROCEDURE, [
            ("2", "2013-07-01", "Tratándose de los supuestos previstos en el numeral 6)", None),
        ])
        self.check_texts("pe-ley-organica-elecciones-ley-26859", [
            ("192", "2026-05-16", "A partir de la convocatoria de las elecciones", "0304-2015-JNE"),
        ])

    def test_the_second_line_of_a_cross_reference_does_not_open_another_section(self):
        provision = self.text("pe-ley-regularizacion-edificaciones-ley-27157", "finales-cuarta", "2026-01-01")

        self.assertIn("se aplican en todo lo que no se oponga", provision)

    def test_the_comma_after_an_editorial_note_belongs_to_the_law(self):
        self.assertIn("contracatuela, cuando corresponde, será", self.text(CRIMINAL_PROCEDURE, "303"))

    def test_an_editorial_note_does_not_join_the_words_that_it_separates(self):
        law = "pe-reglamento-seguridad-salud-trabajo-ds-005-2012-tr"

        self.assertIn("Causas Inmediatas", ask("search", "actos condiciones subestándares", "--law", law).stdout)

    def test_the_corrected_paragraph_keeps_the_period_after_its_mark(self):
        provision = self.text("pe-ley-pasivos-ambientales-mineria-ley-28271", "complementarias-y-finales-segunda", "2004-07-07")

        self.assertIn("tratamiento de la remediación de los pasivos ambientales mineros.", provision)


class TableTest(LawTest):
    def test_a_list_of_the_annex_has_its_own_versions(self):
        law, unit = "pe-reglamento-estupefacientes-psicotropicos-ds-023-2001-sa", "anexo-2-lista-i-a"

        self.assertIn("2019-02-24\tdecreto-supremo-005-2019-sa\t", self.history(law, unit))
        self.assertIn("Cannabis, resinas y aceites esenciales", self.text(law, unit, "2019-02-23"))
        self.assertNotIn("Cannabis", self.text(law, unit, "2019-02-24"))

    def test_an_indented_definition_is_read_as_one_paragraph(self):
        glossary = self.text("pe-ley-general-sistema-financiero-seguros-ley-26702", "anexo", "2008-11-30")

        self.assertIn(
            "* Intermediación Financiera : La actividad habitual consistente en la captación de fondos, bajo cualquier modalidad, "
            "y su colocación en forma de créditos o inversiones.\n",
            glossary,
        )

    def test_a_table_of_acronyms_is_read_row_by_row(self):
        acronyms = self.text("pe-reglamento-ley-reforma-magisterial-ds-004-2013-ed", "3")
        last = "m) SINEACE: Sistema Nacional de Evaluación, Acreditación y Certificación de la Calidad Educativa"

        self.assertIn("\n\nb) COPALE: Consejo Participativo Local de Educación\n\nc) COPARE:", acronyms)
        self.assertIn(f"\n\n{last}\n", acronyms)

    def test_a_scale_of_rates_is_read_from_the_printed_text_row_by_row(self):
        scale = self.text("pe-ley-impuesto-especial-mineria-ley-29789", "anexo")

        self.assertIn("\n\n1 | [ 0 | 10% [ | 2.00%\n\n2 | [ 10% | 15% [ | 2.40%\n", scale)

    def test_a_glossary_in_two_columns_joins_the_term_that_was_split(self):
        definitions = self.text("pe-ley-nuevo-regimen-unico-simplificado-dleg-937", "1")
        joined = "e. Ley del Impuesto General a las Ventas (IGV) e Impuesto Selectivo al Consumo (ISC) : Al Texto Único Ordenado"

        self.assertIn(f"\n\n{joined}", definitions)
        self.assertIn("\n\nf. Régimen General : A las normas", definitions)

    def test_the_last_cell_of_a_table_is_not_lost_before_an_article_with_a_title(self):
        self.assertIn("55 años", self.text("pe-ley-carrera-personal-policia-nacional-dleg-1149", "84"))
        self.assertIn("ZF: Zonificación Forestal", self.text("pe-reglamento-gestion-forestal-ds-018-2015-minagri", "4"))


class CommandTest(LawTest):
    def test_it_compares_two_dates_of_the_constitution(self):
        result = ask("diff", "89", "2024-12-11", "2024-12-12")
        kept = "El Estado respeta la identidad cultural de las Comunidades Campesinas"

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"-{kept} y Nativas.", result.stdout)
        self.assertIn(f"+{kept}, Nativas y del Pueblo Afroperuano.", result.stdout)

    def test_it_rejects_the_options_that_would_have_no_effect(self):
        code = ("--law", CRIMINAL, "--edition", "2026-05")
        for arguments in [
            ("show", "1", *code),
            ("search", "pena", *code),
            ("ingest", "H682678", "sources/spij/H682678.txt", "--reviewed"),
        ]:
            with self.subTest(arguments[0]):
                self.assertNotEqual(ask(*arguments).returncode, 0)

    def test_a_failed_reform_keeps_its_vote_and_its_result(self):
        result = ask("bill", "02662")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("in favor 69, against 35", result.stdout)

    def test_the_votes_of_a_legislator_cover_several_votes(self):
        result = ask("votes", "--legislator", "Limachi")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreater(len(result.stdout.splitlines()), 1)
        self.assertIn("31988-2024-03-06", result.stdout)


if __name__ == "__main__":
    unittest.main()
