import importlib.util
import unittest
from pathlib import Path
from unittest import mock

from leyes import compilacion

RUTA = Path(__file__).resolve().parents[1] / "herramientas" / "revisar-plazos.py"
especificacion = importlib.util.spec_from_file_location("revisar_plazos", RUTA)
plazos = importlib.util.module_from_spec(especificacion)
especificacion.loader.exec_module(plazos)


class InicioTest(unittest.TestCase):
    def test_el_dia_siguiente_a_la_publicacion_de_la_ley_no_es_una_pista(self):
        self.assertEqual(plazos.inicios("La presente Ley entra en vigencia al día siguiente de su publicación."), [])

    def test_la_ley_que_espera_a_otro_acto_o_tiene_salvedades_es_una_pista(self):
        for clausula in (
            "La presente ley entra en vigor al día siguiente de la publicación de su reglamento",
            "La presente ley entra en vigencia al día siguiente de su publicación, con excepción del artículo 7",
            "La presente ley entra en vigencia a los sesenta días calendario contados a partir del día siguiente de su publicación",
        ):
            with self.subTest(clausula=clausula):
                self.assertEqual(plazos.inicios(clausula), [clausula])

    def test_una_ley_suspendida_desde_su_primer_dia_ya_tiene_respuesta(self):
        ficha = {"desde": "2025-08-16"}

        self.assertTrue(plazos.espera_su_inicio(ficha, [{"desde": "2025-08-16", "indefinida": True}]))
        self.assertFalse(plazos.espera_su_inicio(ficha, [{"desde": "2025-08-16", "vencimiento": True}]))
        self.assertFalse(plazos.espera_su_inicio(ficha, [{"desde": "2026-01-01"}]))


class DesacordeTest(unittest.TestCase):
    FICHAS = {
        "pe-ley-conciliacion-ley-26872": {"desde": "1998-01-12"},
        "pe-codigo-procesal-civil-dl-768": {"desde": "1993-07-28"},
        "pe-ley-posterior-ley-99999": {"desde": "2030-01-01", "comienzos": [{"desde": "2030-06-01"}]},
    }

    def desacordes(self, *cambios):
        with mock.patch.object(plazos.compilacion, "instrumentos", return_value=self.FICHAS):
            return list(plazos.desacordes({"ley-26872": set(cambios)}))

    def test_una_ley_no_cambia_a_otra_antes_de_regir(self):
        hallados = self.desacordes(("pe-codigo-procesal-civil-dl-768", "1997-11-14"))

        self.assertEqual(hallados, [("pe-ley-conciliacion-ley-26872", "1998-01-12", "pe-codigo-procesal-civil-dl-768", "1997-11-14")])

    def test_el_cambio_que_empieza_con_una_de_las_dos_leyes_es_correcto(self):
        self.assertEqual(self.desacordes(("pe-codigo-procesal-civil-dl-768", "1998-01-12"), ("pe-ley-posterior-ley-99999", "2030-06-01")), [])


class ClausulaDesoidaTest(unittest.TestCase):
    DROGAS = "pe-ley-represion-trafico-drogas-dl-22095"

    def desoidas(self, dia, registros):
        """El Decreto Legislativo 122 salió el 15 de junio de 1981 y dice regir al día siguiente."""
        with mock.patch.object(compilacion, "actos", return_value=registros):
            return list(plazos.desoidas({"decreto-legislativo-122": {(self.DROGAS, dia)}}))

    def test_el_plazo_de_la_constitucion_no_vale_si_el_acto_fija_su_inicio(self):
        hallados = self.desoidas("1981-07-01", {})

        self.assertEqual(hallados, [("decreto-legislativo-122", "1981-06-16", self.DROGAS, "1981-07-01")])

    def test_el_dia_que_manda_el_acto_y_el_que_ya_se_registro_son_correctos(self):
        self.assertEqual(self.desoidas("1981-06-16", {}), [])
        self.assertEqual(self.desoidas("1981-07-01", {"decreto-legislativo-122": {"vigencia": {"desde": "1981-07-01"}}}), [])


if __name__ == "__main__":
    unittest.main()
