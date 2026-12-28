import subprocess
import sys
import unittest
from pathlib import Path

from leyes import proyectos

ROOT = Path(__file__).resolve().parents[1]


def consulta(*argumentos):
    return subprocess.run([sys.executable, "-m", "leyes", *argumentos], cwd=ROOT, capture_output=True, text=True)


def proyectos_de(numero):
    periodo = numero.split(",")[0].split("/")[-1][:4]
    resultado = consulta("proyectos", numero, "--periodo", periodo)
    return [linea.split("\t") for linea in resultado.stdout.splitlines()]


class IndicesTest(unittest.TestCase):
    def test_un_proyecto_da_su_autor_y_la_pagina_del_indice(self):
        for numero, fecha, titulo, pagina, autores in (
            ("00003/1985-S", "1985-08-06", "Derógase la Ley N° 23231", "1985-1990.pdf#page=1", "Poder Ejecutivo"),
            ("02099/1985-D", "1988-11-10", "Folios : 02", "1985-1990.pdf#page=408", "Terrones Negrete, Eudoro"),
            ("1116/83-CD-SEN/1980-D", "1983-08-08", "(9 folios)", "1985-1.pdf#page=155", "Bernales Ballesteros, Enrique."),
        ):
            with self.subTest(numero=numero):
                [(_, dia, estado, descripcion, url, autor)] = proyectos_de(numero)

                self.assertEqual((dia, autor), (fecha, autores))
                self.assertEqual(estado, "El índice no indica resultado")
                self.assertIn(titulo, descripcion)
                self.assertTrue(url.endswith(pagina), url)

    def test_el_ultimo_renglon_de_una_fila_no_entra_en_la_siguiente(self):
        [fila] = proyectos_de("00054/1980-S")
        self.assertTrue(fila[3].startswith("El jefe del Servicio de Inteligencia"), fila[3])

    def test_un_numero_del_senado_en_el_indice_de_diputados_enlaza_a_ese_indice(self):
        paginas = {fila[4].rsplit("/", 1)[-1] for fila in proyectos_de("00075/1990-S")}
        self.assertEqual(paginas, {"senado_90-92.pdf#page=16", "copia_de_diputados_90-92.pdf#page=547"})

    def test_cada_numero_de_una_fila_con_varios_la_encuentra(self):
        for numero in ("01232/1990-S", "01341/1990-S", "01435/1990-S"):
            with self.subTest(numero=numero):
                [fila] = proyectos_de(numero)
                self.assertEqual(fila[0], "01232/1990-S,01341/1990-S,01435/1990-S")

    def test_una_fecha_imposible_se_muestra_como_esta_impresa(self):
        [fila] = proyectos_de("00453/1990-D")
        self.assertEqual(fila[1], "1210/1990")

    def test_un_indice_no_confirma_ni_rechaza_numeros(self):
        proyectos.verificar("00263/1990-CR")
        with self.assertRaises(ValueError):
            proyectos.verificar("09999/1995-CR")


if __name__ == "__main__":
    unittest.main()
