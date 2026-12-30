from tests.test_archivo import ConCopia, consulta, ejecutar

REFORMADA = "pe-codigo-penal-militar-policial-dleg-1094"
PUBLICACION = "elperuano-ley-32735"

CALCULADAS = """
from leyes import resultados
calcular = resultados.calcular_varias
resultados.calcular_varias = lambda claves: print(*claves) or calcular(claves)
resultados.todos()
"""


class ResultadosTest(ConCopia):
    def calculadas(self):
        return ejecutar(self.copia, "-c", CALCULADAS).stdout.split()

    def test_solo_se_calculan_las_normas_cuyas_fuentes_cambiaron(self):
        self.calculadas()
        self.assertEqual(self.calculadas(), [])

        texto = self.copia / "fuentes/elperuano/ley-32735.txt"
        texto.write_text(texto.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        citantes = {
            ficha.parent.name
            for ficha in (self.copia / "catalogo/normas").glob("*/ficha.json")
            if PUBLICACION in ficha.read_text(encoding="utf-8")
        }

        self.assertIn(REFORMADA, citantes)
        self.assertEqual(set(self.calculadas()), citantes)

    def test_un_derivado_cambiado_a_mano_se_rechaza(self):
        cola = f"revision/{REFORMADA}.tsv"
        (self.copia / cola).write_text("", encoding="utf-8")

        resultado = consulta("check", raiz=self.copia)

        self.assertIn(f"{cola} no se reproduce desde la captura", resultado.stderr)
