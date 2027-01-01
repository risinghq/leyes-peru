import shutil

from tests.test_archivo import ConCopia, ejecutar

CLAVE = "pe-ley-control-tabaco-ley-32159"
CAPTURA = "H1388988"
PRIMERA_LINEA = 22
LINEA_DE_CIERRE = 258
FICHA = f"catalogo/normas/{CLAVE}/ficha.json"
REVISAR_INDICE = "from leyes import indice; indice.revisar()"


class RegistroTest(ConCopia):
    def registrar(self, titulo):
        return ejecutar(
            self.copia, "herramientas/registrar-instrumento.py", CLAVE, CAPTURA,
            str(PRIMERA_LINEA), str(LINEA_DE_CIERRE), "--titulo", titulo,
        )  # fmt: skip

    def test_registrar_una_captura_repone_la_ficha_que_se_quito(self):
        esperada = self.leer(FICHA) | {"estado": "en revisión"}
        esperada.pop("contraste", None)
        (self.copia / FICHA).unlink()

        resultado = self.registrar(esperada["titulo"])

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(self.leer(FICHA), esperada)

    def test_registrar_dos_veces_la_misma_ley_no_cambia_su_ficha(self):
        antes = self.leer(FICHA)

        resultado = self.registrar("Otro título")

        self.assertIn(f"ya está en el catálogo: {CLAVE}", resultado.stderr)
        self.assertEqual(self.leer(FICHA), antes)

    def test_un_texto_unico_ordenado_rige_desde_el_dia_siguiente_a_su_decreto(self):
        clave = "pe-ley-telecomunicaciones-tuo-ds-013-93-tcc"
        shutil.rmtree(self.copia / "catalogo/normas" / clave)

        resultado = ejecutar(
            self.copia, "herramientas/registrar-instrumento.py", clave, "H758719", "53", "1244", "--titulo", "Ley de Telecomunicaciones"
        )

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(self.leer(f"catalogo/normas/{clave}/ficha.json")["desde"], "1993-05-07")

    def test_una_ley_sin_texto_de_referencia_no_puede_figurar_como_verificada(self):
        ficha = self.leer(FICHA) | {"estado": "verificado"}
        ficha.pop("contraste", None)
        self.escribir(FICHA, ficha)

        resultado = ejecutar(self.copia, "-c", f"from leyes import normas; normas.revisar_codigo('{CLAVE}')")

        self.assertIn(f"{CLAVE} figura como verificado y no tiene un texto de referencia", resultado.stderr)

    def test_un_articulo_con_titulo_y_sin_texto_se_rechaza(self):
        clave = "pe-ley-fomento-inversion-construccion-dleg-727"
        archivo = f"catalogo/normas/{clave}/ficha.json"
        ficha = self.leer(archivo)
        ficha.pop("sin_punto_final")
        self.escribir(archivo, ficha)

        resultado = ejecutar(self.copia, "-c", f"from leyes import normas; normas.revisar_codigo('{clave}')")

        self.assertIn(f"unidades de {clave} con título y sin texto", resultado.stderr)
        self.assertIn("finales-tercera", resultado.stderr)

    def test_un_articulo_citado_sin_declarar_se_rechaza(self):
        clave = "pe-ley-apellidos-del-hijo-ley-28720"
        archivo = f"catalogo/normas/{clave}/ficha.json"
        ficha = self.leer(archivo)
        ficha.pop("citados")
        self.escribir(archivo, ficha)

        resultado = ejecutar(self.copia, "-c", f"from leyes import normas; normas.revisar_codigo('{clave}')")

        self.assertIn(f"artículos de {clave} mayores que su cuenta", resultado.stderr)
        self.assertIn("['20', '21']", resultado.stderr)

    def test_un_numero_que_la_ley_omite_se_declara(self):
        clave = "pe-decreto-compensaciones-competitividad-dleg-1077"
        archivo = f"catalogo/normas/{clave}/ficha.json"
        ficha = self.leer(archivo)
        revisar = f"from leyes import normas; normas.revisar_codigo('{clave}')"

        declarado = ejecutar(self.copia, "-c", revisar)
        ficha.pop("articulos_omitidos")
        self.escribir(archivo, ficha)
        sin_declarar = ejecutar(self.copia, "-c", revisar)

        self.assertEqual(declarado.returncode, 0, declarado.stderr)
        self.assertIn(f"artículos ausentes de {clave}: ['2']", sin_declarar.stderr)

    def test_una_disposicion_que_la_ley_omite_se_declara(self):
        clave = "pe-ley-proteccion-datos-personales-ley-29733"
        archivo = f"catalogo/normas/{clave}/ficha.json"
        ficha = self.leer(archivo)
        revisar = f"from leyes import normas; normas.revisar_codigo('{clave}')"

        declarada = ejecutar(self.copia, "-c", revisar)
        ficha.pop("disposiciones_omitidas")
        self.escribir(archivo, ficha)
        sin_declarar = ejecutar(self.copia, "-c", revisar)

        self.assertEqual(declarada.returncode, 0, declarada.stderr)
        self.assertIn("fuera de orden, quizá citada de otra ley: complementarias-finales-duodecima", sin_declarar.stderr)

    def test_el_diario_que_sirve_el_spij_no_vale_como_publicacion(self):
        diario = "https://spij.minjus.gob.pe/Normas/textos/250606T.pdf"
        archivo = min((self.copia / "fuentes/elperuano").glob("*.json")).relative_to(self.copia)
        self.escribir(archivo, self.leer(archivo) | {"url": diario})

        resultado = ejecutar(self.copia, "-c", "from leyes import fuentes; fuentes.revisar()")

        self.assertIn(f"el diario que sirve el SPIJ no es una publicación: {diario}", resultado.stderr)

    def test_una_ley_ajena_a_las_dos_listas_se_rechaza(self):
        ajena = "pe-ley-ajena-ley-99999"
        ficha = self.leer(FICHA)
        ficha["capturas"][0]["id"] = "elperuano-ley-99999"
        (self.copia / "catalogo/normas" / ajena).mkdir()
        self.escribir(f"catalogo/normas/{ajena}/ficha.json", ficha)

        resultado = ejecutar(self.copia, "-c", REVISAR_INDICE)

        self.assertIn(f"instrumentos sin fila en el inventario ni en el índice del SPIJ: ['{ajena}']", resultado.stderr)

    def test_una_ley_archivada_desde_su_publicacion_se_reconoce_por_su_numero(self):
        ficha = self.leer(FICHA)
        ficha["capturas"][0]["id"] = "elperuano-ley-32159"
        self.escribir(FICHA, ficha)

        resultado = ejecutar(self.copia, "-c", REVISAR_INDICE)

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
