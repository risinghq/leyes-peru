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


if __name__ == "__main__":
    unittest.main()
