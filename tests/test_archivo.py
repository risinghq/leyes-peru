import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from leyes import contraste, expedientes, normas

ROOT =Path(__file__).resolve().parents[1]
CAPTURA = "H682678"
CAPTURA_PENAL = "H682692"
EPIGRAFE = '"Artículo 108-B.- Feminicidio'
ATRIBUCION = f"Ley N° 30819, publicada el\u00a013 julio 2018, cuyo texto es el siguiente:\n\n\u00a0 \u00a0 \u00a0\u00a0{EPIGRAFE}"
RONDA = "votaciones/31988-2023-06-08"
PARRAFO = "La forma del matrimonio y las causas de separación y de disolución son reguladas por la ley."
ANOTACION = """{parrafo}(*)

(*) Párrafo segundo modificado por el Artículo Único de la Ley Nº 99999, publicada el 10 enero 2030, cuyo texto es el siguiente:


     "La forma del matrimonio se regula por la ley."
"""
ARTICULO_5 = (
    "Artículo 5.- La unión estable de un varón y una mujer, libres de impedimento matrimonial, que forman un hogar de hecho, "
    "da lugar a una comunidad de bienes sujeta al régimen de la sociedad de gananciales en cuanto sea aplicable."
)
ANOTACION_SIN_CAMBIO = f"""{ARTICULO_5}(*)

(*) Artículo modificado por el Artículo Único de la Ley Nº 99999, publicada el 10 enero 2030, cuyo texto es el siguiente:

     "{ARTICULO_5}"
"""
CAPITULO_SIGUIENTE = "\nCAPITULO XII\n"
CAPITULO_VIGENTE = f"""
(2) CAPÍTULO XI VIGENTE de conformidad con el Artículo Único de la Ley Nº 99999, publicada el 10 enero 2030, cuyo texto es el siguiente:

“CAPÍTULO XI

DE LA DEFENSORÍA DEL PUEBLO

     Artículo 161.- La Defensoría del Pueblo es autónoma.

     Artículo 162.- La Defensoría del Pueblo supervisa a la administración.”
{CAPITULO_SIGUIENTE}"""


def ejecutar(raiz, *argumentos):
    return subprocess.run([sys.executable, *argumentos], cwd=raiz, capture_output=True, text=True, check=False)


def consulta(*argumentos, raiz=ROOT):
    return ejecutar(raiz, "-m", "leyes", *argumentos)


def git(repositorio, *argumentos):
    return subprocess.run(
        ["git", "-C", repositorio, *argumentos], capture_output=True, text=True, check=True
    ).stdout


class ConDirectorio(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.directorio = Path(temporal.name)


class ConCopia(ConDirectorio):
    def setUp(self):
        super().setUp()
        self.copia = self.directorio / "copia"
        ignorados = shutil.ignore_patterns(".git", "__pycache__", "capturas", "*.tmp")
        shutil.copytree(ROOT, self.copia, ignore=ignorados)

    def leer(self, archivo):
        return json.loads((self.copia / archivo).read_text(encoding="utf-8"))

    def escribir(self, archivo, datos):
        (self.copia / archivo).write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")


class HistoriaTest(ConDirectorio):
    def exportar(self, nombre):
        resultado = consulta("historia", str(self.directorio / nombre))
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return resultado.stdout.split("\t")[1]

    def test_dos_exportaciones_son_identicas(self):
        self.assertEqual(self.exportar("una"), self.exportar("otra"))

    def test_blame_lleva_a_la_evidencia_de_la_ley(self):
        self.exportar("historia")
        repositorio = str(self.directorio / "historia")

        lineas = git(repositorio, "blame", "--line-porcelain", "constitucion/articulos/89.md").splitlines()
        indice = next(i for i, linea in enumerate(lineas) if linea.startswith("\t") and "Pueblo Afroperuano" in linea)
        inicio = max(i for i, linea in enumerate(lineas[:indice]) if linea.startswith("\t"))
        mensaje = git(repositorio, "show", "--no-patch", "--format=%B", lineas[inicio + 1].split()[0])

        self.assertIn("Norma: ley-32189\n", mensaje)
        self.assertIn("Publicacion: 2024-12-11\n", mensaje)
        self.assertIn("Votacion: 32189-2024-11-20 · segunda votación · aprobado\n", mensaje)
        self.assertIn(f"Captura: {CAPTURA} sha256:", mensaje)

    def test_no_escribe_sobre_un_destino_con_archivos(self):
        (self.directorio / "propio.txt").write_text("ajeno", encoding="utf-8")
        resultado = consulta("historia", str(self.directorio))

        self.assertEqual(resultado.returncode, 1)
        self.assertIn("el destino no está vacío", resultado.stderr)


class IngestaTest(ConDirectorio):
    def test_el_codigo_civil_respeta_las_vigencias_diferidas(self):
        norma = "pe-codigo-civil-dl-295"
        casos = (
            ("510", "2018-02-10", "2018-02-11", "+La tutela de los niños y adolescentes"),
            ("481", "2024-06-04", "2024-06-05", "-No es necesario investigar"),
            ("1130", "2025-03-02", "2025-03-03", "Régimen de Garantía Mobiliaria."),
        )
        for articulo, antes, despues, cambio in casos:
            with self.subTest(articulo=articulo):
                resultado = consulta("diferencia", articulo, antes, despues, "--norma", norma)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(cambio, resultado.stdout)
                self.assertNotIn("Anotación por revisar", resultado.stderr)

    def test_el_codigo_civil_fecha_el_capitulo_y_la_reincorporacion(self):
        norma = "pe-codigo-civil-dl-295"
        capitulo = consulta("historial", "659-H", "--norma", norma)
        self.assertEqual(capitulo.returncode, 0, capitulo.stderr)
        self.assertIn("2018-09-05\tdecreto-legislativo-1384", capitulo.stdout)
        self.assertNotIn("1984-11-14", capitulo.stdout)

        registro = consulta("ver", "2030", "--fecha", "1995-07-13", "--norma", norma)
        self.assertEqual(registro.returncode, 0, registro.stderr)
        self.assertIn("Derogado desde 1995-07-13 por [ley-26497]", registro.stdout)

        registro = consulta("ver", "2030", "--fecha", "1996-04-19", "--norma", norma)
        self.assertEqual(registro.returncode, 0, registro.stderr)
        self.assertIn("\n1. Las resoluciones en que se declare la incapacidad", registro.stdout)
        self.assertIn("\n2. Las resoluciones que declaren la desaparición", registro.stdout)
        self.assertNotIn("Anotación por revisar", registro.stderr)

    def test_el_tuo_de_2026_conserva_su_numeracion_y_la_fe_de_erratas(self):
        norma = "pe-ley-27444-tuo-2026"
        anterior = consulta("ver", "143", "--fecha", "2026-04-30", "--norma", norma)
        self.assertEqual(anterior.returncode, 1, anterior.stdout)
        self.assertIn("fecha anterior a la cobertura", anterior.stderr)

        actual = consulta("ver", "143", "--fecha", "2026-05-01", "--norma", norma)
        self.assertEqual(actual.returncode, 0, actual.stderr)
        self.assertIn("\n143.1 El incumplimiento injustificado", actual.stdout)
        self.assertIn("\n143.2 También alcanza solidariamente", actual.stdout)
        self.assertIn("fe de erratas del 13 de mayo", actual.stderr)

        original = consulta("ver", "154", "--fecha", "2026-05-01", "--norma", norma)
        self.assertEqual(original.returncode, 0, original.stderr)
        self.assertIn("\n154.1 Las entidades disponen", original.stdout)

    def test_enmiendas_del_tuo_muestran_texto_y_fuente_en_su_fecha(self):
        norma = "pe-ley-27444-tuo"
        cambio = consulta("diferencia", "44", "2023-05-26", "2023-05-27", "--norma", norma)
        self.assertEqual(cambio.returncode, 0, cambio.stderr)
        self.assertIn("\n+44.3. El TUPA y la norma de aprobación", cambio.stdout)
        self.assertIn("\n a) Solicita o exige", cambio.stdout)

        resultado = consulta("historial", "218", "--norma", norma)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("2024-08-31\tdecreto-legislativo-1633\thttps://busquedas.elperuano.pe/dispositivo/NL/2320348-1", resultado.stdout)

    def test_una_enmienda_toma_el_pasaje_de_la_fe_de_erratas_que_lo_corrige(self):
        articulo = consulta("ver", "6", "--fecha", "2008-07-01", "--norma", "pe-ley-sancion-certificacion-origen-ley-28412")

        self.assertEqual(articulo.returncode, 0, articulo.stderr)
        self.assertIn("en los plazos que se otorguen", articulo.stdout)
        self.assertIn("información clasificada como confidencial", articulo.stdout)
        self.assertNotIn("posplazos", articulo.stdout)

    def test_un_cambio_que_esperaba_un_reglamento_nunca_publicado_no_altera_el_texto(self):
        articulo = consulta("ver", "3", "--norma", "pe-decreto-inversion-proyectos-irrigacion-dleg-994")

        self.assertEqual(articulo.returncode, 0, articulo.stderr)
        self.assertIn("\n3.2. Para los fines de esta norma, las tierras eriazas", articulo.stdout)
        self.assertEqual(articulo.stdout.count("\n3.2."), 1)

    def test_un_acto_que_cambia_solo_la_tabla_conserva_su_nota_al_pie(self):
        articulo = consulta("ver", "3", "--fecha", "2017-01-01", "--norma", "pe-ley-fondo-compensacion-social-electrica-ley-27510")

        self.assertEqual(articulo.returncode, 0, articulo.stderr)
        self.assertIn("Sistema Interconectado | Urbano-Rural y Rural | 50,0% | 15,0\n", articulo.stdout)
        self.assertNotIn("62% del cargo", articulo.stdout)
        self.assertLess(articulo.stdout.index("23,25"), articulo.stdout.index("*El sector será considerado"))

    def test_las_tablas_de_sanciones_cambian_fila_por_fila(self):
        norma = "pe-codigo-tributario-dl-816"
        cambio = consulta("diferencia", "tabla-2", "2023-06-30", "2023-07-01", "--norma", norma)
        self.assertEqual(cambio.returncode, 0, cambio.stderr)
        self.assertIn("\n+No solicitar o no verificar el número de RUC", cambio.stdout)
        self.assertIn("| Numeral 8 | 50% de la UIT", cambio.stdout)
        self.assertIn("\n No inscribirse en los registros", cambio.stdout)

        resultado = consulta("historial", "tabla-2", "--norma", norma)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("2023-07-01\tdecreto-legislativo-1524\thttps://busquedas.elperuano.pe/dispositivo/NL/2040462-2", resultado.stdout)

    def test_los_cuadros_de_transito_cambian_por_codigo_de_infraccion(self):
        norma = "pe-reglamento-nacional-transito-tuo-ds-016-2009-mtc"
        puntos = consulta("diferencia", "anexo-1-conductores", "2021-07-17", "2021-07-18", "--norma", norma)
        self.assertEqual(puntos.returncode, 0, puntos.stderr)
        self.assertIn("eventos no autorizados | Muy grave | Multa 24% UIT | 100 |", puntos.stdout)

        peatones = {
            dia: consulta("ver", "anexo-2-peatones", "--fecha", dia, "--norma", norma).stdout
            for dia in ("2010-08-16", "2026-04-22")
        }
        self.assertIn("G.1 | Cruzar la calzada por lugar prohibido", peatones["2010-08-16"])
        self.assertIn("A.1 | Cruzar la calzada sin respetar las normas", peatones["2026-04-22"])

        conductores = consulta("ver", "anexo-1-conductores", "--fecha", "2026-04-22", "--norma", norma)
        self.assertIn("a) Superar el límite máximo establecido hasta en 10 km/h", conductores.stdout)
        self.assertNotIn("\nL.3 |", conductores.stdout)

    def test_la_sentencia_sobre_la_edad_se_avisa_mientras_rige_el_texto_que_afecta(self):
        consultas = {
            dia: consulta("ver", "TP-IV", "--fecha", dia, "--norma", "pe-codigo-ejecucion-penal-dl-654")
            for dia in ("2026-01-23", "2026-01-24", "2026-12-20")
        }

        self.assertIn("internos de dieciséis a veintiún años", consultas["2026-01-23"].stdout)
        self.assertNotIn("Tribunal Constitucional", consultas["2026-01-23"].stderr)
        self.assertNotIn("dieciséis", consultas["2026-01-24"].stdout)
        self.assertIn("desde los 18 años", consultas["2026-01-24"].stderr)
        self.assertIn("4.1 La ejecución penal se rige", consultas["2026-12-20"].stdout)
        self.assertNotIn("Tribunal Constitucional", consultas["2026-12-20"].stderr)

    def test_el_titulo_no_conserva_los_avisos_que_intercala_spij(self):
        articulo = consulta("ver", "231", "--norma", "pe-codigo-penal-militar-policial-dleg-1094")

        self.assertIn("*Apoyo de de las Fuerzas Armadas y la Policía Nacional*", articulo.stdout)

    def test_la_modificacion_se_lee_aunque_spij_le_pegue_un_aviso(self):
        articulo = ("ver", "77", "--norma", "pe-codigo-ninos-adolescentes-ley-27337", "--fecha")

        antes = consulta(*articulo, "2015-05-07")
        despues = consulta(*articulo, "2015-05-08")

        self.assertNotIn("183-B", antes.stdout)
        self.assertIn("183-B", despues.stdout)

    def test_los_articulos_incorporados_siguen_la_numeracion_del_texto_ordenado(self):
        norma = "pe-codigo-ejecucion-penal-dl-654"
        incorporado = consulta("ver", "71-A", "--fecha", "2025-05-11", "--norma", norma)
        self.assertEqual(incorporado.returncode, 0, incorporado.stderr)
        self.assertIn("\n71-A.2 El tratamiento penitenciario busca mejorar capacidades", incorporado.stdout)

        derogado = consulta("ver", "71-A", "--fecha", "2026-12-20", "--norma", norma)
        self.assertIn("Derogado desde 2026-12-20 por [decreto-legislativo-1761]", derogado.stdout)

    def test_la_interpretacion_de_una_sentencia_se_avisa_desde_que_obliga(self):
        casos = (
            ("20", "pe-codigo-civil-dl-295", "orden de prelación entre los apellidos", "2021-10-13", "2021-10-14"),
            ("1", "pe-ley-cas-dl-1057", "régimen “especial” de contratación laboral", "2010-09-20", "2010-09-21"),
            ("6", "pe-ley-presupuesto-2013-ley-29951", "beneficios de toda índole", "2017-07-27", "2017-07-28"),
        )
        for articulo, norma, interpretacion, antes, desde in casos:
            for dia, avisa in ((antes, False), (desde, True)):
                with self.subTest(norma=norma, dia=dia):
                    resultado = consulta("ver", articulo, "--fecha", dia, "--norma", norma)
                    self.assertEqual(interpretacion in resultado.stderr, avisa)

    def test_las_disposiciones_pasan_de_la_septuagesima_novena(self):
        casos = (
            ("octogesima", "2012-12-05"),
            ("nonagesima-sexta", "2013-01-01"),
            ("centesima", "2013-01-01"),
            ("centesima-trigesima", "2013-01-01"),
        )
        for ordinal, dia in casos:
            with self.subTest(ordinal=ordinal):
                resultado = consulta(
                    "ver", f"complementarias-finales-{ordinal}", "--fecha", dia, "--norma", "pe-ley-presupuesto-2013-ley-29951",
                )
                self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_una_disposicion_complementaria_transitoria_rige_desde_que_se_incorpora(self):
        quinta = ("ver", "complementarias-transitorias-quinta", "--norma", "pe-reglamento-cas-ds-075-2008-pcm", "--fecha")

        antes = consulta(*quinta, "2011-07-27")
        despues = consulta(*quinta, "2011-07-28")

        self.assertIn("incorporado desde 2011-07-28", antes.stdout + antes.stderr)
        self.assertIn("*Competencia del Tribunal del Servicio Civil*", despues.stdout)

    def test_las_reformas_procesales_conservan_los_parrafos_vecinos(self):
        casos = (
            ("TP-III", "2026-07-21", "2026-07-22", "No podrán seguirse", "La excepción a esta norma"),
            ("68", "2023-12-21", "2023-12-22", "l. Recibir la manifestación", "m) Reunir"),
            ("261", "2025-03-10", "2025-03-11", "a) No se presente", "b) El sorprendido"),
            ("289", "2024-10-10", "2024-10-11", "La calidad y cantidad", "No podrá imponerse"),
            ("472", "2026-02-12", "2026-02-13", "1. El Fiscal está facultado", "2. El Fiscal requerirá"),
            ("476-A", "2018-03-12", "2018-03-13", "1. Si la información proporcionada", "2. El Fiscal decide"),
        )
        for articulo, antes, despues, cambiado, vecino in casos:
            with self.subTest(articulo=articulo):
                resultado = consulta(
                    "diferencia", articulo, antes, despues,
                    "--norma", "pe-codigo-procesal-penal-dl-957",
                )
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                agregados = [linea[1:] for linea in resultado.stdout.splitlines() if linea.startswith("+")]
                self.assertEqual(sum(linea.startswith(cambiado) for linea in agregados), 1)
                self.assertIn(f"\n {vecino}", resultado.stdout)
                self.assertNotIn("Anotación por revisar", resultado.stderr)

    def test_la_derogacion_del_numeral_citado_quita_la_cita_entera(self):
        resultado = consulta(
            "diferencia", "modificatorias-y-derogatorias-segunda", "2004-11-23", "2004-11-24",
            "--norma", "pe-codigo-procesal-penal-dl-957",
        )

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("\n-1. Si al concluir los procesos", resultado.stdout)
        self.assertIn("\n-2. El haber procedido", resultado.stdout)
        self.assertIn("\n 2. “Artículo 4", resultado.stdout)

    def test_el_epigrafe_del_articulo_222_se_sustituye_sin_absorber_el_cuerpo(self):
        resultado = consulta(
            "diferencia", "222", "2026-02-12", "2026-02-13",
            "--norma", "pe-codigo-procesal-penal-dl-957",
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("+*Devolución de bienes incautados y entrega de bienes sustraídos u otorgados en acto de extorsión*", resultado.stdout)
        self.assertNotIn("comillas sin cierre", resultado.stderr)

    def test_el_decreto_1757_no_cambia_el_texto_al_dia_siguiente_de_publicarse(self):
        for articulo in ("473", "477", "480"):
            with self.subTest(articulo=articulo):
                resultado = consulta(
                    "diferencia", articulo, "2026-12-15", "2026-12-16",
                    "--norma", "pe-codigo-procesal-penal-dl-957",
                )
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertNotIn("+++ 2026-12-16", resultado.stdout)
                self.assertIn("vigencia pendiente de la publicación del decreto supremo", resultado.stderr)

    def ingerir(self, *cambios, identificador=CAPTURA):
        contenido = (ROOT / f"fuentes/spij/{identificador}.txt").read_text(encoding="utf-8")
        for original, cambiado in cambios:
            self.assertIn(original, contenido)
            contenido = contenido.replace(original, cambiado, 1)
        captura = self.directorio / "captura.txt"
        captura.write_text(contenido, encoding="utf-8")
        return captura

    def test_una_captura_sin_cambios_no_propone_nada(self):
        resultado = consulta("ingerir", CAPTURA, str(self.ingerir()))

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("Cambios de rutina: 0. Por revisar: 0.", resultado.stdout)

    def test_una_reforma_posterior_es_rutinaria_y_exige_registrar_la_ley(self):
        captura = str(self.ingerir((PARRAFO, ANOTACION.format(parrafo=PARRAFO))))
        propuesta = consulta("ingerir", CAPTURA, captura)
        aplicada = consulta("ingerir", CAPTURA, captura, "--aplicar")

        self.assertEqual(propuesta.returncode, 0, propuesta.stderr)
        self.assertIn("Cambios de rutina: 1. Por revisar: 0.", propuesta.stdout)
        self.assertIn("rutina\t4\t2030-01-11\tversión nueva", propuesta.stdout)
        self.assertEqual(aplicada.returncode, 1)
        self.assertIn("registre primero en catalogo/actos:ley-99999", aplicada.stderr)

    def test_la_anotacion_de_otro_articulo_sin_version_nueva_necesita_revision(self):
        reforma = (PARRAFO, ANOTACION.format(parrafo=PARRAFO))
        captura = str(self.ingerir(reforma, (ARTICULO_5, ANOTACION_SIN_CAMBIO)))
        propuesta = consulta("ingerir", CAPTURA, captura)
        aplicada = consulta("ingerir", CAPTURA, captura, "--aplicar")

        self.assertIn("Cambios de rutina: 1. Por revisar: 1.", propuesta.stdout)
        self.assertIn("rutina\t4\t2030-01-11\tversión nueva", propuesta.stdout)
        self.assertRegex(propuesta.stdout, "revisar\t5\t[^\t]*\tanotación sin versión nueva: ley-99999, 2030-01-10")
        self.assertEqual(aplicada.returncode, 1)
        self.assertIn("1 cambios necesitan revisión", aplicada.stderr)

    def test_la_anotacion_de_un_capitulo_es_rutinaria_si_sus_articulos_tienen_version_nueva(self):
        propuesta = consulta("ingerir", CAPTURA, str(self.ingerir((CAPITULO_SIGUIENTE, CAPITULO_VIGENTE))))

        self.assertIn("Cambios de rutina: 3. Por revisar: 0.", propuesta.stdout)
        self.assertIn("rutina\t161\t2030-01-11\tversión nueva", propuesta.stdout)
        self.assertIn("rutina\t162\t2030-01-11\tversión nueva", propuesta.stdout)

    def test_un_capitulo_sustituido_no_cierra_el_del_mismo_numero_en_otro_titulo(self):
        captura = self.ingerir(
            ("\nCAPITULO I\n", "\nCAPITULO XI\n"),
            (CAPITULO_SIGUIENTE, CAPITULO_VIGENTE),
        )
        propuesta = consulta("ingerir", CAPTURA, str(captura))

        self.assertEqual(propuesta.returncode, 0, propuesta.stderr)
        self.assertIn("rutina\t161\t2030-01-11\tversión nueva", propuesta.stdout)
        self.assertNotRegex(propuesta.stdout, r"(?m)^(rutina|revisar)\t[123]\t2030-01-11\t")

    def test_un_cambio_en_el_texto_ya_registrado_necesita_revision(self):
        captura = str(self.ingerir((PARRAFO, PARRAFO.replace("matrimonio", "concubinato"))))
        propuesta = consulta("ingerir", CAPTURA, captura)
        aplicada = consulta("ingerir", CAPTURA, captura, "--aplicar")

        self.assertIn("revisar\t4\t1993-12-31\ttexto ya registrado que cambia", propuesta.stdout)
        self.assertEqual(aplicada.returncode, 1)
        self.assertIn("1 cambios necesitan revisión", aplicada.stderr)

    def test_un_cambio_de_epigrafe_o_de_atribucion_necesita_revision(self):
        for caso, original, cambiado, aviso in [
            ("epígrafe", EPIGRAFE, EPIGRAFE + " alterado", "sumilla ya registrada que cambia"),
            ("atribución", ATRIBUCION, ATRIBUCION.replace("30819", "30818"), "acto ya registrado que cambia"),
        ]:
            with self.subTest(caso):
                captura = str(self.ingerir((original, cambiado), identificador=CAPTURA_PENAL))
                propuesta = consulta("ingerir", CAPTURA_PENAL, captura)
                aplicada = consulta("ingerir", CAPTURA_PENAL, captura, "--aplicar")

                self.assertRegex(propuesta.stdout, f"revisar\t108-B\t[^\t]+\t{aviso}")
                self.assertEqual(aplicada.returncode, 1)
                self.assertIn("necesitan revisión", aplicada.stderr)


class CapturaNuevaTest(ConCopia):
    def test_aplicar_una_captura_guarda_el_texto_con_su_huella_nueva(self):
        captura = self.directorio / "captura.txt"
        captura.write_text((ROOT / "fuentes/spij/H1388988.txt").read_text(encoding="utf-8") + "\n", encoding="utf-8")

        aplicada = consulta("ingerir", "H1388988", str(captura), "--aplicar", raiz=self.copia)

        self.assertEqual(aplicada.returncode, 0, aplicada.stderr)
        self.assertEqual((self.copia / "fuentes/spij/H1388988.txt").read_bytes(), captura.read_bytes())
        self.assertEqual(consulta("check", raiz=self.copia).returncode, 0)


class ExpedientesTest(ConCopia):
    def leer_expedientes(self):
        return {ruta.stem: self.leer(ruta) for ruta in (self.copia / "catalogo/expedientes").glob("*.json")}

    def capturar(self, proyecto, pasos, camara="C", revisa=None):
        """Guarda un expediente del portal. Cada paso es (fecha, estado, detalle, archivos)."""
        campos = ("fecha", "desEstado", "detalle", "archivos")
        comunes = {"desComisiones": None, "codTipoParl": camara}
        general = {"proyectoLey": proyecto}
        if revisa:
            general |= {"remitidaSentido": "POR", "remitidaProyectoLey": revisa}
        datos = {
            "general": general,
            "acumulados": None,
            "seguimientos": [comunes | dict(zip(campos, paso)) for paso in pasos],
        }

        capturas = self.directorio / "capturas"
        capturas.mkdir(exist_ok=True)
        (capturas / f'{proyecto.replace("/", "-")}.json').write_text(json.dumps(datos), encoding="utf-8")
        return capturas

    def importar(self, proyecto, *pasos):
        capturas = self.capturar(proyecto, pasos)
        resultado = ejecutar(self.copia, "herramientas/importar-expedientes.py", str(capturas))

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return self.leer_expedientes()

    def test_importar_reune_los_expedientes_de_las_dos_camaras(self):
        publicada = ("2026-12-24T09:00:00.000-05:00", "Publicada en el Diario Oficial El Peruano", "LEY N° 32758", None)
        aprobada = ("2026-12-03T15:46:00.000-05:00", "Aprobado", "ASISTENCIA Y VOTACIÓN", None)
        importador = "herramientas/importar-expedientes.py"

        capturas = self.capturar("00041-2026-2031-S", [publicada], camara="S", revisa="00535-2026-2031-CD")
        sin_origen = ejecutar(self.copia, importador, str(capturas))
        self.capturar("00535-2026-2031-CD", [aprobada], camara="D")
        completa = ejecutar(self.copia, importador, str(capturas))
        registro = self.leer("catalogo/expedientes/ley-32758.json")

        self.assertEqual(sin_origen.returncode, 1)
        self.assertIn("falta capturar 00535-2026-2031-CD", sin_origen.stderr)
        self.assertEqual(completa.returncode, 0, completa.stderr)
        self.assertEqual((registro["proyecto"], registro["revision"]), ("00535-2026-2031-CD", "00041-2026-2031-S"))
        self.assertEqual(
            [(paso["fecha"], paso["camara"]) for paso in registro["seguimientos"]],
            [("2026-12-24", "S"), ("2026-12-03", "D")],
        )

    def test_importar_un_acumulado_conserva_el_expediente_registrado(self):
        anteriores = self.leer_expedientes()

        publicada = ("2025-05-12T09:00:00.000-05:00", "Publicada en el Diario Oficial El Peruano", "LEY N° 32331", None)

        self.assertEqual(self.importar("06505/2023-CR", publicada), anteriores)

    def test_importar_fecha_en_lima_y_conserva_el_recuento_leido(self):
        anterior = self.leer("catalogo/expedientes/ley-31751.json")["seguimientos"]
        leida, sin_leer = ({"proyectoArchivoId": numero, "publico": True} for numero in (95251, 1))

        registros = self.importar(
            "03991/2022-CR",
            ("2023-05-25T09:00:00.000-05:00", "Publicada en el Diario Oficial El Peruano", "LEY N° 31751", None),
            ("2023-05-11T01:30:00.000+00:00", "Aprobado 1era. votación", "ASISTENCIA Y VOTACIÓN", [sin_leer]),
            ("2023-04-14T01:30:00.000+00:00", "Aprobado 1era. votación", "ASISTENCIA Y VOTACIÓN", [sin_leer, leida]),
        )

        _, nuevo, releido = registros["ley-31751"]["seguimientos"]
        self.assertEqual(nuevo["fecha"], "2023-05-10")
        self.assertTrue(nuevo["fuente"].endswith("/archivo/MQ==/pdf"))
        self.assertNotIn("votos", nuevo)
        self.assertEqual(releido["votos"], {"favor": 76, "contra": 19, "abstencion": 2})
        self.assertIn(releido, anterior)

    def incorporar(self, registro, ley="ley-25291"):
        (self.directorio / f"{ley}.json").write_text(json.dumps(registro), encoding="utf-8")
        return ejecutar(self.copia, "herramientas/incorporar-expedientes.py", str(self.directorio))

    def test_incorporar_agrega_un_registro_valido_y_rechaza_uno_sin_conciliar(self):
        anteriores = self.leer_expedientes()
        paso = {"fecha": "1990-12-24", "estado": "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO", "detalle": "Ley 25291"}
        fuente = "https://www2.congreso.gob.pe/ley/25291"
        registro = {"proyecto": "00263/1990-CR", "acumulados": [], "fuente": fuente, "seguimientos": [paso]}

        rechazado = self.incorporar(registro | {"seguimientos": [paso | {"fecha": "1990-12-25"}]})
        sin_cambios = self.leer_expedientes()
        aceptado = self.incorporar(registro)

        self.assertEqual(rechazado.returncode, 1)
        self.assertIn("sin conciliar entre SPIJ y el Congreso: ley-25291", rechazado.stderr)
        self.assertEqual(sin_cambios, anteriores)
        self.assertEqual(aceptado.returncode, 0, aceptado.stderr)
        self.assertEqual(self.leer_expedientes(), anteriores | {"ley-25291": registro})

    def test_un_acto_tiene_la_misma_fecha_de_publicacion_en_todos_los_textos(self):
        predial = ("tributacion", {"ley-27616": "2001-12-29", "ley-27305": "2000-07-14"})

        self.assertEqual(
            expedientes.reunir_publicaciones([predial, ("municipalidades", {"ley-27616": "2001-12-29"})]),
            {"ley-27616": "2001-12-29", "ley-27305": "2000-07-14"},
        )
        with self.assertRaisesRegex(ValueError, "ley-27616.*2001-12-29 en tributacion, 2004-12-29 en municipalidades"):
            expedientes.reunir_publicaciones([predial, ("municipalidades", {"ley-27616": "2004-12-29"})])

    def test_una_ley_cuya_anotacion_solo_anuncia_el_texto_figura_entre_las_que_reforman(self):
        for ley, reforma in (
            ("ley-26182", "pe-ley-beneficios-sociales-dl-688 · 11"),
            ("ley-28577", "pe-codigo-penal-dl-635 · 47"),
            ("ley-26827", "pe-codigo-procesal-civil-dl-768 · 65"),
        ):
            with self.subTest(ley=ley):
                self.assertIn(reforma, consulta("expediente", ley).stdout.splitlines())

    def test_una_ley_sin_proyecto_conserva_los_pasos_que_citan_su_fuente(self):
        fuente = "https://www2.congreso.gob.pe/ley/25291"
        publicada = {"fecha": "1990-12-24", "estado": "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO", "detalle": "Ley 25291"}
        aprobada = {"fecha": "1990-11-29", "estado": "APROBADO EN EL PLENO", "detalle": "El Pleno aprobó el texto."}
        registro = {"brecha": {"detalle": "El índice no nombra el proyecto.", "fuentes": [fuente]}}

        sin_fuente = self.incorporar(registro | {"seguimientos": [publicada | {"fuente": fuente}, aprobada]})
        citados = [paso | {"fuente": fuente} for paso in (publicada, aprobada)]
        aceptado = self.incorporar(registro | {"seguimientos": citados})
        informe = consulta("expediente", "ley-25291", raiz=self.copia)

        self.assertIn("paso sin fuente en una ley sin proyecto: ley-25291", sin_fuente.stderr)
        self.assertEqual(aceptado.returncode, 0, aceptado.stderr)
        self.assertIn("Brecha · El índice no nombra el proyecto.", informe.stdout)
        self.assertIn("1990-11-29\tAPROBADO EN EL PLENO", informe.stdout)

    def test_incorporar_rechaza_un_proyecto_que_su_registro_contradice(self):
        publicada = {"fecha": "2008-11-27", "estado": "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO", "detalle": "Ley 29282"}
        fuente = "https://www2.congreso.gob.pe/ley/29282"
        registro = {"proyecto": "00155/2006-CR", "acumulados": [], "fuente": fuente, "seguimientos": [publicada]}

        otro_anio = self.incorporar(registro | {"proyecto": "00155/2008-CR"}, "ley-29282")
        omitido = self.incorporar(registro | {"acumulados": ["09999/2006-CR"]}, "ley-29282")
        ajeno = self.incorporar(registro | {"proyecto": "00311/2006-CR"}, "ley-29282")

        self.assertIn("proyecto distinto del registro 2006: 00155/2008-CR, impreso 00155/2006-CR", otro_anio.stderr)
        self.assertIn("proyecto ausente del registro 2006: 09999/2006-CR", omitido.stderr)
        self.assertIn("proyecto 00155 del período 2006 ausente del registro de ley-29282", ajeno.stderr)

    def test_incorporar_rechaza_un_recuento_que_no_aprueba_o_no_es_el_de_su_detalle(self):
        publicada = {"fecha": "2008-11-27", "estado": "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO", "detalle": "Ley 29282"}
        fuente = "https://www2.congreso.gob.pe/ley/29282"
        registro = {"proyecto": "00155/2006-CR", "acumulados": [], "fuente": fuente}
        casos = {
            "recuento contrario a la aprobación": {"favor": 20, "contra": 44, "abstencion": 0},
            "recuento mayor que el número legal": {"favor": 99, "contra": 20, "abstencion": 2},
            "recuento distinto de su detalle": {"favor": 65, "contra": 0, "abstencion": 0},
            "recuento mal formado": {"contra": 2, "abstencion": 0},
        }

        for motivo, votos in casos.items():
            with self.subTest(motivo):
                detalle = "20 votos a favor y 44 en contra"
                paso = {"fecha": "2008-11-06", "estado": "APROBADO EN PRIMERA VOTACIÓN", "detalle": detalle, "votos": votos}
                resultado = self.incorporar(registro | {"seguimientos": [paso, publicada]})
                self.assertIn(motivo, resultado.stderr)

    def test_los_votos_orales_explican_una_aprobacion_que_el_tablero_no_da(self):
        publicada = {"fecha": "2008-11-27", "estado": "PUBLICADA EN EL DIARIO OFICIAL EL PERUANO", "detalle": "Ley 29282"}
        fuente = "https://www2.congreso.gob.pe/ley/29282"
        registro = {"proyecto": "00155/2006-CR", "acumulados": [], "fuente": fuente}
        detalle = "35 votos a favor y 35 en contra; con los votos orales, 43 a favor y 37 en contra"
        paso = {"fecha": "2008-11-06", "estado": "APROBADO EN PRIMERA VOTACIÓN", "detalle": detalle}
        empate, aprobada = {"favor": 35, "contra": 35}, {"favor": 43, "contra": 37}

        explicada = self.incorporar(registro | {"seguimientos": [paso | {"votos": empate, "votos_finales": aprobada}, publicada]})
        sobrante = self.incorporar(registro | {"seguimientos": [paso | {"votos": aprobada, "votos_finales": aprobada}, publicada]})

        self.assertNotIn("recuento", explicada.stderr)
        self.assertNotIn("votos finales", explicada.stderr)
        self.assertIn("votos finales que no deciden la aprobación", sobrante.stderr)

    def test_la_cobertura_cuenta_las_aprobaciones_y_no_los_dictamenes(self):
        for ley, estado, detalle in [
            ("ley-25291", "APROBADO EN EL PLENO", "El Pleno aprobó el texto por unanimidad."),
            ("ley-25372", "CON DICTAMEN", "Justicia · Por unanimidad, después de la votación."),
        ]:
            paso = {"fecha": "1990-11-29", "estado": estado, "detalle": detalle}
            registro = {"proyecto": "00263/1990-CR", "acumulados": [], "seguimientos": [paso]}
            self.escribir(f"catalogo/expedientes/{ley}.json", registro)

        resultado = consulta("cobertura", raiz=self.copia)

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertRegex(resultado.stdout, r"pe-codigo-civil-dl-295\t1990-1992\t4\t2\t2/2 [^\t]+\t1/2 ")


class CodigosTest(unittest.TestCase):
    def test_la_clausula_de_vigencia_de_la_ley_fija_la_fecha(self):
        for norma, articulo, entrada in [
            ("pe-codigo-penal-dl-635", "307-A", "2012-03-15\tdecreto-legislativo-1102"),
            ("pe-codigo-penal-dl-635", "102", "2019-02-02\tdecreto-legislativo-1373"),
            ("pe-codigo-penal-dl-635", "36", "2020-02-14\tdecreto-de-urgencia-019-2019"),
            ("pe-codigo-penal-dl-635", "243-B", "2002-03-24\tley-27649"),
            ("pe-codigo-procesal-penal-dl-957", "248", "2017-03-30\tdecreto-legislativo-1301"),
        ]:
            with self.subTest(norma=norma, articulo=articulo):
                resultado = consulta("historial", articulo, "--norma", norma)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(entrada, resultado.stdout)

    def test_un_tramo_de_articulos_comienza_en_la_fecha_que_fija_la_ley(self):
        norma = "pe-codigo-penal-militar-policial-dleg-1094"
        for articulo, desde in [("142", "2010-09-02"), ("143", "2011-01-01"), ("311", "2011-01-01"), ("312", "2010-09-02")]:
            with self.subTest(articulo=articulo):
                resultado = consulta("historial", articulo, "--norma", norma)
                self.assertIn(f"{desde}\t{norma}", resultado.stdout)

    def test_el_codigo_de_comercio_recupera_los_articulos_que_la_captura_omite(self):
        norma = "pe-codigo-comercio-1902"
        antes, despues = (consulta("ver", "883", "--norma", norma, "--fecha", dia) for dia in ("1932-08-27", "1932-08-28"))

        self.assertIn("podrá constituirse en estado de suspensión de pagos", antes.stdout)
        self.assertNotIn("suspensión de pagos", despues.stdout)
        self.assertIn("edición privada, no con la publicación oficial", antes.stdout + antes.stderr)

        orden = [unidad for unidad in normas.unidades(norma) if unidad.isdigit()]
        self.assertEqual(orden[orden.index("882"):][:2], ["882", "883"])
        self.assertEqual(orden[orden.index("952"):][:2], ["952", "953"])

    def test_la_constitucion_de_1979_da_dieciseis_dias_a_la_ley_sin_clausula(self):
        for norma, articulo, entrada in [
            ("pe-codigo-penal-dl-635", "1", "1991-04-24\tpe-codigo-penal-dl-635"),
            ("pe-codigo-penal-dl-635", "195", "1992-03-13\tley-25404"),
            ("pe-codigo-penal-dl-635", "20", "1992-06-21\tdecreto-ley-25564"),
            ("pe-codigo-civil-dl-295", "1599", "1991-12-13\tdecreto-legislativo-757"),
            ("pe-codigo-civil-dl-295", "2", "1993-07-28\tresolucion-ministerial-010-93-jus"),
        ]:
            with self.subTest(norma=norma, articulo=articulo):
                resultado = consulta("historial", articulo, "--norma", norma)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(entrada, resultado.stdout)

    def test_la_consulta_advierte_las_anotaciones_sin_resolver(self):
        resultado = consulta("ver", "52", "--norma", "pe-codigo-penal-dl-635")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("Artículo 52", resultado.stdout)
        self.assertNotIn("entrada en vigor sin fecha calculable", resultado.stderr)
        self.assertIn("La Ley 29499 remite el inicio a calendarios", resultado.stderr)

    def test_las_reformas_parciales_conservan_los_numerales_del_articulo_36(self):
        norma = ("--norma", "pe-codigo-penal-dl-635")
        for fecha in ("2007-10-19", "2009-11-20", "2013-01-18", "2013-01-19"):
            with self.subTest(fecha=fecha):
                resultado = consulta("ver", "36", *norma, "--fecha", fecha)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual(resultado.stdout.count("1. Privación de la función"), 1)
                self.assertEqual(resultado.stdout.count("7. Suspensión o cancelación"), 1)
                self.assertEqual("9. Incapacidad definitiva" in resultado.stdout, fecha == "2013-01-19")

    def test_una_ley_diferida_no_reemplaza_el_texto_de_otra_publicada_despues(self):
        casos = (
            ("pe-codigo-penal-dl-635", "279", "2016-07-06", "ley-30299", "decreto-legislativo-1237"),
            ("pe-codigo-penal-dl-635", "296", "2007-11-20", "ley-29037", "decreto-legislativo-982"),
        )
        for norma, articulo, dia, diferida, posterior in casos:
            with self.subTest(articulo=articulo):
                historial = consulta("historial", articulo, "--norma", norma)
                resultado = consulta("ver", articulo, "--norma", norma, "--fecha", dia)

                self.assertIn(f"\t{posterior}\t", historial.stdout)
                self.assertNotIn(f"\t{diferida}\t", historial.stdout)
                self.assertIn(f"antes de que {diferida} entrara en vigor", resultado.stderr)

    def test_una_ley_diferida_rige_en_los_numerales_que_nadie_reescribio(self):
        norma = ("--norma", "pe-codigo-procesal-penal-dl-957")
        resultado = consulta("ver", "230", *norma, "--fecha", "2014-07-01")
        articulo_nuevo = consulta("historial", "279-C", "--norma", "pe-codigo-penal-dl-635")

        self.assertIn("6. La interceptación no puede durar más de sesenta", resultado.stdout)
        self.assertEqual(resultado.stdout.count("4. Los concesionarios de servicios públicos"), 1)
        self.assertIn("2016-07-06\tley-30299\t", articulo_nuevo.stdout)

    def test_el_codigo_tributario_usa_sus_propios_nombres_de_unidad(self):
        for unidad, texto in (
            ("TP-IV", "# Norma IV del Título Preliminar"),
            ("finales-septuagesimo-cuarta", "La mención a convenios internacionales"),
        ):
            with self.subTest(unidad=unidad):
                resultado = consulta("ver", unidad, "--norma", "pe-codigo-tributario-dl-816")

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(texto, resultado.stdout)

    def test_un_titulo_con_punto_es_del_articulo_que_sigue(self):
        norma = ("--norma", "pe-ley-organica-poder-judicial-tuo-ds-017-93-jus")
        titulo = "Carácter vinculante de las decisiones judiciales"

        self.assertNotIn(titulo, consulta("ver", "3", *norma).stdout)
        self.assertIn(titulo, consulta("ver", "4", *norma).stdout)

    def test_un_titulo_con_punto_en_la_linea_de_su_articulo_es_su_titulo(self):
        for norma, unidad, titulo in (
            ("pe-reglamento-nacional-transito-tuo-ds-016-2009-mtc", "108", "Discapacidad posterior"),
            ("pe-codigo-penal-militar-policial-dleg-1094", "411", "Correlación entre sentencia y acusación"),
        ):
            with self.subTest(norma=norma):
                self.assertIn(f"*{titulo}*", consulta("ver", unidad, "--norma", norma).stdout)

    def test_una_oracion_corta_en_la_linea_del_articulo_es_su_texto(self):
        articulo = consulta("ver", "TP-IV", "--norma", "pe-codigo-penal-dl-635").stdout

        self.assertIn("\nLa pena, necesariamente, precisa de la lesión", articulo)

    def test_el_texto_sin_punto_final_no_es_el_titulo_del_articulo_que_sigue(self):
        norma = ("--norma", "pe-reglamento-patrimonio-cultural-ds-011-2006-ed")
        texto = "Cualquier modalidad de proyecto de investigación relativa a patrimonio cultural subacuático"

        self.assertIn(texto, consulta("ver", "73", *norma).stdout)
        self.assertNotIn(texto, consulta("ver", "74", *norma).stdout)

    def test_una_linea_declarada_sin_punto_final_se_queda_en_su_articulo(self):
        norma = ("--norma", "pe-ley-forestal-fauna-silvestre-ley-29763")
        texto = "evitando prácticas monopólicas"

        self.assertIn(texto, consulta("ver", "56", *norma).stdout)
        self.assertNotIn(texto, consulta("ver", "57", *norma).stdout)

    def test_la_ultima_celda_de_un_cuadro_no_se_pierde_ante_un_articulo_con_titulo(self):
        for norma, unidad, celda in (
            ("pe-ley-carrera-personal-policia-nacional-dleg-1149", "84", "55 años"),
            ("pe-reglamento-gestion-forestal-ds-018-2015-minagri", "4", "ZF: Zonificación Forestal"),
        ):
            with self.subTest(norma=norma):
                self.assertIn(celda, consulta("ver", unidad, "--norma", norma).stdout)

    def test_el_nombre_de_una_seccion_no_entra_en_el_articulo_anterior(self):
        articulo = consulta("ver", "121", "--norma", "pe-codigo-penal-militar-policial-dleg-1094").stdout

        self.assertNotIn("Omisión de deberes del mando", articulo)

    def test_la_llamada_a_una_nota_no_entra_en_el_titulo(self):
        articulo = consulta("ver", "171", "--norma", "pe-codigo-tributario-dl-816").stdout

        self.assertIn("*PRINCIPIOS DE LA POTESTAD SANCIONADORA*", articulo)

    def test_un_inciso_con_letra_y_numero_sigue_despues_de_las_concordancias(self):
        articulo = consulta("ver", "31", "--norma", "pe-reglamento-recursos-hidricos-ds-001-2010-ag").stdout

        for numero in range(1, 7):
            self.assertIn(f"\ng.{numero} ", articulo)

    def test_una_nota_fecha_el_numeral_de_un_articulo_de_tres_cifras(self):
        norma = ("--norma", "pe-reglamento-recursos-hidricos-ds-001-2010-ag")
        numeral = "103.4 El Marco Metodológico es aprobado"

        self.assertNotIn(numeral, consulta("ver", "103", *norma, "--fecha", "2017-11-16").stdout)
        self.assertIn(numeral, consulta("ver", "103", *norma, "--fecha", "2017-11-17").stdout)

    def test_un_articulo_incorporado_con_letra_y_numero_conserva_su_titulo_y_sus_numerales(self):
        articulo = consulta("ver", "28-A-1", "--norma", "pe-reglamento-patrimonio-cultural-ds-011-2006-ed").stdout

        self.assertIn("\n*Autorización sectorial para la ejecución de inversiones en espacios públicos", articulo)
        self.assertIn("\n28-A-1.2 La autorización del Ministerio de Cultura", articulo)

    def test_un_numeral_con_letra_minuscula_lleva_la_fecha_de_su_cambio(self):
        tacha = ("ver", "43-A", "--norma", "pe-tuo-reglamento-general-registros-publicos-res-126-2012-sunarp", "--fecha")
        numeral = "\n43.a.2 En los supuestos antes mencionados"

        self.assertNotIn(numeral, consulta(*tacha, "2025-07-31").stdout)
        self.assertIn(numeral, consulta(*tacha, "2025-08-01").stdout)

    def test_un_numeral_con_letra_y_parentesis_no_cierra_el_que_lo_precede(self):
        funciones = ("ver", "2", "--norma", "pe-ley-policia-nacional-dleg-1267", "--fecha")
        anterior, agregado = "\n7) Prevenir, combatir, investigar", "\n7-A) Prevenir e investigar"

        antes, despues = consulta(*funciones, "2018-09-16").stdout, consulta(*funciones, "2018-09-17").stdout

        self.assertIn(anterior, antes)
        self.assertNotIn(agregado, antes)
        self.assertIn(anterior, despues)
        self.assertIn(agregado, despues)

    def test_una_resolucion_del_superintendente_de_registros_deroga_el_articulo(self):
        vehicular = "pe-reglamento-registro-propiedad-vehicular-res-039-2013-sunarp"
        ultima = consulta("historial", "18", "--norma", vehicular).stdout.splitlines()[-1]

        self.assertTrue(ultima.startswith("2014-09-19\tresolucion-226-2014-sunarp-sn"), ultima)
        self.assertTrue(ultima.endswith("derogado"), ultima)

    def test_una_disposicion_complementaria_y_final_es_una_unidad(self):
        vehicular = ("--norma", "pe-reglamento-registro-propiedad-vehicular-res-039-2013-sunarp")
        octava = consulta("ver", "complementarias-y-finales-octava", *vehicular).stdout

        self.assertIn("\nEl presente Reglamento entrará en vigencia de manera progresiva", octava)
        self.assertNotIn("Expedición de publicidad masiva", octava)

    def test_un_articulo_incorporado_bajo_un_rotulo_nace_con_el_acto_que_lo_incorpora(self):
        norma = ("--norma", "pe-reglamento-ley-gas-natural-ds-040-99-em")
        antes = consulta("ver", "19", *norma, "--fecha", "2009-06-09").stdout
        despues = consulta("ver", "19", *norma, "--fecha", "2009-06-10").stdout

        self.assertIn("incorporado desde 2009-06-10 por decreto-supremo-048-2009-em", antes)
        self.assertIn("*Prohibición del venteo de Gas Natural*", despues)

    def test_un_titulo_incluido_nace_con_el_acto_que_lo_incluye_y_muere_con_el_que_lo_deroga(self):
        historial = consulta(
            "historial", "titulo-iv", "--norma", "pe-ley-igv-isc-tuo-ds-055-99-ef"
        ).stdout

        incluido, derogado = (linea.split("\t") for linea in historial.splitlines())
        self.assertEqual(incluido[:2] + incluido[-1:], ["2000-11-01", "ley-27350", "incorporado"])
        self.assertEqual(
            derogado[:2] + derogado[-1:], ["2001-05-01", "decreto-legislativo-918", "derogado"]
        )

    def test_los_parrafos_agregados_a_un_texto_sustituido_no_fechan_a_sus_vecinos(self):
        norma = ("--norma", "pe-ley-organica-municipalidades-ley-27972")
        antes = consulta("ver", "133", *norma, "--fecha", "2025-06-16").stdout
        despues = consulta("ver", "133", *norma, "--fecha", "2025-06-17").stdout

        for texto in (antes, despues):
            self.assertEqual(texto.count("Son recursos de la municipalidad de centro poblado"), 1)
            self.assertEqual(texto.count("4. Otros recursos que resulten de convenios"), 1)
        self.assertNotIn("deben ser como mínimo el 75 %", antes)
        self.assertIn("deben ser como mínimo el 75 %", despues)

    def test_la_ley_de_gobiernos_regionales_separa_la_undecima_de_la_duodecima(self):
        norma = ("--norma", "pe-ley-organica-gobiernos-regionales-ley-27867")
        undecima = consulta("ver", "transitorias-complementarias-y-finales-undecima", *norma).stdout
        duodecimo = consulta("ver", "transitorias-complementarias-y-finales-duodecimo", *norma).stdout

        self.assertIn("eligen entre ellos a un Consejero Delegado", undecima)
        self.assertNotIn("Direcciones Regionales Sectoriales", undecima)
        self.assertIn("Direcciones Regionales Sectoriales", duodecimo)

    def test_una_ley_cambia_tambien_lo_que_la_captura_omite_en_su_nota(self):
        norma = ("--norma", "pe-ley-organica-gobiernos-regionales-ley-27867")
        antes = consulta("ver", "21", *norma, "--fecha", "2022-03-06").stdout
        despues = consulta("ver", "21", *norma, "--fecha", "2022-03-07").stdout

        self.assertIn("El Presidente Regional tiene las siguientes atribuciones:", antes)
        self.assertIn("El Gobernador Regional tiene las siguientes atribuciones:", despues)
        self.assertNotIn("El Presidente Regional tiene", despues)

    def test_una_ley_que_espera_un_reglamento_rige_desde_que_este_se_aprueba(self):
        norma = ("--norma", "pe-ley-organica-gobiernos-regionales-ley-27867")
        antes = consulta("ver", "48", *norma, "--fecha", "2013-08-07").stdout
        despues = consulta("ver", "48", *norma, "--fecha", "2013-08-08").stdout

        self.assertNotIn("respecto de las microempresas", antes)
        self.assertIn("respecto de las microempresas", despues)

    def test_una_ley_cambia_solo_el_apartado_que_cita(self):
        norma = ("--norma", "pe-ley-organica-municipalidades-ley-27972")
        antes = consulta("ver", "73", *norma, "--fecha", "2018-04-18").stdout
        despues = consulta("ver", "73", *norma, "--fecha", "2018-04-19").stdout

        self.assertNotIn("frente al cambio climático", antes)
        self.assertIn("frente al cambio climático", despues)
        self.assertEqual(despues.count("Formular, aprobar, ejecutar y monitorear los planes"), 1)
        self.assertIn("3.2. Proponer la creación de áreas", despues)

    def test_un_numeral_incorporado_conserva_la_fecha_de_cada_cambio_posterior(self):
        norma = ("--norma", "pe-codigo-tributario-dl-816")
        antes = consulta("ver", "87", *norma, "--fecha", "2018-08-02").stdout
        despues = consulta("ver", "87", *norma, "--fecha", "2018-08-03").stdout
        previo = consulta("ver", "87", *norma, "--fecha", "2016-12-31").stdout

        self.assertNotIn("asistencia administrativa mutua, para lo cual", previo)
        self.assertIn("para lo cual los administrados deben:", antes)
        self.assertIn("15.2 Concurrir a las oficinas de la SUNAT", antes)
        self.assertNotIn("15.4 Realizar", antes)
        self.assertIn("para lo cual los administrados, entre otros, deben:", despues)
        self.assertIn("15.4 Realizar", despues)

    def test_una_ley_rige_mas_tarde_solo_en_los_articulos_que_su_clausula_nombra(self):
        for norma, articulo, inicio, acto in (
            ("pe-codigo-tributario-dl-816", "87", "2022-02-19", "decreto-legislativo-1523"),
            ("pe-codigo-tributario-dl-816", "106", "2023-03-01", "decreto-legislativo-1523"),
            ("pe-codigo-procesal-civil-dl-768", "419", "2015-02-10", "ley-30293"),
            ("pe-codigo-procesal-civil-dl-768", "167", "2015-06-19", "ley-30293"),
        ):
            with self.subTest(norma=norma, articulo=articulo):
                historial = consulta("historial", articulo, "--norma", norma)

                self.assertIn(f"{inicio}\t{acto}\t", historial.stdout)

    def test_cada_clausula_de_un_acto_fecha_los_articulos_de_la_ley_que_nombra(self):
        for norma, articulo, inicio in (
            ("pe-ley-responsabilidad-personas-juridicas-ley-30424", "2", "2023-05-14"),
            ("pe-ley-penal-tributaria-dleg-813", "17", "2023-11-13"),
        ):
            with self.subTest(norma=norma):
                historial = consulta("historial", articulo, "--norma", norma)

                self.assertIn(f"{inicio}\tley-31740\t", historial.stdout)

    def test_un_parrafo_diferido_espera_su_fecha_y_el_resto_del_articulo_ya_rige(self):
        igualdad = ("--norma", "pe-ley-igualdad-oportunidades-ley-32535")
        antes = consulta("ver", "11", *igualdad, "--fecha", "2026-07-05").stdout
        despues = consulta("ver", "11", *igualdad, "--fecha", "2026-07-06").stdout

        for texto in (antes, despues):
            self.assertIn("a) El Ministerio de la Mujer", texto)
        self.assertNotIn("b) La Presidencia del Consejo de Ministros", antes)
        self.assertIn("b) La Presidencia del Consejo de Ministros", despues)

    def test_el_parrafo_final_del_inciso_diferido_espera_la_fecha_de_su_ley(self):
        tributario = ("--norma", "pe-codigo-tributario-dl-816")
        texto = "cuya ejecución sólo pueda realizarse de forma presencial"

        self.assertNotIn(texto, consulta("ver", "104", *tributario, "--fecha", "2023-02-28").stdout)
        self.assertIn(texto, consulta("ver", "104", *tributario, "--fecha", "2023-03-01").stdout)

    def test_las_derogaciones_del_codigo_procesal_civil_cierran_sus_articulos(self):
        for articulo, inicio, acto in (
            ("703", "2008-06-29", "decreto-legislativo-1069"),
            ("835", "2025-06-08", "ley-32377"),
        ):
            with self.subTest(articulo=articulo):
                resultado = consulta("ver", articulo, "--norma", "pe-codigo-procesal-civil-dl-768", "--fecha", inicio)

                self.assertIn(f"Derogado desde {inicio} por [{acto}]", resultado.stdout)

    def test_la_ley_judicial_fecha_las_derogaciones_que_la_captura_calla_o_ubica_mal(self):
        judicial = ("--norma", "pe-ley-organica-poder-judicial-tuo-ds-017-93-jus", "--fecha")
        for articulo, inicio, acto in (
            ("69", "2001-10-26", "ley-27539"),
            ("111", "1996-04-12", "ley-26586"),
            ("223", "1994-12-08", "ley-26397"),
            ("254", "1996-04-12", "ley-26586"),
        ):
            with self.subTest(articulo=articulo):
                self.assertIn(f"Derogado desde {inicio} por [{acto}]", consulta("ver", articulo, *judicial, inicio).stdout)

        self.assertIn("Para ser Secretario de Juzgado", consulta("ver", "252", *judicial, "2026-01-01").stdout)

    def test_la_ley_judicial_cambia_solo_la_materia_que_cada_ley_transcribe(self):
        judicial = ("ver", "57", "--norma", "pe-ley-organica-poder-judicial-tuo-ds-017-93-jus", "--fecha")
        original, laboral, alimentos = (consulta(*judicial, dia).stdout for dia in ("1996-09-21", "1996-09-22", "2004-12-29"))

        self.assertIn("2.- De las acciones individuales sobre cese de hostilidad;", original)
        self.assertNotIn("cese de hostilidad", laboral)
        self.assertIn("con la cuantía y los requisitos señalados por el Consejo Ejecutivo", laboral)
        self.assertNotIn("con la cuantía y los requisitos señalados por el Consejo Ejecutivo", alimentos)
        self.assertIn("4. De los procesos referidos al derecho alimentario", alimentos)

    def test_la_sentencia_mencionada_cierra_el_inciso_y_conserva_los_demas(self):
        procesal = ("--norma", "pe-codigo-procesal-civil-dl-768")
        antes = consulta("ver", "648", *procesal, "--fecha", "1997-03-07").stdout
        despues = consulta("ver", "648", *procesal, "--fecha", "1997-03-08").stdout

        self.assertIn("1. Los Bienes del Estado", antes)
        self.assertNotIn("1. Los Bienes del Estado", despues)
        self.assertIn("2. Los bienes constituidos en patrimonio familiar", despues)

    def test_los_parrafos_que_la_captura_no_anota_cambian_con_su_ley(self):
        for articulo, vispera, inicio, antes, despues in (
            ("122", "2001-10-06", "2001-10-07", "salvo los decretos que no requerirán", "salvo los decretos que no requieren cumplir"),
            ("827", "2018-09-04", "2018-09-05", "La solicitud será formulada por:", "La solicitud es formulada por:"),
        ):
            with self.subTest(articulo=articulo):
                procesal = ("ver", articulo, "--norma", "pe-codigo-procesal-civil-dl-768", "--fecha")

                self.assertIn(antes, consulta(*procesal, vispera).stdout)
                self.assertIn(despues, consulta(*procesal, inicio).stdout)

    def test_cada_disposicion_con_rotulo_propio_es_una_unidad_con_su_fecha(self):
        electoral = ("--norma", "pe-ley-organica-elecciones-ley-26859", "--fecha")
        original = consulta("ver", "transitorias-decimoctava", *electoral, "2025-01-15").stdout
        sustituida = consulta("ver", "transitorias-decimoctava", *electoral, "2025-01-16").stdout
        titulo = consulta("ver", "titulo-xvii", *electoral, "2026-05-16").stdout

        self.assertIn("La convocatoria a Elecciones Generales 2026", original)
        self.assertNotIn("porcentaje de libre designación", original)
        self.assertIn("porcentaje de libre designación", sustituida)
        self.assertNotIn("La convocatoria a Elecciones Generales 2026", titulo)

    def test_las_disposiciones_del_jurado_electoral_se_leen_con_sus_fechas(self):
        jurado = ("--norma", "pe-ley-organica-jurado-nacional-elecciones-ley-26486", "--fecha")
        original = consulta("ver", "transitorias-tercera", *jurado, "1995-07-06").stdout
        sustituida = consulta("ver", "transitorias-tercera", *jurado, "1995-07-07").stdout
        unica = consulta("ver", "complementaria-unica", *jurado, "1995-07-06").stdout

        self.assertIn("la Oficina General de Racionalización", original)
        self.assertNotIn("la Oficina General de Racionalización", sustituida)
        self.assertIn("La renovación alternada de los miembros", unica)

    def test_cada_ley_deja_un_solo_literal_de_educacion_electoral(self):
        jurado = ("ver", "5", "--norma", "pe-ley-organica-jurado-nacional-elecciones-ley-26486", "--fecha")

        for dia, vigente, retirado in (
            ("2005-07-20", "no será ejercida durante los procesos", "permanente e ininterrumpida"),
            ("2005-07-21", "permanente e ininterrumpida sin perjuicio", "no será ejercida durante los procesos"),
            ("2011-05-21", "Escuela Electoral y de Gobernabilidad", "permanente e ininterrumpida sin perjuicio"),
        ):
            with self.subTest(dia=dia):
                texto = consulta(*jurado, dia).stdout

                self.assertIn(vigente, texto)
                self.assertNotIn(retirado, texto)
                self.assertEqual(texto.count("Desarrollar programas de educación electoral"), 1)

    def test_una_ley_no_rige_antes_de_publicarse_aunque_nombre_un_dia_anterior(self):
        defensoria = ("ver", "9-A", "--norma", "pe-ley-organica-defensoria-pueblo-ley-26520", "--fecha")
        vigente = consulta(*defensoria, "2015-12-23").stdout

        self.assertIn("incorporado desde 2015-12-23 por ley-30394", consulta(*defensoria, "2015-12-22").stdout)
        self.assertIn("implementa y ejecuta el Mecanismo", vigente)
        self.assertNotIn("INICIACION DE LA INVESTIGACION", vigente)

    def test_la_fe_de_errata_legal_corrige_el_decreto_derogado(self):
        menores = ("ver", "complementarias-primera", "--norma", "pe-codigo-ninos-adolescentes-ley-27337", "--fecha")

        self.assertIn("Nº 044-99-JUS", consulta(*menores, "2001-06-06").stdout)
        self.assertIn("Nº 004-99-JUS", consulta(*menores, "2001-06-07").stdout)

    def test_las_sentencias_electorales_retiran_solo_la_frase_inconstitucional(self):
        for articulo, vispera, inicio, retirada, conservada in (
            ("107", "2022-12-03", "2022-12-04", "violación de la libertad sexual; el impedimento", "violación de la libertad sexual."),
            ("113", "2022-12-03", "2022-12-04", "violación de la libertad sexual; el impedimento", "violación de la libertad sexual."),
            ("191", "2001-04-05", "2001-04-06", "sólo se pueden difundir proyecciones", "En caso de incumplimiento, se sancionará"),
        ):
            with self.subTest(articulo=articulo):
                electoral = ("ver", articulo, "--norma", "pe-ley-organica-elecciones-ley-26859", "--fecha")
                despues = consulta(*electoral, inicio).stdout

                self.assertIn(retirada, consulta(*electoral, vispera).stdout)
                self.assertNotIn(retirada, despues)
                self.assertIn(conservada, despues)

    def test_la_ley_de_la_contraloria_sigue_las_sentencias_y_la_ley_que_reescribe(self):
        contraloria = ("--norma", "pe-ley-organica-contraloria-ley-27785", "--fecha")
        for articulo, fecha, contiene, omite in (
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
        ):
            with self.subTest(articulo=articulo, fecha=fecha):
                resultado = consulta("ver", articulo, *contraloria, fecha)

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(contiene, resultado.stdout)
                self.assertNotIn(omite, resultado.stdout)

    def test_un_parrafo_entre_comillas_no_cierra_el_bloque_que_lo_cita(self):
        for articulo in ("45", "47", "60"):
            with self.subTest(articulo=articulo):
                resultado = consulta("historial", articulo, "--norma", "pe-ley-organica-contraloria-ley-27785")

                self.assertTrue(resultado.stdout.startswith("2011-04-06\tley-29622\t"), resultado.stdout)

    def test_un_encabezado_reescrito_no_fecha_los_articulos_que_siguen(self):
        for articulo in ("50", "52", "55"):
            with self.subTest(articulo=articulo):
                resultado = consulta("historial", articulo, "--norma", "pe-codigo-tributario-dl-816")

                self.assertTrue(resultado.stdout.startswith("2013-06-23\t"), resultado.stdout)

    def test_una_anotacion_sobre_los_dos_ultimos_parrafos_fecha_ambos(self):
        electoral = ("ver", "113", "--norma", "pe-ley-organica-elecciones-ley-26859", "--fecha")
        antes, despues = (consulta(*electoral, dia).stdout for dia in ("2018-01-09", "2018-01-10"))

        for parrafo in ("No pueden ser candidatos a los cargos de Congresista", "Tampoco pueden ser candidatos a los cargos"):
            with self.subTest(parrafo=parrafo):
                self.assertNotIn(parrafo, antes)
                self.assertIn(parrafo, despues)

    def test_un_texto_entre_comillas_dentro_de_otro_no_cierra_el_articulo_citado(self):
        casos = (
            ("105", "pe-codigo-penal-dl-635", "2007-07-23", "4. Prohibición a la sociedad, fundación, asociación, cooperativa"),
            ("6", "pe-ley-cas-dl-1057", "2012-04-07", "d) Un tiempo de refrigerio"),
        )
        for articulo, norma, fecha, inciso in casos:
            with self.subTest(norma=norma):
                resultado = consulta("ver", articulo, "--norma", norma, "--fecha", fecha)

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(inciso, resultado.stdout)

    def test_la_anotacion_dice_de_varias_formas_cuando_empieza_a_regir(self):
        casos = (("3", "2006-05-01"), ("4", "2004-07-15"), ("4", "2017-10-01"), ("1", "2013-06-01"))
        for articulo, fecha in casos:
            with self.subTest(articulo=articulo, fecha=fecha):
                resultado = consulta("historial", articulo, "--norma", "pe-reglamento-comprobantes-pago-rs-007-99-sunat")

                self.assertRegex(resultado.stdout, rf"(?m)^{fecha}\t")

    def test_un_titulo_y_su_encabezado_se_reemplazan_juntos(self):
        articulo = ("ver", "5", "--norma", "pe-reglamento-comprobantes-pago-rs-007-99-sunat", "--fecha")
        antes, despues = (consulta(*articulo, dia).stdout for dia in ("2008-12-31", "2009-01-01"))
        anterior, nuevo = "deberán ser entregados en la oportunidad", "deberán ser emitidos y otorgados en la oportunidad"

        self.assertIn(anterior, antes)
        self.assertNotIn(nuevo, antes)
        self.assertIn(nuevo, despues)
        self.assertNotIn(anterior, despues)

    def test_un_acapite_derogado_antes_de_regir_no_cierra_el_numeral_que_lo_contiene(self):
        articulo = ("ver", "20", "--norma", "pe-reglamento-comprobantes-pago-rs-007-99-sunat", "--fecha", "2015-11-02")
        texto = consulta(*articulo).stdout

        self.assertIn("\n1.4 El traslado de bienes correspondiente a diferentes destinatarios", texto)
        self.assertNotIn("(iii) La representación impresa de la factura electrónica", texto)

    def test_una_exigencia_que_rige_por_territorio_se_avisa(self):
        resultado = consulta("ver", "491", "--norma", "pe-codigo-procesal-civil-dl-768", "--fecha", "2026-12-01")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("decreto-legislativo-1070 rige desde 2008-08-27 solo en los distritos conciliatorios de Lima", resultado.stderr)

    def test_un_aviso_territorial_solo_acompana_a_los_articulos_que_alcanza(self):
        mineros = ("--norma", "pe-reglamento-registro-derechos-mineros-res-052-2004-sunarp", "--fecha", "2026-06-01")
        alcanzado, ajeno = (consulta("ver", articulo, *mineros) for articulo in ("10", "5"))

        self.assertIn("solo en la Oficina Registral de Trujillo", alcanzado.stderr)
        self.assertEqual(ajeno.returncode, 0, ajeno.stderr)
        self.assertNotIn("Trujillo", ajeno.stderr)

    def test_la_nulidad_de_un_reglamento_devuelve_el_texto_anterior(self):
        tercerizacion = ("ver", "5", "--norma", "pe-reglamento-tercerizacion-ds-006-2008-tr", "--fecha")
        original, anulado, repuesto = (consulta(*tercerizacion, dia).stdout for dia in ("2022-02-23", "2026-05-24", "2026-05-25"))

        self.assertIn("núcleo del negocio", anulado)
        self.assertNotIn("núcleo del negocio", repuesto)
        self.assertEqual(repuesto, original)

    def test_una_lista_de_concordancias_no_absorbe_el_parrafo_que_cita_un_inciso(self):
        for norma, articulo, texto in (
            ("pe-codigo-tributario-dl-816", "29", "La SUNAT podrá establecer cronogramas de pagos"),
            ("pe-codigo-procesal-penal-dl-957", "2", "Tratándose de los supuestos previstos en el numeral 6)"),
        ):
            with self.subTest(norma=norma):
                resultado = consulta("ver", articulo, "--norma", norma, "--fecha", "2013-07-01")

                self.assertIn(texto, resultado.stdout)

        electoral = consulta("ver", "192", "--norma", "pe-ley-organica-elecciones-ley-26859", "--fecha", "2026-05-16")

        self.assertIn("A partir de la convocatoria de las elecciones", electoral.stdout)
        self.assertNotIn("0304-2015-JNE", electoral.stdout)

    def test_la_segunda_linea_de_una_concordancia_no_abre_otra_seccion(self):
        norma = ("--norma", "pe-ley-regularizacion-edificaciones-ley-27157", "--fecha", "2026-01-01")

        resultado = consulta("ver", "finales-cuarta", *norma)

        self.assertIn("se aplican en todo lo que no se oponga", resultado.stdout)

    def test_el_articulo_sin_fecha_de_inicio_no_figura_en_el_texto_original(self):
        resultado = consulta("ver", "29-A", "--norma", "pe-codigo-penal-dl-635", "--fecha", "2000-01-01")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("incorporado por ley-29499, sin fecha de vigencia establecida", resultado.stdout)
        self.assertNotIn("se cumplirá de la siguiente forma", resultado.stdout)

    def test_la_incorporacion_condicionada_queda_pendiente(self):
        norma = ("--norma", "pe-codigo-penal-dl-635")
        for articulo in ("271-A", "272-A"):
            with self.subTest(articulo=articulo):
                vigente = consulta("ver", articulo, "--fecha", "2026-12-25", *norma)
                historial = consulta("historial", articulo, *norma)

                self.assertEqual(vigente.returncode, 0, vigente.stderr)
                self.assertEqual(historial.returncode, 0, historial.stderr)
                self.assertIn("Vigencia pendiente de la publicación del reglamento.", vigente.stdout)
                self.assertNotIn("pena privativa", vigente.stdout)
                self.assertIn("vigencia pendiente\tley-32329\thttps://busquedas.elperuano.pe/dispositivo/NL/2398238-3", historial.stdout)

    def test_la_modificacion_condicionada_conserva_el_texto_vigente(self):
        for articulo in ("296-A", "299"):
            with self.subTest(articulo=articulo):
                norma = ("--norma", "pe-codigo-penal-dl-635")
                vigente = consulta("ver", articulo, *norma)
                historial = consulta("historial", articulo, *norma)

                self.assertIn("por reglamentar", vigente.stderr)
                self.assertNotIn("ley-32195", historial.stdout)

        expediente = consulta("expediente", "ley-32195")
        self.assertIn("pe-codigo-penal-dl-635 · 296-A, 299", expediente.stdout)

    def test_la_coma_que_sigue_a_una_aclaracion_editorial_es_de_la_ley(self):
        resultado = consulta("ver", "303", "--norma", "pe-codigo-procesal-penal-dl-957")

        self.assertIn("contracatuela, cuando corresponde, será", resultado.stdout)

    def test_una_aclaracion_editorial_no_une_las_palabras_que_separa(self):
        reglamento = ("--norma", "pe-reglamento-seguridad-salud-trabajo-ds-005-2012-tr")
        resultado = consulta("buscar", "actos condiciones subestándares", *reglamento)

        self.assertIn("Causas Inmediatas", resultado.stdout)

    def test_la_consulta_dice_si_el_codigo_procesal_penal_regia_en_el_distrito(self):
        procesal = ("--norma", "pe-codigo-procesal-penal-dl-957")
        for articulo, fecha, distrito, aviso in (
            ("230", "2017-06-30", "Callao", "todavía no regía en Callao"),
            ("230", "2017-06-30", "Callao", "delitos de los artículos 382 a 401 del Código Penal desde 2011-04-01"),
            ("230", "2017-07-01", "Callao", "rige en Callao desde 2017-07-01"),
            ("268", "2013-08-20", "Lima Centro", "en todo el país desde 2013-08-20"),
            ("268", "2013-08-19", "Lima Centro", "todavía no regía en Lima"),
            ("344", "2010-09-15", "Lima", "en los procesos del artículo 2 del Decreto Legislativo 1097"),
        ):
            with self.subTest(articulo=articulo, fecha=fecha, aviso=aviso):
                resultado = consulta("ver", articulo, *procesal, "--fecha", fecha, "--distrito", distrito)

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(aviso, resultado.stderr)

        sin_distrito = consulta("ver", "230", *procesal, "--fecha", "2017-06-30")
        self.assertIn("29 de 34 distritos judiciales", sin_distrito.stderr)

    def test_el_codigo_de_adolescentes_se_aplica_por_partes(self):
        adolescentes = ("--norma", "pe-codigo-responsabilidad-penal-adolescentes-dl-1348", "--fecha", "2026-12-26")
        for articulo, aviso in (
            ("60", "todavía no regía en Lima Norte. Rige allí desde 2027-06-01"),
            ("160", "en todo el país desde 2018-03-25"),
            ("181", "en todo el país desde 2026-12-16"),
        ):
            with self.subTest(articulo=articulo):
                resultado = consulta("ver", articulo, *adolescentes, "--distrito", "Lima Norte")

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(aviso, resultado.stderr)

        pendiente = consulta("ver", "175-A", *adolescentes)
        self.assertNotIn("175-A.1", pendiente.stdout)

    def test_el_articulo_ultractivo_conserva_su_texto_hasta_la_fecha_del_distrito(self):
        ninos = ("--norma", "pe-codigo-ninos-adolescentes-ley-27337")
        for articulo, fecha, distrito, aviso, texto in (
            ("200", "2026-12-26", "Lima Norte", "Se aplica en Lima Norte hasta 2027-06-01", "sólo podrá ser detenido"),
            ("200", "2027-06-01", "Lima Norte", "Ya no se aplica en Lima Norte desde 2027-06-01", "sólo podrá ser detenido"),
            ("200", "2026-12-26", None, "se aplica en 34 de 34 distritos", "sólo podrá ser detenido"),
            ("200", "2033-01-01", None, "", "Derogado desde 2018-03-25"),
            ("229", "2026-12-26", None, "", "Derogado desde 2018-03-25"),
            ("194", "2026-12-26", None, "", "Derogado desde 2015-09-24"),
        ):
            with self.subTest(articulo=articulo, fecha=fecha, distrito=distrito):
                lugar = ("--distrito", distrito) if distrito else ()
                resultado = consulta("ver", articulo, *ninos, "--fecha", fecha, *lugar)

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(aviso, resultado.stderr)
                self.assertIn(texto, resultado.stdout)

    def test_un_articulo_suspendido_lo_avisa_solo_mientras_dura_la_suspension(self):
        judicial = "pe-ley-organica-poder-judicial-tuo-ds-017-93-jus"
        fiscal = "pe-ley-organica-ministerio-publico-dl-52"
        coactiva = "pe-tuo-ley-ejecucion-coactiva-ds-018-2008-jus"
        for norma, articulo, fecha, aviso in (
            (judicial, "72", "1999-01-01", "Artículo en suspenso desde 1998-12-06 por ley-27009"),
            (judicial, "72", "2001-01-01", None),
            (fiscal, "30", "1997-01-01", "Segundo párrafo en suspenso desde 1996-06-20 por ley-26623"),
            (coactiva, "3", "2026-12-28", "Tercer párrafo en suspenso desde 2008-12-07 por decreto-supremo-018-2008-jus"),
        ):
            with self.subTest(norma=norma, articulo=articulo, fecha=fecha):
                resultado = consulta("ver", articulo, "--norma", norma, "--fecha", fecha)

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                if aviso:
                    self.assertIn(aviso, resultado.stderr)
                else:
                    self.assertNotIn("en suspenso", resultado.stderr)

    def test_un_texto_sin_publicacion_hallada_lo_avisa_solo_en_las_fechas_en_que_rige(self):
        presupuesto = "pe-ley-financiamiento-presupuesto-1982-ley-23337"
        aviso = "no se halló la publicación de decreto-supremo-008-85-ef"
        for fecha, avisa in (("1983-01-01", False), ("1986-01-01", True)):
            with self.subTest(fecha=fecha):
                resultado = consulta("ver", "3", "--norma", presupuesto, "--fecha", fecha)

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual(aviso in resultado.stderr, avisa)

    def test_un_articulo_temporal_avisa_que_vencio_hasta_que_otra_ley_lo_prorroga(self):
        for fecha, vencido in (("2010-12-31", False), ("2011-01-01", True), ("2011-06-20", False), ("2015-06-24", True)):
            with self.subTest(fecha=fecha):
                resultado = consulta("ver", "8-A", "--norma", "pe-ley-gratificaciones-ley-27735", "--fecha", fecha)

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual("Artículo sin vigencia desde" in resultado.stderr, vencido)

    def test_dos_articulos_con_el_mismo_numero_se_leen_por_separado(self):
        descansos = ("--norma", "pe-ley-descansos-remunerados-dl-713")

        self.assertIn("días feriados", consulta("ver", "5-repetido", *descansos).stdout)
        self.assertNotIn("días feriados", consulta("ver", "5", *descansos).stdout)

    def test_un_articulo_con_la_letra_pegada_al_numero_es_una_unidad(self):
        inspeccion = ("--norma", "pe-reglamento-inspeccion-trabajo-ds-019-2006-tr")

        self.assertIn("ámbito de aplicación de la sanción", consulta("ver", "46-A", *inspeccion).stdout)
        self.assertNotIn("ámbito de aplicación de la sanción", consulta("ver", "46", *inspeccion).stdout)

    def test_una_disposicion_final_sin_numero_es_una_unidad(self):
        resultado = consulta("ver", "final", "--norma", "pe-reglamento-jornada-trabajo-ds-008-2002-tr")

        self.assertIn("entrará en vigencia a partir del día siguiente", resultado.stdout)

    def test_una_disposicion_con_letra_no_reemplaza_a_la_del_mismo_ordinal(self):
        hostigamiento = ("--norma", "pe-ley-hostigamiento-sexual-27942")

        primera = consulta("ver", "finales-y-complementarias-primera", *hostigamiento)
        incorporada = consulta("historial", "finales-y-complementarias-primera-a", *hostigamiento)

        self.assertIn("se investigan y sancionan conforme a la ley sobre la materia", primera.stdout)
        self.assertIn("2009-11-09\tley-29430", incorporada.stdout)

    def test_un_titulo_de_disposiciones_en_minusculas_abre_su_seccion(self):
        inspeccion = ("--norma", "pe-reglamento-inspeccion-trabajo-ds-020-2001-tr")
        seccion_de_un_titulo = "complementarias-transitorias-derogatorias-y-finales-primera"

        ultimo_articulo = consulta("ver", "80", *inspeccion)
        disposicion = consulta("ver", "finales-segunda", *inspeccion)
        en_un_titulo = consulta("ver", seccion_de_un_titulo, "--norma", "pe-reglamento-ley-fomento-empleo-ds-001-96-tr")

        self.assertNotIn("Beneficio transitorio", ultimo_articulo.stdout)
        self.assertIn("entra en vigencia el 1 de julio de 2001", disposicion.stdout)
        self.assertIn("Artículo 2122 del Código Civil", en_un_titulo.stdout)

    def test_la_derogacion_de_un_capitulo_cierra_todos_sus_articulos(self):
        carrera = ("--norma", "pe-reglamento-carrera-administrativa-ds-005-90-pcm")

        for articulo in ("67", "73"):
            antes = consulta("ver", articulo, *carrera, "--fecha", "2010-01-17")
            despues = consulta("ver", articulo, *carrera, "--fecha", "2010-01-18")

            self.assertIn("capacitación", antes.stdout)
            self.assertIn("Derogado desde 2010-01-18", despues.stdout)

    def test_la_derogacion_anotada_bajo_el_titulo_del_capitulo_cierra_sus_articulos(self):
        conciliacion = ("--norma", "pe-ley-conciliacion-ley-26872")

        for articulo in ("31", "32"):
            antes = consulta("ver", articulo, *conciliacion, "--fecha", "2008-08-26")
            despues = consulta("ver", articulo, *conciliacion, "--fecha", "2008-08-27")

            self.assertIn("Junta Nacional", antes.stdout)
            self.assertIn("Derogado desde 2008-08-27", despues.stdout)

    def test_la_derogacion_del_solo_titulo_de_un_capitulo_conserva_sus_articulos(self):
        articulo = consulta("ver", "129", "--norma", "pe-codigo-penal-dl-635", "--fecha", "2000-01-01")

        self.assertIn("Formas agravadas", articulo.stdout)
        self.assertNotIn("Derogado", articulo.stdout)

    def test_la_derogacion_de_la_norma_que_incorporo_un_texto_lo_retira(self):
        disposicion = ("ver", "complementaria-final-unica", "--norma", "pe-reglamento-cts-ds-004-97-tr")
        articulo = ("ver", "139", "--norma", "pe-reglamento-carrera-administrativa-ds-005-90-pcm")

        self.assertIn("depósitos semestrales", consulta(*disposicion, "--fecha", "2014-06-13").stdout)
        self.assertIn("Derogado desde 2014-06-14", consulta(*disposicion).stdout)
        self.assertIn("patrocinio", consulta(*articulo, "--fecha", "1999-06-16").stdout)
        self.assertNotIn("patrocinio", consulta(*articulo, "--fecha", "1999-06-17").stdout)

    def test_un_parrafo_diferido_aparece_solo_desde_su_fecha(self):
        parrafo = "De conformidad con lo dispuesto por el artículo 90"
        elecciones = ("--norma", "pe-ley-organica-elecciones-ley-26859")

        antes = consulta("ver", "21", *elecciones, "--fecha", "2026-08-01")
        self.assertIn("El Senado está compuesto", antes.stdout)
        self.assertNotIn(parrafo, antes.stdout)
        self.assertIn("ley-32245 se publicó antes de esta fecha y rige desde 2026-08-02", antes.stderr)

        despues = consulta("ver", "21", *elecciones, "--fecha", "2026-08-02")
        self.assertIn("El Senado está compuesto", despues.stdout)
        self.assertIn(parrafo, despues.stdout)

    def test_un_distrito_desconocido_o_una_norma_sin_calendario_es_un_error(self):
        for norma, distrito, motivo in (
            ("pe-codigo-procesal-penal-dl-957", "Narnia", "distrito judicial desconocido"),
            ("pe-codigo-penal-dl-635", "Lima", "no tiene un calendario"),
        ):
            with self.subTest(norma=norma):
                resultado = consulta("ver", "1", "--norma", norma, "--distrito", distrito)

                self.assertEqual(resultado.returncode, 1)
                self.assertIn(motivo, resultado.stderr)

    def test_una_sentencia_retira_solo_las_palabras_inconstitucionales(self):
        for norma, articulo, fecha, contiene, omite in (
            ("pe-codigo-penal-dl-635", "20", "2026-01-23", "con excepción de los adolescentes", "2. El menor de dieciocho años.\n"),
            ("pe-codigo-penal-dl-635", "20", "2026-01-24", "2. El menor de dieciocho años.\n", "adolescentes"),
            ("pe-codigo-penal-dl-635", "22", "2026-01-23", "entre dieciséis y menos de veintiún", "cuando el agente tenga menos"),
            ("pe-codigo-penal-dl-635", "22", "2026-01-24", "cuando el agente tenga menos de veintiún", "entre dieciséis"),
            ("pe-codigo-responsabilidad-penal-adolescentes-dl-1348", "TP-I", "2026-01-24", "características personales.\n", "responsabilidad penal ordinaria"),
            ("pe-codigo-ninos-adolescentes-ley-27337", "75", "2022-12-03", "Decreto Ley 25475", "183-B del Código Penal.\n"),
            ("pe-codigo-ninos-adolescentes-ley-27337", "75", "2022-12-04", "182-A, 183, 183-A y 183-B del Código Penal.\n", "Decreto Ley 25475"),
            ("pe-codigo-civil-dl-295", "337", "1996-01-01", "La sevicia, la injuria grave y", "La injuria grave son"),
            ("pe-codigo-civil-dl-295", "337", "2000-01-01", "La injuria grave son apreciadas", "La sevicia, la injuria"),
        ):
            with self.subTest(articulo=articulo, fecha=fecha):
                resultado = consulta("ver", articulo, "--norma", norma, "--fecha", fecha)

                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(contiene, resultado.stdout)
                self.assertNotIn(omite, resultado.stdout)

    def test_la_sustitucion_parcial_deja_despues_lo_que_no_cambia(self):
        resultado = consulta("ver", "20", "--norma", "pe-codigo-penal-dl-635", "--fecha", "2026-12-25")

        sustituido = resultado.stdout.index("b) Necesidad racional del medio")
        conservado = resultado.stdout.index("c) Falta de provocación suficiente")
        siguiente = resultado.stdout.index("4. El que, ante un peligro actual")
        self.assertLess(sustituido, conservado)
        self.assertLess(conservado, siguiente)

    def test_el_subliteral_cambia_sin_tocar_a_sus_vecinos(self):
        norma = ("--norma", "pe-ley-modernizacion-seguridad-social-salud-ley-26790")
        portuarios = "a.4) Los trabajadores portuarios"
        antes = consulta("ver", "12", *norma, "--fecha", "2002-11-16")
        incorporado = consulta("ver", "12", *norma, "--fecha", "2002-11-17")
        sustituido = consulta("ver", "12", *norma, "--fecha", "2006-11-18")

        self.assertNotIn(portuarios, antes.stdout)
        self.assertIn(portuarios, incorporado.stdout)
        self.assertIn("remuneraciones de los últimos 4 meses", incorporado.stdout)
        self.assertIn("remuneraciones de los últimos 12 meses", sustituido.stdout)
        self.assertNotIn("remuneraciones de los últimos 4 meses", sustituido.stdout)
        for vecino in ("a) Subsidios por incapacidad temporal\n", "a.1) Tienen derecho", "a.3) El derecho", portuarios):
            with self.subTest(vecino=vecino):
                self.assertIn(vecino, sustituido.stdout)

    def test_dos_anotaciones_identicas_cambian_cada_una_su_parrafo(self):
        norma = ("--norma", "pe-regimen-pensiones-servicios-civiles-dl-20530")
        antes = consulta("ver", "32", *norma, "--fecha", "2005-06-12")
        despues = consulta("ver", "32", *norma, "--fecha", "2005-06-13")

        self.assertEqual(antes.stdout.count("de viudez"), 2, antes.stdout)
        self.assertEqual(despues.returncode, 0, despues.stderr)
        self.assertIn("La pensión se otorga de acuerdo a las normas siguientes", despues.stdout)
        self.assertNotIn("de viudez", despues.stdout)

    def test_el_fallo_que_imprime_el_texto_restante_sustituye_el_articulo(self):
        norma = ("--norma", "pe-codigo-penal-militar-policial-dleg-1094")
        antes = consulta("ver", "68", *norma, "--fecha", "2015-08-22")
        despues = consulta("ver", "68", *norma, "--fecha", "2015-08-23")

        self.assertIn("delitos de rebelión, sedición o motín", antes.stdout)
        self.assertIn("delitos de sedición o motín", despues.stdout)
        self.assertNotIn("rebelión", despues.stdout)

    def test_el_fallo_que_sustituye_un_parrafo_deja_el_texto_que_su_anotacion_imprime(self):
        tercera = ("complementarias-finales-tercera", "--norma", "pe-ley-pensiones-personal-militar-policial-dleg-1133")
        antes = consulta("ver", *tercera, "--fecha", "2019-05-17").stdout
        despues = consulta("ver", *tercera, "--fecha", "2019-05-18").stdout

        self.assertIn("Mayor | Capitán de Corbeta | Mayor | Mayor | 30%", antes)
        self.assertNotIn("Capitán de Corbeta", despues)
        self.assertIn("además del ingreso por el trabajo desempeñado, su pensión.", despues)

    def test_el_parrafo_que_un_fallo_anulo_se_reescribe_cuando_rige_la_ley_posterior(self):
        cuarto = ("4", "--norma", "pe-ley-fuero-militar-policial-ley-29182")
        conflictos = "Los conflictos de competencia entre el Fuero Militar Policial y el Poder Judicial"
        contiendas = "Las contiendas de competencia entre el Fuero Militar Policial y el Poder Judicial"

        for fecha, conflicto, contienda in (("2009-12-25", True, False), ("2009-12-26", False, False), ("2011-01-01", False, True)):
            with self.subTest(fecha=fecha):
                texto = consulta("ver", *cuarto, "--fecha", fecha).stdout

                self.assertEqual((conflictos in texto, contiendas in texto), (conflicto, contienda))

    def test_la_anotacion_pegada_al_texto_se_separa_y_deroga_la_disposicion(self):
        segunda = ("transitorias-segunda", "--norma", "pe-ley-servicio-diplomatico-ley-28091")
        antes = consulta("ver", *segunda, "--fecha", "2009-01-20").stdout
        historial = consulta("historial", *segunda).stdout

        self.assertIn("a partir del quinto proceso anual de ascensos", antes)
        self.assertNotIn("(*)", antes)
        self.assertRegex(historial, r"2009-01-21\tley-29318\t.*derogado")

    def test_el_articulo_unico_pasa_a_ser_el_articulo_1(self):
        norma = ("--norma", "pe-ley-atencion-preferente-ley-27408")
        original = consulta("ver", "unico", *norma, "--fecha", "2006-03-11")
        prematuro = consulta("ver", "1", *norma, "--fecha", "2006-03-11")
        renumerado = consulta("ver", "1", *norma, "--fecha", "2006-03-12")
        cerrado = consulta("ver", "unico", *norma, "--fecha", "2006-03-12")

        self.assertIn("Dispóngase que en los lugares de atención", original.stdout)
        self.assertNotIn("lugares de atención", prematuro.stdout)
        self.assertIn("Dispónese que en los lugares de atención", renumerado.stdout)
        self.assertNotIn("lugares de atención", cerrado.stdout)

    def test_el_numeral_que_la_captura_omite_se_recupera_de_la_publicacion(self):
        resultado = consulta("ver", "129-F", "--norma", "pe-codigo-penal-dl-635", "--fecha", "2026-12-25")

        self.assertIn("5. La víctima tenga discapacidad, sea adulta mayor", resultado.stdout)

    def test_la_reubicacion_conserva_el_texto_bajo_el_numero_anterior(self):
        norma = ("--norma", "pe-codigo-penal-dl-635")
        anterior = consulta("ver", "153-A", "--fecha", "2021-03-30", *norma)
        prematuro = consulta("ver", "129-B", "--fecha", "2021-03-30", *norma)
        reubicado = consulta("ver", "129-B", "--fecha", "2021-03-31", *norma)

        self.assertEqual(anterior.returncode, 0, anterior.stderr)
        self.assertIn("6. El hecho es cometido por dos o más personas.", anterior.stdout)
        self.assertNotIn("estado de gestación", anterior.stdout)
        self.assertNotIn("El hecho es cometido", prematuro.stdout)
        self.assertEqual(reubicado.returncode, 0, reubicado.stderr)
        self.assertIn("6. El hecho es cometido por dos o más personas.", reubicado.stdout)
        self.assertIn("7. La víctima se encuentra en estado de gestación.", reubicado.stdout)

    def test_el_numero_reutilizado_conserva_el_periodo_derogado(self):
        norma = ("--norma", "pe-codigo-penal-dl-635")
        original = consulta("ver", "323", "--fecha", "1992-05-06", *norma)
        derogado = consulta("ver", "323", "--fecha", "1992-05-07", *norma)
        incorporado = consulta("ver", "323", "--fecha", "2000-05-30", *norma)

        for resultado in (original, derogado, incorporado):
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("tengan por resultado su desaparición", original.stdout)
        self.assertIn("Derogado desde 1992-05-07", derogado.stdout)
        self.assertIn("por su diferencia racial", incorporado.stdout)

    def test_una_derogacion_doble_restituye_el_articulo_404_y_cierra_el_296_a(self):
        norma = ("--norma", "pe-codigo-penal-dl-635")
        for articulo, fecha, texto in (
            ("296-A", "1991-12-12", "ni mayor de diez años"),
            ("296-A", "1992-02-11", "Derogado desde 1992-02-11 por [ley-25399]"),
            ("296-A", "1992-04-12", "ni mayor de dieciocho años"),
            ("404", "1992-02-10", "ni mayor de quince años"),
            ("404", "1992-02-11", "ni mayor de cuatro años"),
            ("404", "1992-04-12", "ni mayor de seis años"),
        ):
            with self.subTest(articulo=articulo, fecha=fecha):
                resultado = consulta("ver", articulo, *norma, "--fecha", fecha)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(texto, resultado.stdout)

    def test_los_articulos_siguen_la_vigencia_del_capitulo_incorporado(self):
        norma = ("--norma", "pe-codigo-penal-dl-635")
        for articulo in ("437-A", "437-B", "437-C"):
            with self.subTest(articulo=articulo):
                resultado = consulta("historial", articulo, *norma)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertTrue(resultado.stdout.startswith("2026-05-17\tley-32595\t"), resultado.stdout)

    def test_la_vacatio_de_la_ley_29263_solo_alcanza_cuatro_articulos(self):
        norma = ("--norma", "pe-codigo-penal-dl-635")
        for articulo, fecha in (("309", "2008-10-03"), ("310", "2009-01-01"),
                                ("310-A", "2009-01-01"), ("310-B", "2009-01-01"), ("310-C", "2009-01-01")):
            with self.subTest(articulo=articulo):
                resultado = consulta("historial", articulo, *norma)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn(f"{fecha}\tley-29263\t", resultado.stdout)

        diferencia = consulta("diferencia", "310", "2008-12-31", "2009-01-01", *norma)
        self.assertEqual(diferencia.returncode, 0, diferencia.stderr)
        self.assertIn("+*Delitos contra los bosques", diferencia.stdout)

    def test_diferencia_entre_dos_fechas(self):
        resultado = consulta("diferencia", "89", "2024-12-11", "2024-12-12")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("-El Estado respeta la identidad cultural de las Comunidades Campesinas y Nativas.", resultado.stdout)
        self.assertIn("+El Estado respeta la identidad cultural de las Comunidades Campesinas, Nativas y del Pueblo Afroperuano.", resultado.stdout)


class AnexosTest(unittest.TestCase):
    def test_una_lista_del_anexo_tiene_sus_propias_versiones(self):
        norma = ("--norma", "pe-reglamento-estupefacientes-psicotropicos-ds-023-2001-sa")

        historial = consulta("historial", "anexo-2-lista-i-a", *norma)
        antes = consulta("ver", "anexo-2-lista-i-a", *norma, "--fecha", "2019-02-23")
        despues = consulta("ver", "anexo-2-lista-i-a", *norma, "--fecha", "2019-02-24")

        self.assertEqual(historial.returncode, 0, historial.stderr)
        self.assertIn("2019-02-24\tdecreto-supremo-005-2019-sa\t", historial.stdout)
        self.assertIn("Cannabis, resinas y aceites esenciales", antes.stdout)
        self.assertEqual(despues.returncode, 0, despues.stderr)
        self.assertNotIn("Cannabis", despues.stdout)

    def test_una_definicion_con_sangria_se_lee_en_un_solo_parrafo(self):
        glosario = consulta("ver", "anexo", "--norma", "pe-ley-general-sistema-financiero-seguros-ley-26702", "--fecha", "2008-11-30")

        self.assertEqual(glosario.returncode, 0, glosario.stderr)
        self.assertIn(
            "* Intermediación Financiera : La actividad habitual consistente en la captación de fondos, bajo cualquier modalidad, "
            "y su colocación en forma de créditos o inversiones.\n",
            glosario.stdout,
        )

    def test_una_tabla_de_siglas_se_lee_fila_por_fila(self):
        siglas = consulta("ver", "3", "--norma", "pe-reglamento-ley-reforma-magisterial-ds-004-2013-ed")

        self.assertEqual(siglas.returncode, 0, siglas.stderr)
        self.assertIn("\n\nb) COPALE: Consejo Participativo Local de Educación\n\nc) COPARE:", siglas.stdout)
        self.assertIn(
            "\n\nm) SINEACE: Sistema Nacional de Evaluación, Acreditación y Certificación de la Calidad Educativa\n", siglas.stdout,
        )

    def test_una_escala_de_tasas_se_lee_del_impreso_fila_por_fila(self):
        escala = consulta("ver", "anexo", "--norma", "pe-ley-impuesto-especial-mineria-ley-29789")

        self.assertEqual(escala.returncode, 0, escala.stderr)
        self.assertIn("\n\n1 | [ 0 | 10% [ | 2.00%\n\n2 | [ 10% | 15% [ | 2.40%\n", escala.stdout)

    def test_un_glosario_en_dos_columnas_une_el_termino_partido(self):
        definiciones = consulta("ver", "1", "--norma", "pe-ley-nuevo-regimen-unico-simplificado-dleg-937")

        self.assertEqual(definiciones.returncode, 0, definiciones.stderr)
        self.assertIn(
            "\n\ne. Ley del Impuesto General a las Ventas (IGV) e Impuesto Selectivo al Consumo (ISC) : Al Texto Único Ordenado",
            definiciones.stdout,
        )
        self.assertIn("\n\nf. Régimen General : A las normas", definiciones.stdout)


class PartesDeLaCapturaTest(ConCopia):
    ADUANAS = "pe-ley-general-aduanas-dleg-1053"

    def test_una_seccion_sustituida_conserva_el_articulo_que_dejo_fuera(self):
        historial = consulta("historial", "111", "--norma", self.ADUANAS)

        self.assertEqual(historial.returncode, 0, historial.stderr)
        self.assertRegex(historial.stdout, r"2016-06-23\tdecreto-legislativo-1235\t\S+\tderogado\n")

    def test_una_correccion_fuera_de_las_partes_leidas_se_rechaza(self):
        archivo = f"catalogo/normas/{self.ADUANAS}/correcciones.json"
        correcciones = self.leer(archivo)
        self.escribir(archivo, [*correcciones, {**correcciones[0], "linea": "H967619:1"}])

        resultado = consulta("ver", "1", "--norma", self.ADUANAS, raiz=self.copia)

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("fuera del texto que lee la ficha: ['H967619:1']", resultado.stderr)


class ComienzosTest(unittest.TestCase):
    ADUANAS = ("--norma", "pe-ley-general-aduanas-dleg-1053")

    def test_un_articulo_rige_antes_que_su_ley_sin_el_inciso_que_espera(self):
        antes = consulta("ver", "31", *self.ADUANAS, "--fecha", "2008-07-10")
        despues = consulta("ver", "31", *self.ADUANAS, "--fecha", "2009-03-17")

        self.assertEqual(antes.returncode, 0, antes.stderr)
        self.assertIn("\nc) Contar con", antes.stdout)
        self.assertNotIn("\nd) Estar localizado", antes.stdout)
        self.assertIn("\nd) Estar localizado", despues.stdout)

    def test_un_articulo_con_un_solo_parrafo_vigente_no_se_muestra_antes(self):
        adelantado = consulta("ver", "150", *self.ADUANAS, "--fecha", "2008-09-01")
        previo = consulta("ver", "150", *self.ADUANAS, "--fecha", "2008-07-10")

        self.assertEqual(adelantado.returncode, 0, adelantado.stderr)
        self.assertIn("\na) En la importación para el consumo, bajo despacho anticipado", adelantado.stdout)
        self.assertNotIn("\nb) ", adelantado.stdout)
        self.assertNotEqual(previo.returncode, 0)
        self.assertIn("fecha anterior a la cobertura del artículo 150", previo.stderr)

    def test_un_articulo_reincorporado_toma_la_fecha_de_su_ley(self):
        historial = consulta("historial", "8", "--norma", "pe-ley-zona-franca-tacna-ley-27688")

        self.assertEqual(historial.returncode, 0, historial.stderr)
        self.assertIn("2005-07-06\tley-28569\t", historial.stdout)
        self.assertIn("2005-08-17\tley-28599\t", historial.stdout)

    def test_la_aclaracion_de_una_sentencia_es_un_acto_aparte_con_los_efectos_de_esta(self):
        historial = consulta("historial", "64", "--norma", "pe-ley-organica-ministerio-publico-dl-52")

        self.assertEqual(historial.returncode, 0, historial.stderr)
        self.assertIn("2005-10-31\texpediente-0023-2003-ai-tc-aclaracion\t", historial.stdout)


class RotulosTest(unittest.TestCase):
    def test_un_titulo_preliminar_nombra_sus_normas_sin_dos_puntos(self):
        norma = consulta("ver", "TP-I", "--norma", "pe-ley-organica-recursos-geotermicos-ley-26848")

        self.assertEqual(norma.returncode, 0, norma.stderr)
        self.assertIn("La presente Ley Orgánica norma lo relativo al aprovechamiento de los recursos geotérmicos", norma.stdout)

    def test_un_capitulo_con_ordinal_en_letras_no_titula_el_articulo_que_sigue(self):
        articulo = consulta("ver", "1", "--norma", "pe-ley-generacion-electrica-ley-28832")
        capitulo = consulta("ver", "capitulo-segundo", "--norma", "pe-ley-generacion-electrica-ley-28832")

        self.assertIn("\n*Definiciones*\n", articulo.stdout)
        self.assertNotIn("Disposiciones Generales", articulo.stdout)
        self.assertIn("Contratos, Licitaciones e incentivos", capitulo.stdout)

    def test_un_titulo_con_ordinal_de_dos_palabras_abre_su_nivel(self):
        titulo = consulta("ver", "libro-segundo-seccion-iv-titulo-decimo-cuarto", "--norma", "pe-codigo-justicia-militar-dl-23214")

        self.assertEqual(titulo.returncode, 0, titulo.stderr)
        self.assertIn("DE LA EXTRADICION", titulo.stdout)

    def test_las_disposiciones_sin_ordinal_forman_una_unidad(self):
        finales = consulta("ver", "finales", "--norma", "pe-ley-reeleccion-presidencial-ley-26430")

        self.assertEqual(finales.returncode, 0, finales.stderr)
        self.assertIn("# Disposiciones finales\n", finales.stdout)
        self.assertIn("\n1. Los recursos personales y materiales", finales.stdout)
        self.assertIn("\n6. Ningún candidato", finales.stdout)

    def test_el_rotulo_de_una_disposicion_modificatoria_abre_su_unidad(self):
        primera = consulta("ver", "complementarias-modificatorias-primera", "--norma", "pe-ley-ministerio-ambiente-dleg-1013")

        self.assertEqual(primera.returncode, 0, primera.stderr)
        self.assertIn("Modifícase el artículo 2, párrafo segundo, del Decreto Ley Nº 26154", primera.stdout)

    def test_el_nombre_del_subcapitulo_no_es_la_sumilla_del_articulo_que_sigue(self):
        articulo = consulta("ver", "14", "--norma", "pe-ley-estibadores-transportistas-manuales-ley-29088")

        self.assertEqual(articulo.returncode, 0, articulo.stderr)
        self.assertIn("\n*De las ayudas mecánicas y condiciones similares*\n", articulo.stdout)
        self.assertNotIn("Subcapítulo", articulo.stdout)

    def test_un_rotulo_declarado_no_es_la_sumilla_del_articulo_que_sigue(self):
        articulo = consulta("ver", "199", "--norma", "pe-codigo-penal-militar-policial-dleg-1094")

        self.assertEqual(articulo.returncode, 0, articulo.stderr)
        self.assertIn("\n*Derechos del Imputado*\n", articulo.stdout)


class OpcionesTest(unittest.TestCase):
    def test_rechaza_las_opciones_que_no_tendrian_efecto(self):
        codigo = ("--norma", "pe-codigo-penal-dl-635", "--edicion", "2026-05")
        for argumentos in [
            ("ver", "1", *codigo),
            ("buscar", "pena", *codigo),
            ("ingerir", CAPTURA, f"fuentes/spij/{CAPTURA}.txt", "--revisado"),
        ]:
            with self.subTest(argumentos[0]):
                self.assertNotEqual(consulta(*argumentos).returncode, 0)


class ContrasteTest(ConCopia):
    DECISIONES = "catalogo/normas/pe-codigo-penal-dl-635/contraste.json"
    PODER_JUDICIAL = "pe-ley-organica-poder-judicial-tuo-ds-017-93-jus"

    def test_un_codigo_verificado_no_admite_diferencias_por_decidir(self):
        decisiones = self.leer(self.DECISIONES)
        for lado, omitida in (("párrafo", decisiones[0]), ("referencia", decisiones[-1])):
            with self.subTest(lado=lado):
                self.escribir(self.DECISIONES, [decision for decision in decisiones if decision != omitida])
                consulta("construir", raiz=self.copia)

                resultado = consulta("check", raiz=self.copia)

                self.assertNotEqual(resultado.returncode, 0)
                self.assertIn("conserva diferencias por decidir", resultado.stderr)

    def test_la_decision_de_un_parrafo_entero_gana_sobre_los_que_empiezan_igual(self):
        breve, largo = "El monto del impuesto", "El monto del impuesto se paga cada mes"
        decisiones = [
            {"unidad": "24", "empieza": texto, "clase": "errata sin publicación", "detalle": texto} for texto in (breve, largo)
        ]

        halladas = contraste.decidir("pe-codigo-penal-dl-635", [("24", breve), ("24", largo)], decisiones)

        self.assertEqual([decision["detalle"] for decision in halladas], [breve, largo])

    def test_lo_que_falta_en_el_corpus_aparece_desde_la_referencia(self):
        correcciones = "catalogo/normas/pe-codigo-penal-dl-635/correcciones.json"
        self.escribir(correcciones, [
            correccion for correccion in self.leer(correcciones) if "5. La víctima tenga discapacidad" not in correccion["leer"]
        ])

        consulta("construir", raiz=self.copia)

        cola = (self.copia / "revision/pe-codigo-penal-dl-635-contraste.tsv").read_text(encoding="utf-8")
        self.assertIn("referencia\tpor decidir\t\t5 la victima tenga discapacidad sea adulta mayor", cola)

    def test_el_texto_que_dio_una_reforma_se_coteja_con_su_publicacion(self):
        clave = "pe-codigo-penal-militar-policial-dleg-1094"
        archivo = f"catalogo/normas/{clave}/ficha.json"
        ficha = self.leer(archivo)
        ficha["contraste"]["publicaciones"].remove("elperuano-ley-32735")
        self.escribir(archivo, ficha)

        consulta("construir", raiz=self.copia)

        cola = (self.copia / f"revision/{clave}-contraste.tsv").read_text(encoding="utf-8")
        self.assertIn("65\tpor decidir\t\tSi el militar o el policía colabora con cualquier grupo armado", cola)
        self.assertNotIn("62\tpor decidir", cola)

    def test_la_forma_de_imprimir_un_numero_no_es_una_diferencia(self):
        publicacion = self.copia / "fuentes/elperuano/ley-29325.txt"
        impresa = publicacion.read_text(encoding="utf-8")
        a_maquina = re.sub(r"(?<=\d)º", "o", impresa).replace("Nº ", "No. ")
        publicacion.write_text(a_maquina, encoding="utf-8")
        ficha = "fuentes/elperuano/ley-29325.json"
        self.escribir(ficha, self.leer(ficha) | {"sha256": hashlib.sha256(a_maquina.encode()).hexdigest()})

        consulta("construir", raiz=self.copia)

        self.assertNotEqual(a_maquina, impresa)
        cola = (self.copia / "revision/pe-ley-fiscalizacion-ambiental-ley-29325-contraste.tsv").read_text(encoding="utf-8")
        self.assertNotIn("por decidir", cola)

    def test_una_derogacion_anunciada_en_otra_numeracion_queda_por_revisar(self):
        correcciones = f"catalogo/normas/{self.PODER_JUDICIAL}/correcciones.json"
        self.escribir(correcciones, [c for c in self.leer(correcciones) if c["linea"] != "H759647:3692"])

        consulta("construir", raiz=self.copia)

        cola = (self.copia / f"revision/{self.PODER_JUDICIAL}.tsv").read_text(encoding="utf-8")
        self.assertIn("223\tpor revisar\tH759647:3692\tmodificación anunciada sin su texto", cola)

    def test_un_archivo_que_el_programa_no_leeria_se_rechaza(self):
        propia = self.copia / "catalogo/normas" / self.PODER_JUDICIAL
        (propia / "correcciones.json").rename(propia / "correccion.json")

        resultado = consulta("check", raiz=self.copia)

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn(f"nombre desconocido en catalogo/normas: ['{self.PODER_JUDICIAL}/correccion.json']", resultado.stderr)

    def test_las_correcciones_de_una_captura_ajena_se_rechazan(self):
        correcciones = f"catalogo/normas/{self.PODER_JUDICIAL}/correcciones.json"
        registradas = self.leer(correcciones)
        registradas[0]["linea"] = "H75964:1"
        self.escribir(correcciones, registradas)

        resultado = consulta("check", raiz=self.copia)

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn(f"correcciones de {self.PODER_JUDICIAL} sobre una captura que no es suya: ['H75964']", resultado.stderr)

    def test_una_errata_que_la_linea_ya_no_dice_se_rechaza(self):
        correcciones = "catalogo/normas/pe-ley-general-sociedades-ley-26887/correcciones.json"
        registradas = self.leer(correcciones)
        errata = next(correccion for correccion in registradas if correccion.get("dice") == "constituyenla")
        errata["dice"] = "constituyenlas"
        self.escribir(correcciones, registradas)

        resultado = consulta("check", raiz=self.copia)

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("la línea H777285:181 debe decir una sola vez «constituyenlas» y lo dice 0", resultado.stderr)

    def test_una_decision_sin_su_diferencia_se_rechaza(self):
        decisiones = self.leer(self.DECISIONES)
        decisiones[0]["empieza"] = "Texto que el código no contiene"
        self.escribir(self.DECISIONES, decisiones)

        resultado = consulta("check", raiz=self.copia)

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("la decisión no corresponde a una sola diferencia", resultado.stderr)

    def test_la_formula_no_oculta_el_anexo_sin_declarar_que_la_precede(self):
        clave = "pe-ley-plastico-un-solo-uso-ley-30884"
        archivo = f"catalogo/normas/{clave}/ficha.json"
        ficha = self.leer(archivo)
        del ficha["capturas"][0]["anexos"]
        self.escribir(archivo, ficha)

        consulta("construir", raiz=self.copia)

        cola = (self.copia / f"revision/{clave}-contraste.tsv").read_text(encoding="utf-8")
        self.assertRegex(cola, r"referencia\tpor decidir\t\tanexo glosario de terminos .*comuniquese al señor presidente")

    def test_el_encabezado_del_decreto_legislativo_no_oculta_el_articulo_que_la_captura_omite(self):
        clave = "pe-ley-ministerio-ambiente-dleg-1013"
        archivo = f"catalogo/normas/{clave}/ficha.json"
        completa = (self.copia / f"revision/{clave}-contraste.tsv").read_text(encoding="utf-8")
        ficha = self.leer(archivo)
        ficha["capturas"][0]["inicio"] = "Artículo 2.- Creación y naturaleza jurídica del Ministerio del Ambiente"
        ficha["articulos"] -= 1
        self.escribir(archivo, ficha)

        consulta("construir", raiz=self.copia)

        recortada = (self.copia / f"revision/{clave}-contraste.tsv").read_text(encoding="utf-8")
        self.assertRegex(completa, r"referencia\tajeno a la ley\t[^\t]+\t.*el presidente de la republica por cuanto")
        self.assertRegex(recortada, r"referencia\tpor decidir\t\t.*la presente ley crea el ministerio del ambiente")

    def test_el_parrafo_rectificado_conserva_el_punto_que_sigue_a_su_marca(self):
        segunda = consulta(
            "ver", "complementarias-y-finales-segunda", "--norma", "pe-ley-pasivos-ambientales-mineria-ley-28271", "--fecha", "2004-07-07"
        ).stdout

        self.assertIn("tratamiento de la remediación de los pasivos ambientales mineros.", segunda)

    def test_una_formula_no_admite_una_decision_a_mano(self):
        self.escribir("catalogo/normas/pe-ley-plastico-un-solo-uso-ley-30884/contraste.json", [
            {
                "unidad": "referencia",
                "empieza": "comuniquese al señor presidente de la republica",
                "clase": "ajeno a la ley",
                "detalle": "Fórmula de promulgación.",
            }
        ])

        resultado = consulta("check", raiz=self.copia)

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("la decisión no corresponde a una sola diferencia de pe-ley-plastico-un-solo-uso-ley-30884", resultado.stderr)


class VotosTest(ConCopia):
    def test_la_constancia_por_apellido_reemplaza_el_voto_de_la_lista(self):
        registro = self.leer(f"{RONDA}.json")
        registro["constancias"]["favor"].append("Persona Ausente")
        registro["constancias"]["contra"].append("Aguinaga Recuenco")
        self.escribir(f"{RONDA}.json", registro)

        resultado = consulta("check", raiz=self.copia)

        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def registrar_lista_incompleta(self, **anunciado):
        registro = self.leer(f"{RONDA}.json")
        registro["resultado"] = "aprobado"
        registro["nominal"]["diferencia"] = "A la lista le falta un voto a favor."
        registro["recuentos"].append({"alcance": "Resultado final", "fuente": registro["fuente"]} | anunciado)
        self.escribir(f"{RONDA}.json", registro)

    def test_el_recuento_que_rige_decide_y_la_lista_incompleta_se_conserva(self):
        self.registrar_lista_incompleta(favor=87, contra=35, abstencion=2, rige=True)

        revision = consulta("check", raiz=self.copia)
        votacion = consulta("votacion", Path(RONDA).name, raiz=self.copia)

        self.assertEqual(revision.returncode, 0, revision.stderr)
        self.assertIn("Resultado final · favor 87, contra 35, abstencion 2 · rige", votacion.stdout)
        self.assertRegex(votacion.stdout, "Registro nominal transcrito .* favor 84, contra 32, abstencion 3\n")

    def test_un_recuento_que_contradice_la_lista_no_puede_regir(self):
        self.registrar_lista_incompleta(favor=90, contra=30, abstencion=4, rige=True)

        resultado = consulta("check", raiz=self.copia)

        self.assertEqual(resultado.returncode, 1)
        self.assertIn("no completa la lista nominal y sus constancias: 31988-2023-06-08", resultado.stderr)

    def revisar_ronda_de_2026(self, **camara):
        nueva = RONDA.replace("2023-06-08", "2026-08-01")
        self.escribir(f"{nueva}.json", self.leer(f"{RONDA}.json") | {"fecha": "2026-08-01"} | camara)
        shutil.copy(self.copia / f"{RONDA}.csv", self.copia / f"{nueva}.csv")

        resultado = consulta("check", raiz=self.copia)

        self.assertEqual(resultado.returncode, 1)
        return resultado.stderr

    def test_una_ronda_del_congreso_de_dos_camaras_nombra_la_suya(self):
        self.assertIn("cámara ausente o impropia de la fecha en la votación 31988-2026-08-01", self.revisar_ronda_de_2026())

    def test_una_ronda_del_senado_exige_los_votos_de_su_camara(self):
        self.assertRegex(self.revisar_ronda_de_2026(camara="S"), "31988-2026-08-01, [0-9]+ de 41 exigidos")


class ProcedimientoTest(unittest.TestCase):
    def test_una_reforma_frustrada_conserva_su_votacion_y_su_resultado(self):
        resultado = consulta("proyecto", "02662")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("favor 69, contra 35", resultado.stdout)

    def test_los_votos_de_un_congresista_abarcan_varias_votaciones(self):
        resultado = consulta("votaciones", "--congresista", "Limachi")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertGreater(len(resultado.stdout.splitlines()), 1)
        self.assertIn("31988-2024-03-06", resultado.stdout)


if __name__ == "__main__":
    unittest.main()
