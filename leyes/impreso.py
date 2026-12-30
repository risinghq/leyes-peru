"""Lectura de una edición impresa: qué párrafos contiene y qué tramos no cubre ninguno."""

import re
from bisect import bisect_left
from difflib import SequenceMatcher
from itertools import accumulate, groupby

from leyes import cotejo

NOTA_DE_EDICION = re.compile(r"\(\*+\)(?=\s*[A-ZÁÉÍÓÚ])[^\n]*?(?:\n[^\n]*?)*?\.\s*?(?:\n|\Z)")
DIVISION = re.compile(
    r"^ *(?:(?:LIBRO|SECCIÓN|TÍTULO|CAPÍTULO|SUB-?CAPÍTULO)\b[^\n]*\n(?:\s*\n)?"
    r"(?:(?![\"“]?\s*(?:Art[íi]culo|(?:Primera|PRIMERA|Única|ÚNICA)(?: +Disposición +\w+)?[.:]))[^\n]+\n){0,4}"
    # Bajo «DISPOSICION FINAL» el texto puede empezar sin numeral: solo sigue el rótulo lo que va en mayúsculas.
    r"|DISPOSICION(?:ES)?\b[^\n]*\n(?:\s*\n)?(?:[^\na-záéíóúñ]+\n){0,4})",
    re.MULTILINE,
)
ROTULO = re.compile(r"^[ \"“]*Art[íi]culo\s+(?:\d+[°ºo]?(?:-[A-ZÑ])?|[IVXL]+)\b\s*(?:\.|-|–|$)[.\-–]*", re.MULTILINE)

SIC = re.compile(r"\[\s*sic\s*\]", re.IGNORECASE)
"""La edición señala así una errata de la publicación que conserva."""

LETRAS_DE_UNA_PIEZA = 4
PALABRAS_DE_UN_BLOQUE = 3
PALABRAS_DE_UN_TRAMO = 8
"""Un tramo más corto no se informa: casi todos son sumillas, epígrafes y números sueltos."""

SIN_CUBRIR, IGUAL, PARECIDO = range(3)


class Corrido:
    """El texto impreso sin espacios: la extracción de un PDF une y separa palabras."""

    def __init__(self, impreso):
        self.palabras = cotejo.palabras(SIC.sub("", impreso))
        self.letras = "".join(self.palabras)
        self.inicios = [0, *accumulate(map(len, self.palabras))]
        self.limites = set(self.inicios)

    def lugares(self, parrafo):
        """Los tramos de palabras donde el texto figura completo."""
        buscado = "".join(cotejo.palabras(parrafo))
        lugar = self.letras.find(buscado)
        while lugar >= 0:
            fin = lugar + len(buscado)
            if {lugar, fin} <= self.limites:
                yield range(bisect_left(self.inicios, lugar), bisect_left(self.inicios, fin))
            lugar = self.letras.find(buscado, lugar + 1)

    def contiene(self, parrafo):
        return next(self.lugares(parrafo), None) is not None


def sin_aparato(impreso):
    """Quita lo que la edición agrega al texto de la ley: notas, epígrafes de división y rótulos de artículo."""
    for patron in (NOTA_DE_EDICION, DIVISION, ROTULO):
        impreso = patron.sub("\n", impreso)
    return impreso


def marcar_parecido(corrido, cobertura, parrafo):
    """Cubre las palabras que el párrafo comparte con lo que sigue sin cubrir."""
    libres = [lugar for lugar, estado in enumerate(cobertura) if estado == SIN_CUBRIR]
    suyas = cotejo.palabras(parrafo)
    comparador = SequenceMatcher(None, [corrido.palabras[lugar] for lugar in libres], suyas, autojunk=False)
    for bloque in comparador.get_matching_blocks():
        if bloque.size >= min(PALABRAS_DE_UN_BLOQUE, len(suyas)):
            for lugar in libres[bloque.a:bloque.a + bloque.size]:
                cobertura[lugar] = PARECIDO


def tramos_sin_cubrir(impreso, iguales, parecidos):
    """Los tramos del impreso que no están en ninguna pieza igual ni en ningún párrafo parecido."""
    corrido = Corrido(sin_aparato(impreso))
    cobertura = [SIN_CUBRIR] * len(corrido.palabras)

    # Un artículo de otra ley que la norma cita conserva su rótulo, que `sin_aparato` ya quitó del impreso.
    for pieza in {ROTULO.sub("", texto) for texto in iguales}:
        if len("".join(cotejo.palabras(pieza))) < LETRAS_DE_UNA_PIEZA:
            continue
        for lugares in corrido.lugares(pieza):
            cobertura[lugares.start:lugares.stop] = [IGUAL] * len(lugares)
    for parrafo in parecidos:
        marcar_parecido(corrido, cobertura, parrafo)

    for estado, grupo in groupby(range(len(cobertura)), key=cobertura.__getitem__):
        tramo = [corrido.palabras[lugar] for lugar in grupo]
        if estado == SIN_CUBRIR and len(tramo) >= PALABRAS_DE_UN_TRAMO:
            yield " ".join(tramo)
