import sys
import unittest

from leyes.corpus import ROOT

sys.path.insert(0, str(ROOT / "herramientas"))
import diario

EDICION_ANTIGUA = """DECRETO DE URGENCIA
N° 041-2002
Artículo 1.- Objeto
Créase el Programa.
Artículo 2.- Recursos
Se financia según el Informe Nº 0002-94
con cargo a la partida
498981
Lima, jueves 8 de agosto de 2002
que se indica.
ALEJANDRO TOLEDO MANRIQUE
Presidente de la República
15210
ORDENANZA Nº 7
LUIS CASTAÑEDA LOSSIO
Alcalde de Lima
15211
FE DE ERRATAS
LEY Nº 27333
DICE: rectoras del
DEBE DECIR: rectoras el
15212
FE DE ERRATAS
LEY Nº 27334
DICE: abtenida
DEBE DECIR: obtenida
15213
"""
EDICION = """LEY Nº 27.762
Artículo Único.- Precisa la ley
\fLa presente Ley rige desde mañana. 15211-1
FE DE ERRATAS
DECRETO LEGISLATIVO Nº 1132
DICE: siete
DEBE DECIR: ocho
876543-2
"""


class RecorteTest(unittest.TestCase):
    def recorte(self, acto, edicion=EDICION):
        return next(diario.recortes(acto, edicion))

    def test_un_aviso_antiguo_termina_en_el_numero_que_sigue_a_la_firma(self):
        texto, hojas = self.recorte("decreto-de-urgencia-041-2002", EDICION_ANTIGUA)

        self.assertTrue(texto.startswith("DECRETO DE URGENCIA\nN° 041-2002\n"))
        self.assertIn("498981\nque se indica.\n", texto)
        self.assertTrue(texto.endswith("Presidente de la República\n"))
        self.assertEqual(hojas, (1, 1))

    def test_una_ley_que_pasa_de_pagina_conserva_su_ultimo_renglon_sin_el_numero_del_aviso(self):
        texto, hojas = self.recorte("ley-27762")

        self.assertTrue(texto.endswith("Precisa la ley\nLa presente Ley rige desde mañana.\n"))
        self.assertEqual(hojas, (1, 2))

    def test_una_fe_de_erratas_no_se_confunde_con_el_acto_que_corrige(self):
        texto, _ = self.recorte("fe-de-erratas-decreto-legislativo-1132")

        self.assertTrue(texto.startswith("FE DE ERRATAS\n"))
        self.assertTrue(texto.endswith("DEBE DECIR: ocho\n"))
        self.assertEqual(list(diario.recortes("ley-1132", EDICION)), [])

    def test_una_fe_de_erratas_antigua_termina_en_su_numero_aunque_no_lleve_firma(self):
        texto, _ = self.recorte("fe-de-erratas-ley-27333", EDICION_ANTIGUA)

        self.assertTrue(texto.endswith("DEBE DECIR: rectoras el\n"))

    def test_el_ano_que_pasa_de_renglon_no_cierra_una_fe_de_erratas(self):
        aviso = "FE DE ERRATAS\nLEY Nº 28770\nPublicada el 4 de julio de\n2006.\nDICE: técnica\nDEBE DECIR: médica\n15214\n"

        texto, _ = self.recorte("fe-de-erratas-ley-28770", EDICION_ANTIGUA + aviso)

        self.assertTrue(texto.endswith("DEBE DECIR: médica\n"))

    def test_una_edicion_con_comillas_en_lugar_del_signo_de_numero_da_su_ley(self):
        texto, _ = self.recorte("ley-27005", "LEY N” 27005\nArtículo l”.- Referencia\nALBERTO FUJIMORI FUJIMORI\n14117-1\n")

        self.assertTrue(texto.startswith("LEY N” 27005\n"))


class NumeroTest(unittest.TestCase):
    def test_el_numero_de_un_acto_no_lleva_su_clase_ni_su_fe_de_erratas(self):
        for acto, numero in (
            ("ley-28476", "28476"),
            ("decreto-legislativo-1447", "1447"),
            ("decreto-de-urgencia-035-2010", "035-2010"),
            ("fe-de-erratas-ley-27333", "27333"),
        ):
            with self.subTest(acto=acto):
                self.assertEqual(diario.numero(acto), numero)

    def test_los_dias_de_un_acto_no_cuentan_los_avisos_que_solo_lo_nombran(self):
        hallados = [
            {"tipoDispositivo": "LEY", "numeroDispositivo": "N° 31025", "fechaPublicacion": "20200618"},
            {"tipoDispositivo": "DECRETO SUPREMO", "numeroDispositivo": "N° 31025", "fechaPublicacion": "20200701"},
            {"tipoDispositivo": "Avisos Diversos", "fechaPublicacion": "20200812"},
            {"tipoDispositivo": None, "numeroDispositivo": None, "fechaPublicacion": "20201221"},
        ]

        self.assertEqual(diario.dias_del_acto("ley-31025", hallados), ["2020-06-18"])


class ResultadosTest(unittest.TestCase):
    def test_un_valor_que_la_pagina_comparte_se_copia_una_sola_vez(self):
        datos = [[1, 1, -1], {"_2": 3}, "titulo", "Fe de erratas"]

        primero, segundo, nada = diario.resolver(datos, 0, {})

        self.assertEqual(primero, {"titulo": "Fe de erratas"})
        self.assertIs(primero, segundo)
        self.assertIsNone(nada)


class PaginaTest(unittest.TestCase):
    def test_una_cabecera_sin_titulo_no_entra_en_el_texto(self):
        palabras = [
            (89, 89, 94, 97, "El"), (95, 89, 130, 97, "Peruano"), (481, 95, 510, 103, "498981"),
            *((90 + 22 * lugar, 98, 108 + 22 * lugar, 106, trozo) for lugar, trozo in enumerate("Miércoles 10 de julio de 2013".split())),
            (81, 112, 140, 120, "vinculados"), (323, 112, 380, 120, "mecanismos"),
        ]  # fmt: skip

        self.assertEqual(diario.leer_pagina(595, palabras), ["vinculados", "mecanismos"])

    def test_la_cabecera_de_1999_es_el_primer_renglon_a_cualquier_altura(self):
        palabras = [
            (100, 149, 130, 157, "Pág."), (132, 149, 170, 157, "172762"), (330, 149, 370, 157, "NORMAS"),
            (372, 149, 410, 157, "LEGALES"), (100, 166, 160, 174, "lada"), (390, 166, 440, 174, "Artículo"),
        ]  # fmt: skip

        self.assertEqual(diario.leer_pagina(739, palabras), ["lada", "Artículo"])

    def test_la_portada_de_1998_acaba_en_la_fecha(self):
        fecha = "Lima, sábado 19 de diciembre de 1998 AÑO XVI - N” 6751 Pás. 167439".split()
        palabras = [
            (200, 125, 300, 133, "LEGALES"),
            *((40 + 30 * lugar, 172, 68 + 30 * lugar, 180, trozo) for lugar, trozo in enumerate(fecha)),
            (40, 200, 140, 208, "CONGRESO"), (330, 188, 400, 196, "presente"),
        ]  # fmt: skip

        self.assertEqual(diario.leer_pagina(593, palabras), ["CONGRESO", "presente"])

    def test_un_titulo_a_todo_lo_ancho_separa_dos_tramos_de_columnas(self):
        def palabra(izquierda, arriba, texto, largo=60):
            return izquierda, arriba, izquierda + largo, arriba + 10, texto

        palabras = [
            palabra(50, 100, "uno"), palabra(350, 100, "tres"),
            palabra(50, 112, "dos"), palabra(350, 112, "cuatro"),
            palabra(200, 300, "TÍTULO", 200),
            palabra(50, 500, "cinco"), palabra(350, 500, "seis"),
        ]  # fmt: skip

        self.assertEqual(diario.leer_pagina(600, palabras), ["uno", "dos", "tres", "cuatro", "TÍTULO", "cinco", "seis"])
