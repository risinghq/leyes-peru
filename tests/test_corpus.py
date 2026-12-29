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
    def test_consulta_el_apendice_de_reformas(self):
        result = consulta("reformas")
        filtered = consulta("reformas", "--articulo", "34-A")
        detail = consulta("reforma", "ley-31042")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 36)
        self.assertIn("2020-09-15\tley-31042", filtered.stdout)
        self.assertIn("34-A, 39-A", detail.stdout)
        self.assertIn("confirma 31042", detail.stdout)

    def test_el_articulo_citado_queda_en_el_articulo_que_lo_cita(self):
        municipal = ("--norma", "pe-ley-publicacion-normativa-municipal-ley-31649")
        citing = consulta("ver", "unico", *municipal, "--fecha", "2024-01-01")
        quoted = consulta("ver", "9-A", *municipal, "--fecha", "2024-01-01")

        self.assertEqual(citing.returncode, 0, citing.stderr)
        self.assertIn("Artículo 9-A.- Publicación de normativa municipal", citing.stdout)
        self.assertEqual(quoted.returncode, 1)

    def test_edicion_integra_incluye_el_texto_y_las_disposiciones(self):
        result = consulta("edicion", "2023-12-31")

        self.assertEqual(result.returncode, 0, result.stderr)
        for section in ["Preámbulo", "Artículo 1\n", "Artículo 206\n", "Declaración"]:
            self.assertIn(f"## {section}", result.stdout)

    def test_compara_la_incorporacion_del_senado_entre_ediciones(self):
        result = consulta("comparar", "102-A", "2023-12-31", "2026-05")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("+++ 2026-05/102-A", result.stdout)
        self.assertIn("atribuciones del", result.stdout)
        self.assertIn("Senado", result.stdout)

    def test_consulta_de_un_articulo_sin_historial(self):
        result = consulta("ver", "1", "--edicion", "2023-12-31")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("La defensa de la persona humana", result.stdout)
        self.assertNotIn("Artículo 2", result.stdout)

        matches = consulta("buscar", "fin supremo", "--edicion", "2023-12-31")
        self.assertEqual(matches.returncode, 0, matches.stderr)
        self.assertIn("1\tLa defensa", matches.stdout)

    def test_reconocimiento_del_pueblo_afroperuano(self):
        before = consulta("ver", "89", "--fecha", "2024-12-11")
        after = consulta("ver", "89", "--fecha", "2024-12-12")
        reform = consulta("reforma", "ley-32189")

        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertEqual(reform.returncode, 0, reform.stderr)
        self.assertNotIn("Pueblo Afroperuano", before.stdout)
        self.assertIn("Pueblo Afroperuano", after.stdout)
        self.assertIn("favor 109, contra 0, abstencion 1", reform.stdout)

    def test_consulta_el_registro_del_congreso(self):
        result = consulta("proyectos", "02280/2021-CR", "--periodo", "2021")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("2022-06-06\tPublicada en el Diario Oficial El Peruano", result.stdout)
        self.assertIn("/expediente/2021/2280", result.stdout)

        archived = consulta("proyectos", "--periodo", "2021", "--estado", "Al Archivo")
        self.assertEqual(archived.returncode, 0, archived.stderr)
        self.assertEqual(len(archived.stdout.splitlines()), 275)

    def test_busca_sin_distinguir_tildes(self):
        con_tilde = consulta("proyectos", "remuneración mínima", "--periodo", "2021")
        sin_tilde = consulta("proyectos", "REMUNERACION MINIMA", "--periodo", "2021")

        self.assertEqual(sin_tilde.returncode, 0, sin_tilde.stderr)
        self.assertIn("REMUNERACIÓN MÍNIMA", sin_tilde.stdout)
        self.assertEqual(con_tilde.stdout, sin_tilde.stdout)

    def test_busca_en_la_compilacion_del_codigo_civil(self):
        result = consulta("norma", "pe-codigo-civil-dl-295", "--buscar", "propiedad")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("idNorma=60", result.stdout)
        self.assertIn("pe-codigo-civil-dl-295\t", result.stdout)

    def test_lee_un_articulo_con_la_letra_separada_del_numero(self):
        reglamento = "pe-reglamento-unificado-sistema-nacional-pensiones-ds-354-2020-ef"
        antes = consulta("ver", "115-A", "--norma", reglamento, "--fecha", "2021-10-16")
        despues = consulta("ver", "115-A", "--norma", reglamento, "--fecha", "2021-10-17")

        self.assertIn("incorporado desde 2021-10-17", antes.stdout + antes.stderr)
        self.assertEqual(despues.returncode, 0, despues.stderr)
        self.assertIn("sesenta y cinco (65) años de edad", despues.stdout)

    def test_consulta_un_expediente_del_congreso_anterior(self):
        result = consulta("expediente", "ley-31333")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("/visbusqptramdoc1621/04912", result.stdout)
        self.assertIn("Proyectos acumulados · 04833/2019-CR", result.stdout)
        self.assertIn("pe-codigo-penal-dl-635 · 121, 122", result.stdout)
        self.assertIn("AV0491220210709.pdf", result.stdout)

    def test_consulta_todos_los_proyectos_acumulados_de_leyes_historicas(self):
        grupos = {
            "ley-29263": (
                "00728/2006-CR", "00729/2006-CR", "01206/2006-CR", "01268/2006-CR",
                "01625/2007-CR", "01805/2007-CR", "01972/2007-CR", "02275/2007-CR",
                "02314/2007-CR", "02325/2007-CR", "02536/2007-CR", "02547/2007-PE",
            ),
            "ley-30997": (
                "01866/2017-CR", "02653/2017-CR", "02750/2017-CR", "02792/2017-CR",
                "03641/2018-CR", "03963/2018-CR", "04189/2018-PE", "04199/2018-CR",
                "04468/2018-CR",
            ),
            "ley-31146": (
                "05556/2020-CR", "02481/2017-CR", "02949/2017-PE", "04415/2018-PE",
                "05050/2020-CR", "05557/2020-CR",
            ),
        }

        for ley, proyectos in grupos.items():
            with self.subTest(ley=ley):
                result = consulta("expediente", ley)

                self.assertEqual(result.returncode, 0, result.stderr)
                for proyecto in proyectos:
                    self.assertIn(proyecto, result.stdout)

    def test_decision_de_cambio_de_rubro_del_codigo_penal(self):
        result = consulta("revision", "pe-codigo-penal-dl-635")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cambia la mención del Capítulo Único a Capítulo I", result.stdout)
        self.assertNotIn("anotación sin forma reconocida", result.stdout)
        self.assertNotIn("entrada en vigor sin fecha calculable", result.stdout)
        self.assertIn("La Ley 29499 remite el inicio a calendarios", result.stdout)

    def test_la_ley_32153_renumera_los_anexos_de_la_demanda(self):
        norma = ("--norma", "pe-codigo-procesal-constitucional-ley-31307")
        before = consulta("ver", "101", *norma, "--fecha", "2024-11-05")
        after = consulta("ver", "101", *norma, "--fecha", "2024-11-06")

        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertEqual(before.stdout.count("A la demanda se acompañan"), 1)
        self.assertIn("\n2) certificación de las firmas", before.stdout)
        self.assertIn("\n4) certificación de las firmas", after.stdout)

    def test_un_articulo_puede_comenzar_despues_que_su_norma(self):
        norma = ("--norma", "pe-codigo-consumidor-ley-29571")
        before = consulta("ver", "36", *norma, "--fecha", "2011-03-30")
        after = consulta("ver", "36", *norma, "--fecha", "2011-03-31")

        self.assertNotIn("grasas trans", before.stdout)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertIn("grasas trans", after.stdout)

    def test_un_parrafo_puede_derogarse_antes_que_cambie_el_resto_del_articulo(self):
        norma = ("--norma", "pe-ley-inspeccion-trabajo-ley-28806")
        before = consulta("ver", "11", *norma, "--fecha", "2020-05-10")
        between = consulta("ver", "11", *norma, "--fecha", "2020-05-11")
        after = consulta("ver", "11", *norma, "--fecha", "2021-07-05")

        self.assertIn("Las funciones de orientación", before.stdout)
        self.assertEqual(between.returncode, 0, between.stderr)
        self.assertNotIn("Las funciones de orientación", between.stdout)
        self.assertIn("podrán proseguirse", between.stdout)
        self.assertIn("pueden proseguirse", after.stdout)

    def test_un_cuadro_nuevo_reemplaza_todo_el_anterior(self):
        norma = ("--norma", "pe-reglamento-compensaciones-servicio-civil-ds-138-2014-ef")
        before = consulta("ver", "8", *norma, "--fecha", "2015-12-27")
        after = consulta("ver", "8", *norma, "--fecha", "2015-12-28")

        self.assertIn("Programa / Proyecto", before.stdout)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertNotIn("Programa / Proyecto", after.stdout)
        self.assertEqual(after.stdout.count("Más de 20 Servidores"), 1)

    def test_un_texto_temporal_avisa_cuando_vence(self):
        norma = ("--norma", "pe-reglamento-inspeccion-trabajo-ds-019-2006-tr")
        before = consulta("ver", "finales-y-transitorias-novena", *norma, "--fecha", "2023-05-25")
        after = consulta("ver", "finales-y-transitorias-novena", *norma, "--fecha", "2023-05-26")

        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertNotIn("sin vigencia", before.stderr)
        self.assertIn("Artículo sin vigencia desde 2023-05-26 por decreto-supremo-010-2020-tr", after.stderr)

    def test_el_decreto_legislativo_1390_reemplaza_el_literal_por_un_numeral(self):
        result = consulta("ver", "106", "--norma", "pe-codigo-consumidor-ley-29571")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("106.2 Procedimiento de liquidación", result.stdout)
        self.assertNotIn("g. Procedimiento de liquidación", result.stdout)

    def test_el_codigo_tributario_no_imprime_las_llamadas_de_sus_notas(self):
        result = consulta("ver", "18", "--norma", "pe-codigo-tributario-dl-816", "--fecha", "2014-01-01")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("*RESPONSABLES SOLIDARIOS*", result.stdout)
        self.assertNotRegex(result.stdout, r"(?m)^\(\d+\)")
        self.assertNotIn("publicado el 5 de febrero de 2004", result.stdout)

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
        result = consulta("ver", "90", "--fecha", "1993-12-30")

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

    def test_historial_enlaza_la_reforma_sin_redaccion_fechada(self):
        result = consulta("historial", "206")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Edición\t2026-05", result.stdout)
        self.assertIn("Publicación\t2024-03-20\tley-31988", result.stdout)
