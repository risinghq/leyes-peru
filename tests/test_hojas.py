import csv
import shutil

from leyes import hojas
from tests.test_archivo import ROOT, ConCopia, consulta, ejecutar

# La lectura de tesseract de la página 2 de la hoja con que se aprobó la Ley 31347.
LECTURA = ROOT / "tests" / "lecturas" / "d33bffaab05f-2.tsv"


def paso_de(ley, estado):
    return next(paso for ley_del_paso, paso in hojas.pasos_con_recuento() if (ley_del_paso, paso["estado"]) == (ley, estado))


class HojasTest(ConCopia):
    def setUp(self):
        super().setUp()
        self.paso = paso_de("ley-31347", "APROBADO EN PRIMERA VOTACIÓN")
        self.lista = self.copia / hojas.ruta(self.paso).relative_to(ROOT)
        self.original = self.lista.read_text(encoding="utf-8")

    def votantes(self, lista):
        with lista.open(encoding="utf-8", newline="") as flujo:
            return {fila["name"]: fila["vote"] for fila in csv.DictReader(flujo)}

    def rechazo(self):
        resultado = consulta("check", raiz=self.copia)
        self.assertEqual(resultado.returncode, 1)
        return resultado.stderr

    def test_un_recuento_sin_lista_ni_motivo_se_rechaza_hasta_leer_su_hoja(self):
        self.lista.unlink()
        self.assertIn("recuentos sin lista de nombres ni motivo: ['ley-31347, 2021-07-14']", self.rechazo())

        lecturas = self.directorio / "lecturas"
        lecturas.mkdir()
        shutil.copy(LECTURA, lecturas)
        leida = ejecutar(self.copia, "herramientas/leer-hojas.py", str(self.directorio / "borradores"), str(lecturas))

        self.assertEqual(leida.returncode, 0, leida.stderr)
        self.assertEqual(self.lista.read_text(encoding="utf-8"), self.original)

    def test_una_lista_que_no_suma_su_recuento_se_rechaza(self):
        self.lista.write_text(self.original.replace(",abstencion", ",favor", 1), encoding="utf-8")

        self.assertIn("la lista no suma el recuento de ley-31347, 2021-07-14", self.rechazo())

    def test_un_recuento_con_lista_no_puede_declararse_sin_ella(self):
        registros = self.leer("catalogo/expedientes.json")
        for paso in registros["ley-31347"]["seguimientos"]:
            if paso == self.paso:
                paso["sin_lista"] = "La hoja solo imprime el total."
        self.escribir("catalogo/expedientes.json", registros)

        self.assertIn("lista de un recuento que se declara sin lista en ley-31347, 2021-07-14", self.rechazo())

    def test_la_lectura_a_mano_solo_se_escribe_si_suma_el_recuento(self):
        votos = self.votantes(self.lista)
        apellidos = {sentido: [] for sentido in ("favor", "abstencion")}
        for nombre, sentido in votos.items():
            apellidos[sentido].append(nombre.replace(",", ""))
        lineas = [f"{self.lista.stem} {sentido}: {', '.join(nombres)}\n" for sentido, nombres in apellidos.items()]
        lectura = self.directorio / "lectura.txt"
        self.lista.unlink()

        lectura.write_text(lineas[0], encoding="utf-8")
        incompleta = ejecutar(self.copia, "herramientas/anotar-hojas.py", str(lectura))
        escrita_incompleta = self.lista.exists()
        lectura.write_text("".join(lineas), encoding="utf-8")
        completa = ejecutar(self.copia, "herramientas/anotar-hojas.py", str(lectura))

        self.assertEqual((incompleta.returncode, escrita_incompleta), (1, False), incompleta.stdout)
        self.assertEqual(completa.returncode, 0, completa.stdout + completa.stderr)
        self.assertEqual(self.votantes(self.lista), votos)


class ActasTest(ConCopia):
    ENCABEZADOS = {
        "favor": "Señores congresistas que votaron a favor: ",
        "contra": "Señores congresistas que votaron en contra: ",
        "abstencion": "Señores congresistas que se abstuvieron: ",
    }

    def acta(self, votos):
        return "\n".join(
            encabezado + ", ".join(nombre for nombre, voto in votos if voto == sentido) + "."
            for sentido, encabezado in self.ENCABEZADOS.items()
            if any(voto == sentido for _, voto in votos)
        )

    def test_el_acta_da_la_lista_solo_si_nombra_a_todos_los_votantes(self):
        paso = next(paso for _, paso in hojas.pasos_con_recuento() if hojas.clave(paso) == "2002-05-23-7930ffba")
        lista = self.copia / hojas.ruta(paso).relative_to(ROOT)
        votos = [(nombre.partition(",")[0] if "Rengifo" not in nombre else nombre, voto) for nombre, voto in hojas.lista(paso)]
        esperada = lista.read_text(encoding="utf-8")
        textos = self.directorio / "textos"
        textos.mkdir()
        lista.unlink()

        resultados = []
        for leidos in (votos[1:], votos):
            (textos / f"{hojas.documento(paso['fuente'])}.txt").write_text(self.acta(leidos), encoding="utf-8")
            lectura = ejecutar(self.copia, "herramientas/leer-actas.py", str(textos), "--escribir")
            self.assertEqual(lectura.returncode, 0, lectura.stderr)
            resultados.append(lista.read_text(encoding="utf-8") if lista.exists() else None)

        self.assertEqual(resultados, [None, esperada])
