import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def consulta(*arguments):
    return subprocess.run(
        [sys.executable, "-m", "leyes", *arguments],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


class CorpusTest(unittest.TestCase):
    def test_reforma_enlaza_los_articulos_y_la_evidencia_de_votacion(self):
        result = consulta("reforma", "ley-31988")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Publicación · 2024-03-20", result.stdout)
        self.assertIn("90-A · derogado · 2026-04-12", result.stdout)
        self.assertIn("102-B · incorporado · 2026-04-12", result.stdout)
        self.assertIn("Registro nominal en PDF", result.stdout)
        self.assertIn("votaciones/31988-2024-03-06.csv", result.stdout)
        self.assertIn("favor 87, contra 30, abstencion 1", result.stdout)
        self.assertIn("favor 91, contra 30, abstencion 1", result.stdout)
        self.assertIn("Limachi Quispe", result.stdout)

    def test_reforma_fuera_de_cobertura(self):
        result = consulta("reforma", "ley-0")

        self.assertEqual(result.returncode, 1)
        self.assertIn("reforma fuera de la cobertura: ley-0", result.stderr)

    def test_incorporacion_de_las_atribuciones_de_ambas_camaras(self):
        for article, chamber in [("102-A", "Senado"), ("102-B", "Cámara de Diputados")]:
            with self.subTest(article=article):
                before = consulta("ver", article, "--fecha", "2026-04-11")
                after = consulta("ver", article, "--fecha", "2026-04-12")
                history = consulta("historial", article)

                self.assertEqual(before.returncode, 0, before.stderr)
                self.assertEqual(after.returncode, 0, after.stderr)
                self.assertEqual(history.returncode, 0, history.stderr)
                self.assertIn("incorporado desde 2026-04-12", before.stdout)
                self.assertIn(chamber, after.stdout)
                self.assertIn("\tincorporado", history.stdout)

    def test_busqueda_respeta_la_incorporacion(self):
        query = "aprobar las propuestas normativas"
        before = consulta("buscar", query, "--fecha", "2026-04-11")
        after = consulta("buscar", query, "--fecha", "2026-04-12")

        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertEqual(before.stdout, "")
        self.assertIn("102-B\t", after.stdout)

    def test_derogacion_conserva_la_consulta_historica(self):
        before = consulta("ver", "90-A", "--fecha", "2026-04-11")
        after = consulta("ver", "90-A", "--fecha", "2026-04-12")
        history = consulta("historial", "90-A")

        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertEqual(history.returncode, 0, history.stderr)
        self.assertIn("no pueden ser reelegidos", before.stdout)
        self.assertIn("Derogado desde 2026-04-12", after.stdout)
        self.assertNotIn("no pueden ser reelegidos", after.stdout)
        self.assertIn("\tderogado", history.stdout)

    def test_busqueda_respeta_la_derogacion(self):
        query = "no pueden ser reelegidos"
        before = consulta("buscar", query, "--fecha", "2026-04-11")
        after = consulta("buscar", query, "--fecha", "2026-04-12")

        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertIn("90-A\t", before.stdout)
        self.assertEqual(after.stdout, "")

    def test_cambio_en_la_fecha_de_vigencia(self):
        before = consulta("ver", "90", "--fecha", "2026-04-11")
        after = consulta("ver", "90", "--fecha", "2026-04-12")

        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertIn("cámara única", before.stdout)
        self.assertIn("Senado y la Cámara de Diputados", after.stdout)

    def test_fecha_fuera_de_cobertura(self):
        result = consulta("ver", "90", "--fecha", "1993-12-31")

        self.assertEqual(result.returncode, 1)
        self.assertIn("anterior a la cobertura", result.stderr)

    def test_busqueda_historica(self):
        before = consulta("buscar", "SENADO", "--fecha", "2024-03-20")
        after = consulta("buscar", "SENADO", "--fecha", "2026-04-12")

        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertEqual(before.stdout, "")
        self.assertIn("90\t", after.stdout)

    def test_historial_enlaza_la_reforma(self):
        result = consulta("historial", "90")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("2026-04-12\tley-31988\t", result.stdout)
        self.assertIn("2272076-2", result.stdout)
