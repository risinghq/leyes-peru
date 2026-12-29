import json

from tests.test_archivo import ConCopia, ejecutar

CLAVE = "pe-ley-control-tabaco-ley-32159"
CAPTURA = "H1388988"
PRIMERA_LINEA = 22
LINEA_DE_CIERRE = 258
CATALOGO = "catalogo/instrumentos.json"


class RegistroTest(ConCopia):
    def registrar(self, titulo):
        return ejecutar(
            self.copia, "herramientas/registrar-instrumento.py", CLAVE, CAPTURA,
            str(PRIMERA_LINEA), str(LINEA_DE_CIERRE), "--titulo", titulo,
        )  # fmt: skip

    def test_registrar_una_captura_repone_la_entrada_que_se_quito(self):
        catalogo = self.leer(CATALOGO)
        esperada = catalogo.pop(CLAVE) | {"estado": "en revisión"}
        esperada.pop("contraste", None)
        (self.copia / CATALOGO).write_text(json.dumps(catalogo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        resultado = self.registrar(esperada["titulo"])

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(self.leer(CATALOGO), {**catalogo, CLAVE: esperada})

    def test_registrar_dos_veces_la_misma_ley_no_cambia_el_catalogo(self):
        antes = self.leer(CATALOGO)

        resultado = self.registrar("Otro título")

        self.assertIn(f"ya está en el catálogo: {CLAVE}", resultado.stderr)
        self.assertEqual(self.leer(CATALOGO), antes)

    def test_una_ley_sin_texto_de_referencia_no_puede_figurar_como_verificada(self):
        catalogo = self.leer(CATALOGO)
        catalogo[CLAVE]["estado"] = "verificado"
        catalogo[CLAVE].pop("contraste", None)
        self.escribir(CATALOGO, catalogo)

        resultado = ejecutar(self.copia, "-c", f"from leyes import normas; normas.revisar_codigo('{CLAVE}')")

        self.assertIn(f"{CLAVE} figura como verificado y no tiene un texto de referencia", resultado.stderr)

    def test_una_ley_ajena_a_las_dos_listas_se_rechaza(self):
        catalogo = self.leer(CATALOGO)
        catalogo[CLAVE]["capturas"][0]["id"] = "H1"
        self.escribir(CATALOGO, catalogo)

        resultado = ejecutar(self.copia, "-c", "from leyes import indice; indice.revisar()")

        self.assertIn(f"instrumentos sin fila en el inventario ni en el índice del SPIJ: ['{CLAVE}']", resultado.stderr)
