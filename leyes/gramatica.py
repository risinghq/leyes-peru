import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

MESES = {
    nombre: numero
    for numero, nombre in enumerate(
        "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1
    )
} | {"setiembre": 9}

SIN_TILDE = str.maketrans("áéíóúüÁÉÍÓÚÜ", "aeiouuAEIOUU")

ROTULO_EDITORIAL = re.compile(
    r"^(CONCORDANCIAS?\b|(?:J\s+)?JURISPRUDENCIA\b|PROCESOS CONSTITUCIONALES|LINK DE ACCESO|(?:Enlace|Gr[áa]fico) Web|"
    r"Casaci[óo]n\s+N\s*[°º.]|R\.PRES\.\s+N\s*[°º.]|Nota\.-\s+Posteriormente\b)",
    re.IGNORECASE,
)
CITA_DE_NORMA = re.compile(
    r"^(?:[A-Z]{1,5}\.|Const\.|Reg\.|\(Reg\)|R\s+N[°º]|Ley|LEY|Res|Acuerdo|Directiva|DIRECTIVA|Decreto|Ordenanza|Oficio|Casaci|Exp|EXP|STC|Fe de|TUO|"
    r"PROYECTO|Comunicado|COMUNICADO|Convenio|Convención|RTF|Sentencia|Pleno|Anexo|Reglamento)[^a-z]*\b.*(?:N\s*[°º.]|\d)"
)

MARCA = r"\(\s?(?:\*+|\d{1,2})\)"
MARCAS_FINALES = re.compile(rf"\s*((?:{MARCA}\s*\.?\s*)+)$")
MARCA_ANTES_DEL_CIERRE = re.compile(rf"({MARCA})\s*([\"”])\s*$")
# El SPIJ también intercala su llamada junto a la palabra que comenta: no es texto de la ley.
LLAMADA_INTERCALADA = re.compile(r"\s*\(\*+\)")
ANOTACION = re.compile(rf"^\s*({MARCA})\s*(\S.*)$", re.DOTALL)
NOTA = re.compile(
    r"^(De con?formidad|De acuerdo|Para efectos?|Para subsanar|Confrontar|Mediante|Por (?:inter)?medio|Hacer Click|NOTA|La referencia|Ver|"
    r"Plazo ampliado|"
    r"Posteriormente|Vigencia|El presente art[íi]culo entr|RECTIFICADO|Rectificad|Extracto|Expresi|Texto del|Entra|Nota|"
    r"Los art[íi]culos \d+ y \d+ del Decreto Ley|En relaci[óo]n con los art[íi]culos|"
    r"Incorporadas? Fe de Erratas|Art[íi]culo (?:suspendido|dejado en suspenso|reafirmado como constitucional) por)",
    re.IGNORECASE,
)
SUSPENSION = re.compile(
    r"^(?:Art[íi]culo (?:suspendido|dejado en suspenso)|Vigencia suspendida) por\b"
    r"|\bquedan? (?:suspendido (?:el presente art[íi]culo|el \w+ p[áa]rrafo)|en suspenso)\b",
    re.IGNORECASE,
)
"""No abarca las notas sobre otro asunto: una sanción, un plazo o la entrada en vigencia que se suspenden."""
ORDINAL_SIMPLE = r"(?:Primer[oa]?|Segund[oa]|Tercer[oa]?|Cuart[oa]|Quint[oa]|Sext[oa]|S[eé]p?tim[oa]|Octav[oa]|Noven[oa]|[ÚU]ltim[oa]|P[eé]n[úu]ltim[oa])"
ORDINAL = rf"(?:(?:D[ée]cim[oa]|Vig[ée]sim[oa])(?:\s+{ORDINAL_SIMPLE})?|{ORDINAL_SIMPLE})"
UNIDAD = (
    rf"(?:(?:{ORDINAL}(?:\s+y\s+{ORDINAL})?|(?:Dos|Tres)\s+[úu]ltimos)\s+)?"
    r"(?:Art[íi]culos?|Norma|Incisos?|(?:Sub[\s-]*)?Numeral(?:es)?|Literal(?:es)?|Acápites?|Apartados?|P[áa]rrafos?|Principios?|Extremos?|Encabezado|Ep[íi]grafe|"
    r"Denominaci[óo]n|Subt[íi]tulo|Sumilla|T[íi]tulo|(?:Sub[\s-]*)?Cap[íi]tulo|Secci[óo]n|Libro|Texto(?:\s+introductorio)?|Disposici[óo]n(?:es)?|"
    r"Definici[óo]n|Rubro|Viñetas?|Etapa|Organismo|Nombre(?:\s+del\s+(?:T[íi]tulo|Cap[íi]tulo))?)"
)
CAMBIO = re.compile(
    rf"^(?:El\s+(?:presente\s+)?(?=\w+(?:\s+\w\))?\s+qued[óo]\s))?({UNIDAD})\b(.{{0,120}}?)\s+(modificad|sustitu[íi]d|incorporad|restituid|agregad|adicionad|a[ñn]adid|derogad|dejad|suprimid|"
    r"reubicad|declarad|incluid|eliminad|precisad|reordenad)[oa]s?\s+(?:y\s+(?:renumerad|modificad|reformad)[oa]s?\s+|INCONSTITUCIONAL(?:ES)?\s+|sin\s+efecto\s+|"
    r"al\s+agregarse\s+[^,.]{1,40}?\s+)?(?:por|mediante|con|conforme|de\s+conformidad\s+con|el\s+Art[íi]culo)\b",
    re.IGNORECASE | re.DOTALL,
)
DEROGADO_SIN_UNIDAD = re.compile(r"^Derogado por el Art[íi]culo\b")
"""Tras el texto de un artículo, la anotación calla qué deroga: es el artículo entero."""
CAMBIO_TRAS_LA_VIGENCIA = re.compile(r"^De conformidad con .{1,400}\bsiendo (modificad[oa]) (?:el|la) presente (P[áa]rrafo|Disposici[óo]n) (?=por\b)", re.IGNORECASE)
"""La anotación dice primero desde cuándo rige la reforma y luego qué cambia."""
PARTICIPIO_ANTEPUESTO = re.compile(r"^(Sustituido) ((?:primer|[úu]ltimo) p[áa]rrafo(?: e inciso \w\))?) (?=por\b)", re.IGNORECASE)
ANEXO_COMPLETO = re.compile(r"^(El presente )?(?:Anexo|Glosario|Lista)\b", re.IGNORECASE)
DEFINICION = re.compile(r"^Definici[óo]n\b", re.IGNORECASE)
DEROGACION_DEL_NIVEL = re.compile(r"^DEROGADO por\b")
"""Bajo el encabezado de un capítulo, anuncia la derogación que la anotación final del capítulo fecha."""
BLOQUE_REEMPLAZADO = re.compile(r"^(?:(?:SUB)?CAP[ÍI]TULO|T[ÍI]TULO)\s+(?:[IVXL]+|\d+)\s+MODIFICADO de conformidad", re.IGNORECASE)
"""Junto al encabezado del bloque; la anotación BLOQUE_VIGENTE que la sigue trae el texto y la fecha."""
BLOQUE_VIGENTE = re.compile(r"^(?:(?:SUB)?CAP[ÍI]TULO|T[ÍI]TULO)\s+(?:[IVXL]+|\d+)\s+VIGENTE de conformidad", re.IGNORECASE)
REUBICACION_EN_DESTINO = re.compile(
    r"\bse dispuso reubicar y renumerar el art[íi]culo \d+(?:-[A-ZÑ])? "
    r"por el art[íi]culo (\d+(?:-[A-ZÑ])?)\b",
    re.IGNORECASE,
)
INCONSTITUCIONAL = re.compile(r"((?:Ley|Decreto Legislativo)\s*N?\s*[°º]?\s*\d+)\s+fue\s+DECLARAD[OA]\s+INCONSTITUCIONAL")
FALLO_EN_UNA_MENCION = re.compile(r"\binconstitucional|\bfundadas?\b", re.IGNORECASE)
FALLO_QUE_REDACTA = re.compile(
    r"\bINCONSTITUCIONAL.*\b(?:subsistiendo|queda(?:ndo)? subsistente)\b.*\b(?:de la siguiente forma|con la siguiente redacci[óo]n):$",
    re.IGNORECASE | re.DOTALL,
)
"""El tribunal anula una parte y la captura imprime entero el texto que queda."""
DEROGADA_DESPUES = re.compile(r"\bPosteriormente\b.{0,120}?\bderogad[oa]\b", re.IGNORECASE)
ANUNCIA_TEXTO = re.compile(
    r"(:|siguiente|siguientes|siguiente texto|siguiente manera|siguientes términos|términos siguientes)\s*\.?\s*$",
    re.IGNORECASE,
)
CAMBIO_ANUNCIADO = re.compile(
    r"\b(?:modific|incorpor|deroga)\w*.*\bcorrespondiendo al\b"
    r"|\bse\s+(?:modifican?|incorporan?)\s+(?:(?:el|los)\s+art[íi]culos?\s+(?:\d|[IVX]+\b)|un\s+\w+\s+p[áa]rrafo\s+en\b)"
    r"|\bincorporando\s+el\s+art[íi]culo\s+\d"
    r"|\bse\s+dispone\s+la\s+derogaci[óo]n\s+del\s+art[íi]culo\s+\d"
    r"|\bse\s+disp(?:one|uso)\s+la\s+incorporaci[óo]n\s+del\s+\w+\s+[\w.]+\s+al\s+art[íi]culo\s+\d"
    r"|\bse\s+disp(?:one|uso)\s+la\s+incorporaci[óo]n\s+del\s+(?:t[íi]tulo|cap[íi]tulo)\s+[IVXLC]+\b"
    r"|\bse\s+disp(?:one|uso)\s+(?:(?:modificar|incorporar|derogar)|la\s+(?:modificaci[óo]n|incorporaci[óo]n|derogaci[óo]n)\s+de)"
    r"\s*(?:el|la|l|los|las)\s+(?:art[íi]culo|numeral|literal|inciso|p[áa]rrafo|definici[óo]n)"
    # Un cambio al artículo de otra ley o de otro decreto no toca este texto.
    r"(?!\s+\S+\s+de(?:\s+la\s+ley|l\s+[“\"]?decreto)\b)",
    re.IGNORECASE | re.DOTALL,
)
INTERPRETACION = re.compile(r"\bse\s+resuelve\s+INTERPRETAR\b|\binfundada\s+la\s+demanda\b.{0,60}?\b(?:debiendo\s+interpretarse|debi[ée]ndose\s+INTERPRETAR)\b", re.DOTALL)
CREDITO = re.compile(
    r"^\((?:Texto|Art[íi]culo|Numeral|P[áa]rrafo|Literal|Inciso)\b.*\bDecreto Legislativo\b.*\)$"
    r"|^\((?:Texto seg[úu]n|El texto del (?:art[íi]culo|numeral))\b", re.DOTALL
)
ARTICULO_COMPLETO = re.compile(r"quedando redactado el artículo", re.IGNORECASE)
NUMERAL_COMPLETO = re.compile(r"quedando redactado el numeral", re.IGNORECASE)
EPIGRAFE_Y_PARRAFO = re.compile(r"^Ep[íi]grafe y (?:encabezado|primer p[áa]rrafo)\b", re.IGNORECASE)
NUMERAL_CON_CITA = re.compile(r'^\d+\.\s+["“«]\s*Art[íi]culo\b', re.IGNORECASE)

ANTES_DEL_TITULO = re.compile(r"^(?:\(\d+\)|[\s.\-–])+")
"""La llamada a una nota o la puntuación repetida entre el número del artículo y su título."""

ROTULO_DE_SECCION = re.compile(r"(?i:(?:\(Texto según .*?\)\s*)?(?:(?:(?:sub-?)?cap[íi]tulo|t[íi]tulo|secci[óo]n)\b|\d+º\s))|[^a-záéíóúñü\d]+$")
"""La línea que nombra una sección de la ley: lo dice, la numera o la escribe en mayúsculas y sin cifras."""

ACLARACION_EN_NORMA = re.compile(r"\s*\(\*\)\s*NOTA (?:SPIJ|DE EDITOR)")
"""SPIJ pega a veces la palabra que sigue («NOTA SPIJpor»). La coma que sigue a la marca es de la norma. En una
anotación es de la marca."""
ACLARACION_EN_ANOTACION = re.compile(rf"{ACLARACION_EN_NORMA.pattern},?")
FIN_DE_NOTA_PEGADA = re.compile(r"(?<=NOTA SPIJ)(?=\w)|(?<=FE DE ERRATAS)(?=[a-záéíóúñ])")
MARCADOR_DE_ENLACE = re.compile(r"\$\{MP_\d+_\d+\}\$")
RECTIFICACION = re.compile(
    r"\s*\((?:\*|\d)\)\s*(RECTIFICADO POR FE DE ERRATAS)\b(?:\s*[.:]?\s*(?=$|\((?:\*|\d))|(?=\s*[-\w,]))", re.IGNORECASE
)

RECTIFICACION_ANTES_DEL_PUNTO = re.compile(r"(?<=\w)\s*\((?:\*|\d)\)\s*(RECTIFICADO POR FE DE ERRATAS)(?=[.:])", re.IGNORECASE)
"""El punto que sigue a la marca es de la norma: sin él, el párrafo parece el título de lo que viene."""

PUBLICACION = re.compile(
    r"publicad[oa]s?\s*(?:en el diario oficial\s*(?:El Peruano)?,?\s*)?(?:el|con fecha)?\s*"
    r"(\d{1,2})\s*(?:de\s+)?([a-záéíóú]+)\s*(?:del?\s+)?(\d{4})",
    re.IGNORECASE,
)
PUBLICACION_NUMERICA = re.compile(r"publicad[oa]s?\s*(?:el)?\s*(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})", re.IGNORECASE)
ACTO = re.compile(
    r"(Decreto Legislativo|Decreto de Urgencia|Decreto Ley|Decreto Supremo|Ley|Expediente|\bExp\.|"
    r"Resoluci[óo]n(?: Administrativa| Ministerial| Legislativa| SBS| de Superintendencia)?)"
    r"(?: del? (?:la )?Superintenden(?:te|cia) Nacional de los Registros P[úu]blicos)?"
    r"s?\s*(?:N\s*[°ºo.]*\s*)?(\d[0-9A-Z./-]*)",
    re.IGNORECASE,
)

ACLARACION_DE_SENTENCIA = re.compile(r"\baclaratoria\s+del\s+expediente\b", re.IGNORECASE)
"""La aclaración se publica otro día que la sentencia: es un acto aparte."""

RESOLUCION_SBS = re.compile(r"^resolucion-sbs-0*(\d+-\d{4})(?:-sbs)?$")
"""El SPIJ escribe la misma resolución con ceros a la izquierda o sin ellos, y a veces repite la sigla al final."""

# Un título preliminar puede llamar «Norma I» a sus artículos, con dos puntos o sola en su línea.
NORMA = re.compile(r"^\s*[\"“”«']?\s*Norma\s+[IVXL]+\s*(?::|$)", re.IGNORECASE)
ARTICULO_EN_LETRAS = ("primero", "segundo", "tercero", "cuarto", "quinto", "sexto", "s[ée]p?timo", "octavo", "noveno", "d[ée]cimo")
ARTICULO = re.compile(
    r"^\s*[\"“”«']?\s*(?:Art[íi]culo(?:\s+|(?=\d))|Art\.\s+(?=\d+\s*\.\s*-)|Norma\s+(?=[IVXL]+\s*(?::|$)))(\d+(?:\s*-\s*[A-ZÑ]{1,2}(?![A-Za-záéíóúñ])(?:-\d{1,2}(?=\s*\.\s*-))?|\s*\.\s*-\s*[A-Z](?=\s*\.\s*-)|\s+[A-Z](?=\s*\.\s*-)|\s+(?-i:[A-Z])(?=\.\s+(?-i:[A-ZÁÉÍÓÚ]))|(?-i:[A-NP-Z])(?=\s*\.|\s+(?-i:[A-ZÁÉÍÓÚ])))?|[IVXL]+|[úu]nico(?=\s*[.:])|adicional(?=\s*\.)|" + "|".join(ARTICULO_EN_LETRAS) + r")(?:\s*[°º]|o\b)?"
    r"(?:\s*\(art[^)]{1,40}\))?\s*(?:\.\s*[-—]|[.:]—?|[-–—]|(?=\s(?-i:[A-ZÁÉÍÓÚ])[^\s.;:]{1,})|(?<=[IVXL])$)\s*",
    re.IGNORECASE,
)
NIVEL_SUELTO = re.compile(
    r"^\s*[\"“]?\s*(T[íi]tulo|Cap[íi]tulo|Secci[óo]n|Sub[\s-]*[Cc]ap[íi]tulo)\s+([IVXL]+(?:\s*-\s*[A-Z])?|\d{1,2}|(?<=T[íi]tulo\s)Preliminar|"
    r"(?:Primer|Segund|Tercer|Cuart|Quint|Sext|S[ée]ptim|Octav|Noven|D[ée]cim|[ÚU]nic)[oa](?=\s*$))"
    r"(?:(?=\s*$)|\s*\.\s*-\s*(?=\S))(.*)$"
)
INICIO_DE_VIGENCIA = r"(?:\bentr(?:a|ó|ará|an|aron|arán)\s+en\s+vig(?:encia|or)|\brigen?|\bvigentes?)(?:(?!\bhasta\b)[^,.;(]){0,40}?"
ENTRADA_EN_VIGENCIA = re.compile(
    INICIO_DE_VIGENCIA + r"(?<!\d)(\d{1,2})\s*(?:de\s+)?([a-z]+)\s+(?:del?\s+)?(\d{4})(?!\d)", re.IGNORECASE
)
ENTRADA_EN_VIGENCIA_NUMERICA = re.compile(INICIO_DE_VIGENCIA + r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?!\d)", re.IGNORECASE)
PRIMER_DIA_DEL_MES_SIGUIENTE = re.compile(
    INICIO_DE_VIGENCIA + r"primer\s+d[íi]a\s+(?:calendario\s+)?del\s+mes\s+siguiente\s+(?:al?|del?)(?:\s+la)?(?:\s+de)?(?:\s+su)?\s+publicaci[óo]n",
    re.IGNORECASE,
)
PLAZO_DE_VIGENCIA = re.compile(
    r"en\s+vig(?:encia|or)\b[^.;(]{0,40}?\s+(?:a\s+(?:partir\s+de\s+)?los|en\s+un\s+plazo\s+de)\s+"
    r"(?:[a-z ]*\((\d+)\)|(\d+)(?:\s*\([a-z ]+\))?|(quince|treinta|sesenta|noventa))\s+d[íi]as(?!\s+h[áa]biles)"
    r"[^.;]{0,60}?\s+(?:de|desde|a)\s+(?:su|la(?:\s+fecha\s+de)?(?:\s+su)?)\s+publicaci[óo]n",
    re.IGNORECASE,
)
PLAZO_EN_MESES = re.compile(r"en\s+vig(?:encia|or)\s+a\s+los\s+[a-z]+\s+\((\d+)\)\s+meses\s+de\s+publicada\b", re.IGNORECASE)
PLAZOS = {"quince": 15, "treinta": 30, "sesenta": 60, "noventa": 90}
CONSTITUCION_DE_1979 = date(1980, 7, 28)
CONSTITUCION_DE_1993 = date(1993, 12, 31)
AL_DIA_SIGUIENTE = re.compile(r"d[íi]a\s+siguiente\s+(?:de|a)\s+su\s+publicaci[óo]n", re.IGNORECASE)
MENCION_DE_VIGENCIA = re.compile(r"\bentr(?:a|ó|ará|an|aron|arán|en)\s+en\s+vig(?:encia|or)\b|\ben\s+vigencia\s+desde\b|\bvigentes?\s+a\s+(?:los?|partir)\b", re.IGNORECASE)
VIGENCIA_POR_DECRETO = re.compile(
    r"\bvigencia (?:a partir del día siguiente de la publicación del decreto supremo que"
    r"|al día siguiente de la publicación de su reglamento)\b",
    re.IGNORECASE,
)
NIVEL = re.compile(
    r"^\s*[\"“]?\s*(LIBRO|SECCI[ÓO]N|T[ÍI]TULO|SUB[\s-]*CAP[ÍI]TULO|CAP[ÍI]TULO)\s+"
    r"(PRELIMINAR|[ÚU]NIC[OA]|[IVXL]+(?:\s*-\s*[A-Z])?|"
    r"(?:D[ÉE]CIM|VIG[ÉE]SIM)[OA]\s+(?:PRIMER|SEGUND|TERCER|CUART|QUINT|SEXT|S[ÉE]P?TIM|OCTAV|NOVEN)[OA]|"
    r"[A-ZÁÉÍÓÚ]+|\d{1,2})\b\s*[.:–-]*\s*(.*)$"
)
SECCION_DE_DISPOSICIONES = re.compile(
    r"^\s*[\"“]?\s*(?:D(?:E LAS|e las)\s+)?("
    r"DISPOSICI(?:ONES|[ÓO]N)\s+(?:COMPLEMENTARIAS?|FINAL(?:ES)?|TRANSITORIAS?|"
    r"ESPECIAL(?:ES)?|MODIFICATORIAS?|DEROGATORIAS?)[A-ZÁÉÍÓÚÑ ,]*"
    r"|Disposici(?:ones|[óo]n)\s+(?:Complementarias?|Final(?:es)?|Transitorias?|Modificatorias?|Derogatorias?)"
    r"(?:,?\s+(?:y\s+)?[A-ZÁÉÍÓÚ][a-záéíóú]+)*)$"
)
UNIDAD_DE_DISPOSICION = r"(?:PRIMERA|SEGUNDA|TERCERA|CUARTA|QUINTA|SEXTA|S[EÉ]P?TIMA|OCTAVA|NOVENA)"
ORDINAL_DE_DISPOSICION = (
    rf"(?:CENT[EÉ]SIM[OA](?!\w)|(?:CENT[EÉ]SIM[OA]\s+)?(?:{UNIDAD_DE_DISPOSICION}|D[EÉ]CIMO?A?|UND[EÉ]CIM[OA]|DUOD[EÉ]CIM[OA]|"
    rf"(?:VI|TRI|CUADRA|QUINCUA|SEXA|SEPTUA|OCT[OA]|NONA)G[EÉ]SIM[OA]|[ÚU]NICA)(?:(?:\s*-\s*|\s*){UNIDAD_DE_DISPOSICION})?)"
    r"(?:\s*-\s*(?-i:[A-H])(?=\s*[.:–-]))?"
)
DISPOSICION = re.compile(rf"^\s*[\"“«]?\s*({ORDINAL_DE_DISPOSICION})\s*(?:\.\s*-|[.:]|-|–)\s*", re.IGNORECASE)
DISPOSICION_TITULADA = re.compile(
    rf"^\s*[\"“]?\s*({ORDINAL_DE_DISPOSICION})\s+DISPOSICI[ÓO]N\s+"
    r"((?:COMPLEMENTARIA\s+(?:Y\s+)?)?(?:TRANSITORIA|FINAL|DEROGATORIA|MODIFICATORIA)|COMPLEMENTARIA)\s*(?:$|\.\s*-\s*|:\s*)",
    re.IGNORECASE,
)
"""«Quinta Disposición Transitoria»: la clase va en cada rótulo y no solo en un título común."""
PLURAL_DE_DISPOSICION = {
    "transitoria": "transitorias", "final": "finales", "complementaria": "complementarias", "derogatoria": "derogatorias",
    "modificatoria": "modificatorias",
}
ETIQUETA = re.compile(
    r"^\s*[\"“”']?\s*((?:\d+(?:-[A-ZÑ](?:-\d{1,2})?|\.[A-Za-zÑñ](?=\.\d))?|[a-zñ])(?:\.\d+)+(?:-[A-ZÑ])?)(?:\s*\)\s*|\.\s*-?\s*|\s+)(?=\S)"
    r"|^\s*[\"“”']?\s*(\d{1,2}(?:-[A-ZÑ](?=[.)]))?|1\d{2}(?=\.\s)|[a-zñ]{1,2}|[IVX]{1,5})\s*(?:\)|\.\s*-|\.(?!\d|[A-Z]\d)|-)\s*\S"
)
# «Literales y párrafo» no cita el literal y.
ETIQUETA_CITADA = re.compile(r"\b(?!y\s+p[áa]rrafo)((?:\d{1,3}|[a-zñ])(?:\.\d{1,2})+|\d{1,2}|[a-zñ])\b\s*\)?")
INCISO_CITADO = re.compile(r"\b(?:incisos?|literal(?:es)?|numeral(?:es)?)\s+(?:\w{1,3}\)(?:,|\s+[yeo]\b)?\s*)+", re.IGNORECASE)
"""El paréntesis de «inciso d)» no cierra ninguno."""
OMISION = re.compile(r"\.\.\.|…")
PARRAFO_OMITIDO = re.compile(rf"\(?(?:{OMISION.pattern})\)?|\(\.\)")
"""El SPIJ reduce a veces los tres puntos entre paréntesis a uno."""
COMILLAS = re.compile(r"[\"“”«»]")
APERTURA = re.compile(r"^\s*[\"“”«]\s*")
CIERRE = re.compile(r"\s*[\"”“»]\s*([.;]?)\s*$")
EXTREMO_CITADO = re.compile(r"(?<=\S)\s+[\"“]([^\"“”]+)[\"”]\s*$")
"""El final de un párrafo que otra norma agregó, entre comillas propias."""


@dataclass(frozen=True)
class Acto:
    id: str
    publicacion: date
    desde: str
    fechado: bool = True


LETRA_PEGADA = re.compile(r"^([a-zñ]\))(?=[^\W\d_])")
"""Algunas capturas omiten el espacio entre la letra de un inciso y su texto."""


def compactar(texto):
    renglon = " ".join(texto.replace("\xa0", " ").replace("\u200b", "").split())
    return LETRA_PEGADA.sub(r"\1 ", renglon)


def identificador(texto):
    """El Peruano imprime «OCTAGÉSIMA» en algunas leyes: es la misma disposición que «OCTOGÉSIMA»."""
    plano = texto.translate(SIN_TILDE).lower().replace("ñ", "n").replace("octagesim", "octogesim")
    return re.sub(r"[^a-z0-9]+", "-", plano).strip("-")


VALOR_DE_ORDINAL = {
    "unic": 1, "primer": 1, "segund": 2, "tercer": 3, "cuart": 4, "quint": 5, "sext": 6, "setim": 7, "septim": 7, "octav": 8, "noven": 9,
    "decim": 10, "undecim": 11, "duodecim": 12, "vigesim": 20, "trigesim": 30, "cuadragesim": 40, "quincuagesim": 50, "sexagesim": 60,
    "septuagesim": 70, "octogesim": 80, "nonagesim": 90, "centesim": 100,
}
RAIZ_DE_ORDINAL = re.compile("|".join(sorted(VALOR_DE_ORDINAL, key=len, reverse=True)))


def numero_de_ordinal(identidad):
    """«decimo-quinta» y «decimoquinta» valen 15. Da 0 si la identidad no lleva un ordinal."""
    return sum(VALOR_DE_ORDINAL[raiz] for raiz in RAIZ_DE_ORDINAL.findall(identidad))


RENGLON_DE_LISTA = re.compile(r"\s{15}")
"""El SPIJ alinea con esta sangría los renglones de una lista de concordancias; los párrafos de la ley llevan cinco espacios."""


LITERAL_EN_MAYUSCULA = re.compile(r"[A-Z]\.\s[A-ZÁÉÍÓÚ][a-záéíóú]*\s[a-záéíóú]")


def empieza_un_parrafo(texto):
    """«SEXTA.» y «B. El patrimonio» tienen la forma de la sigla de una norma citada, como «D.S. Nº 5»."""
    return DISPOSICION.match(texto) or LITERAL_EN_MAYUSCULA.match(texto)


def continua_una_cita(texto):
    sin_remisiones = INCISO_CITADO.sub("", texto)
    return etiqueta(texto) is None and not ARTICULO.match(texto) and (
        texto[0].islower() or sin_remisiones.count(")") > sin_remisiones.count("(")
    )


def rectificacion(texto):
    """El aviso de que el texto ya lleva la corrección de una fe de erratas."""
    return RECTIFICACION_ANTES_DEL_PUNTO.search(texto) or RECTIFICACION.search(texto)


def sin_rectificacion(texto):
    return RECTIFICACION.sub("", RECTIFICACION_ANTES_DEL_PUNTO.sub("", texto))


def sin_aclaraciones(texto):
    """El texto de la norma, sin los avisos que SPIJ intercala en él."""
    texto = FIN_DE_NOTA_PEGADA.sub(" ", MARCADOR_DE_ENLACE.sub("", texto))
    return ACLARACION_EN_NORMA.sub("", sin_rectificacion(texto)).strip()


def separar_marcas(texto):
    texto = MARCA_ANTES_DEL_CIERRE.sub(r"\2\1", texto)
    hallazgo = MARCAS_FINALES.search(texto)
    if hallazgo is None:
        return texto, ()
    return texto[: hallazgo.start()].rstrip(), tuple(marca.replace(" ", "") for marca in re.findall(MARCA, hallazgo[1]))


def separar_comillas(texto):
    abre = APERTURA.match(texto) is not None
    cuerpo = APERTURA.sub("", texto) if abre else texto
    cierra = CIERRE.search(cuerpo) is not None and len(COMILLAS.findall(cuerpo)) % 2 == 1
    if cierra:
        cierre = CIERRE.search(cuerpo)
        previo = cuerpo[: cierre.start()].rstrip()
        cuerpo = previo if previo.endswith((".", ";", ":", ",")) else previo + cierre[1]
    return cuerpo.strip(), abre, cierra


def fecha_publicacion(texto):
    hallazgo = PUBLICACION.search(texto)
    if hallazgo and hallazgo[2].lower() in MESES:
        return date(int(hallazgo[3]), MESES[hallazgo[2].lower()], int(hallazgo[1])), hallazgo.start()

    hallazgo = PUBLICACION_NUMERICA.search(texto)
    if hallazgo is None:
        return None, None
    anio = int(hallazgo[3])
    if anio < 100:
        anio += 1900 if anio > 30 else 2000
    return date(anio, int(hallazgo[2]), int(hallazgo[1])), hallazgo.start()


def es_inciso_entre_parentesis(marca, texto):
    """«(1) Hasta el 10 %» numera un inciso de la ley: no nombra una norma ni comenta el texto."""
    comenta = CAMBIO.match(texto) or NOTA.match(texto) or ACTO.search(texto) or PUBLICACION.search(texto)
    return "*" not in marca and comenta is None


def identificar_acto(clase, numero):
    clase = "Expediente" if clase.lower() == "exp." else clase
    clave = f"{identificador(clase)}-{identificador(numero)}"
    return RESOLUCION_SBS.sub(r"resolucion-sbs-\1", clave)


def vigencia_anunciada(texto, publicacion):
    fecha = ENTRADA_EN_VIGENCIA.search(texto)
    if fecha and fecha[2].lower() in MESES:
        return date(int(fecha[3]), MESES[fecha[2].lower()], int(fecha[1])).isoformat()

    fecha = ENTRADA_EN_VIGENCIA_NUMERICA.search(texto)
    if fecha:
        return date(int(fecha[3]), int(fecha[2]), int(fecha[1])).isoformat()

    if PRIMER_DIA_DEL_MES_SIGUIENTE.search(texto):
        return sumar_meses(publicacion.replace(day=1), 1).isoformat()

    plazo = PLAZO_DE_VIGENCIA.search(texto)
    if plazo:
        dias = int(plazo[1] or plazo[2] or PLAZOS[plazo[3].lower()])
        return (publicacion + timedelta(days=dias)).isoformat()

    plazo = PLAZO_EN_MESES.search(texto)
    if plazo:
        return sumar_meses(publicacion, int(plazo[1])).isoformat()
    return (publicacion + timedelta(days=1)).isoformat() if AL_DIA_SIGUIENTE.search(texto) else None


def sumar_meses(dia, meses):
    """El mismo día del mes de destino, o el último si ese mes es más corto."""
    anios, mes = divmod(dia.month - 1 + meses, 12)
    anio, mes = dia.year + anios, mes + 1
    return date(anio, mes, min(dia.day, monthrange(anio, mes)[1]))


def vigencia_ordinaria(clave, publicacion):
    """El día en que rige un acto sin cláusula propia, según la Constitución de su publicación."""
    es_ley = clave.startswith(("ley-", "decreto-legislativo-", "decreto-ley-"))
    dias = 16 if es_ley and CONSTITUCION_DE_1979 <= publicacion < CONSTITUCION_DE_1993 else 1
    return (publicacion + timedelta(days=dias)).isoformat()


def acto_registrado(clave, publicacion, desde=None):
    dia = date.fromisoformat(publicacion)
    return Acto(clave, dia, desde or vigencia_ordinaria(clave, dia))


def leer_acto(texto, vigencias):
    publicacion, posicion = fecha_publicacion(texto)
    if publicacion is None:
        return None
    actos = ACTO.findall(texto[:posicion])
    if not actos:
        return None
    clave = identificar_acto(*actos[-1])
    if ACLARACION_DE_SENTENCIA.search(texto[:posicion]):
        clave += "-aclaracion"
    desde = vigencias.get(clave) or vigencia_anunciada(texto, publicacion)
    fechado = desde is not None or not MENCION_DE_VIGENCIA.search(texto)
    return Acto(clave, publicacion, desde or vigencia_ordinaria(clave, publicacion), fechado)


def numero_de_articulo(texto):
    hallazgo = ARTICULO.match(texto)
    if hallazgo is None:
        return None
    if hallazgo[1].lower() in ("único", "unico"):
        return "único"
    if hallazgo[1].lower() == "adicional":
        return "adicional"
    for posicion, ordinal in enumerate(ARTICULO_EN_LETRAS, start=1):
        if re.fullmatch(ordinal, hallazgo[1], re.IGNORECASE):
            return str(posicion)
    numero = re.sub(r"[\s.]+", "", hallazgo[1]).upper()
    return re.sub(r"(?<=\d)(?=[A-ZÑ])", "-", numero)


def denominacion(texto):
    return "Norma" if NORMA.match(texto) else "Artículo"


def palabras(texto):
    return re.findall(r"\w+", texto.lower())


def etiqueta(texto):
    hallazgo = ETIQUETA.match(texto)
    return (hallazgo[1] or hallazgo[2]).lower() if hallazgo else None


def verbo(cambio):
    """La raíz del participio de CAMBIO; «dejado sin efecto» y «eliminado» derogan, «incluido» incorpora."""
    raiz = cambio[3].lower()
    return {"dejad": "derogad", "eliminad": "derogad", "incluid": "incorporad"}.get(raiz, raiz)


def es_rotulo(texto, maximo=220):
    """MAXIMO sube cuando el texto sigue al número del artículo: ahí un título largo no se confunde con un párrafo."""
    return len(texto) < maximo and not texto.endswith((".", ";", ":", ",", "”", "»", '"', ")")) and etiqueta(texto) is None


def ambito(unidad):
    plano = unidad.translate(SIN_TILDE).lower()
    if re.search(r"parrafo|encabezado|introductorio|organismo", plano):
        return "parrafo"
    if re.search(r"inciso|numeral|literal|acapite|apartado", plano):
        return "etiqueta"
    if re.search(r"extremo|definicion", plano):
        return "extremo"
    if re.search(r"epigrafe|sumilla|rubro|^(nombre|denominacion)$", plano):
        return "epigrafe"
    if plano.startswith("nombre"):
        return "unidad"
    if re.search(r"^(titulo|(sub[\s-]*)?capitulo|seccion|libro)", plano):
        return "bloque"
    return "unidad"
