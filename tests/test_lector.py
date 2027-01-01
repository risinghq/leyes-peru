import unittest

from leyes import spij


def leer(*renglones):
    lector = spij.Lector("1995-01-07", "ley-1", {}, actos={})
    return lector.leer([(f"H1:{numero}", texto) for numero, texto in enumerate(renglones, 1)])


class TextoSinUnidadTest(unittest.TestCase):
    def test_un_parrafo_sin_ordinal_bajo_disposiciones_no_se_pierde(self):
        norma = leer(
            "Artículo 1.- Créase el registro de ferias.",
            "DISPOSICIONES TRANSITORIAS",
            "El Ministerio elaborará el proyecto de Reglamento en sesenta días.",
        )

        self.assertEqual([unidad.id for unidad in norma.unidades], ["1", "transitorias"])
        self.assertEqual([parrafo.texto for parrafo in norma.unidades[1].parrafos], [
            "El Ministerio elaborará el proyecto de Reglamento en sesenta días.",
        ])
        self.assertEqual(norma.pendientes, [])

    def test_un_texto_antes_de_la_primera_unidad_queda_pendiente(self):
        norma = leer("La ley tendrá el siguiente texto:", "Artículo 1.- Créase el registro de ferias.")

        self.assertEqual(
            [(pendiente.linea, pendiente.motivo) for pendiente in norma.pendientes],
            [("H1:1", "texto fuera de toda unidad")],
        )


class ListaDeConcordanciasTest(unittest.TestCase):
    def test_la_disposicion_que_sigue_a_una_lista_no_es_un_renglon_suyo(self):
        norma = leer(
            "DISPOSICIONES FINALES",
            "QUINTA.- Los fondos se incorporan al presupuesto.",
            "CONCORDANCIAS:      D.S. Nº 008-2006-EF",
            "D.S. Nº 017-2006-EF",
            "SEXTA.- El presupuesto suma 1 566 165 soles.",
        )

        self.assertEqual([unidad.id for unidad in norma.unidades], ["finales-quinta", "finales-sexta"])

    def test_el_literal_en_mayuscula_que_sigue_a_una_lista_no_es_un_renglon_suyo(self):
        norma = leer(
            "Artículo 1.- El patrimonio se determina así:",
            "CONCORDANCIAS:      R. SBS Nº 4727-2009, Art. 20",
            "B. El patrimonio suplementario suma el nivel 2 y el nivel 3.",
        )

        self.assertEqual(norma.unidades[0].parrafos[-1].texto, "B. El patrimonio suplementario suma el nivel 2 y el nivel 3.")


    def test_la_cita_abreviada_de_un_codigo_antiguo_sigue_en_la_lista(self):
        norma = leer(
            "Artículo 1.- El comercio es libre.",
            "CONCORDANCIAS:      C.C. Art. 9",
            "Const. Art. 2 inc. 14",
            "Reg. Mercantil, Art. 30",
            "Artículo 2.- El comerciante lleva libros.",
        )

        self.assertEqual([parrafo.texto for parrafo in norma.unidades[0].parrafos], ["El comercio es libre."])
        self.assertEqual(norma.pendientes, [])


class BloqueIncorporadoTest(unittest.TestCase):
    INCORPORACION = "(*) Título incorporado por el Artículo 2 de la Ley Nº 27000, publicada el 05-12-1998, cuyo texto es el siguiente:"

    def pendientes_de(self, cierre):
        norma = leer(
            "TÍTULO I",
            "Artículo 1.- Créase el registro de ferias.",
            self.INCORPORACION,
            "“TÍTULO II",
            "Artículo 2.- El registro es público.",
            f"Artículo 3.- La sanción es la multa.{cierre}",
            "DISPOSICIONES FINALES",
            "PRIMERA.- El Ministerio reglamenta la ley.",
        )
        return [pendiente.motivo for pendiente in norma.pendientes]

    def test_un_bloque_sin_comillas_de_cierre_queda_pendiente(self):
        self.assertIn("bloque incorporado sin comillas de cierre", self.pendientes_de(""))

    def test_un_bloque_cerrado_no_queda_pendiente(self):
        self.assertEqual(self.pendientes_de("”"), [])


class RotuloDeArticuloTest(unittest.TestCase):
    def test_la_raya_de_los_impresos_antiguos_separa_el_rotulo_del_texto(self):
        norma = leer("ARTICULO 1º—Créase el registro de ferias.", "Artículo 2o.—El Ministerio lo reglamenta.")

        self.assertEqual(
            [(unidad.id, unidad.parrafos[0].texto) for unidad in norma.unidades],
            [("1", "Créase el registro de ferias."), ("2", "El Ministerio lo reglamenta.")],
        )

    def test_el_articulo_adicional_es_una_unidad_propia(self):
        norma = leer("Artículo 1.- Créase el registro de ferias.", "Artículo Adicional.- El registro es público.")

        self.assertEqual([unidad.id for unidad in norma.unidades], ["1", "adicional"])

    def test_el_articulo_unico_admite_dos_puntos(self):
        norma = leer("ARTICULO UNICO:—Créase el registro de ferias.")

        self.assertEqual([unidad.id for unidad in norma.unidades], ["unico"])

    def test_el_rotulo_abreviado_necesita_su_punto_y_raya(self):
        norma = leer("Art. 1.- Créase el registro de ferias.", "Art. 5 del Código Civil, en lo que corresponda.")

        self.assertEqual([unidad.id for unidad in norma.unidades], ["1"])


if __name__ == "__main__":
    unittest.main()
