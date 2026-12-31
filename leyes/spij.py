import re
from dataclasses import dataclass, field, replace

from leyes import gramatica as g


SIN_FECHAR = "sin-fechar"
ARTICULO_AGREGADO = re.compile(r"\d+-[A-ZÑ]")

# Un título sustituido entero suprime los artículos que el texto nuevo no repite.
BLOQUE_SUSTITUIDO = "sustituido"
ANUNCIADO = "anunciado"
INCONSTITUCIONAL = "inconstitucional"
# «Declarado inconstitucional por» se lee como cualquier otro cambio, con el verbo cortado en su raíz.
ANULA = frozenset({INCONSTITUCIONAL, "declarad"})

FALLO_SIN_DELIMITAR = "sentencia que declara inconstitucional un texto que la anotación no delimita"

# Estados de una anotación que la lectura no pudo aplicar sin más.
POR_REVISAR = "por revisar"
SIN_FECHA = "sin fecha"
POR_REGLAMENTAR = "por reglamentar"
SIN_EFECTO = "sin efecto"
ESTADO_DE_LA_ACCION = {"sin-fecha": SIN_FECHA, "por-reglamentar": POR_REGLAMENTAR, "sin-efecto": SIN_EFECTO}


@dataclass
class Parrafo:
    texto: str
    desde: str
    acto: str
    hasta: str | None = None
    acto_fin: str | None = None
    marcas: tuple = ()
    cita: int = 0
    es_sumilla: bool = False
    linea: str = ""
    dentro_de_numeral: bool = False
    abre_cita: bool = False
    aviso: str = ""


@dataclass
class Unidad:
    id: str
    clase: str
    linea: str
    ruta: tuple = ()
    seccion: str | None = None
    encabezado: str = ""
    sumilla: str = ""
    parrafos: list = field(default_factory=list)
    notas: list = field(default_factory=list)
    ultimo_total: g.Acto | None = None
    incorporacion_pendiente: str | None = None
    interpretaciones: list = field(default_factory=list)


@dataclass(frozen=True)
class Interpretacion:
    """Lectura que una sentencia impone a un párrafo sin cambiar su texto."""

    parrafo: Parrafo
    desde: str
    texto: str


@dataclass(frozen=True)
class Nota:
    linea: str
    texto: str
    acto: str | None


@dataclass(frozen=True)
class Pendiente:
    unidad: str
    linea: str
    motivo: str
    anotacion: str
    estado: str = POR_REVISAR


@dataclass
class Cita:
    numero: int
    acto: g.Acto | None
    ambito: str = "unidad"
    con_comillas: bool = True
    """Falso mientras la anotación anuncia el texto y sus comillas no se han abierto: la captura imprime antes el título."""


@dataclass(frozen=True)
class Espera:
    acto: g.Acto
    ambito: str
    marca: str
    anotacion: str
    linea: str
    sustituye: bool
    anunciado: bool = True


@dataclass
class Incorporacion:
    fin: str
    acto: g.Acto
    unidades: list = field(default_factory=list)


@dataclass(frozen=True)
class Cambio:
    unidad: str
    linea: str
    verbo: str
    acto: g.Acto
    anotacion: str = ""


@dataclass
class Norma:
    unidades: list
    pendientes: list
    anotaciones: int
    cambios: list

    @property
    def por_revisar(self):
        return [pendiente for pendiente in self.pendientes if pendiente.estado == POR_REVISAR]


class Lector:
    def __init__(self, base, acto_base, vigencias, secciones=(), resoluciones=(), *, actos, edicion=False, incorporaciones=None, comienzos=None, repetidos=(), cuadros=(), citados=(), sin_punto_final=(), rotulos=(), anexos=None):
        self.base = base
        self.comienzos = comienzos or {}
        self.acto_base = acto_base
        self.vigencias = vigencias
        self.edicion = edicion
        self.actos = actos
        self.secciones = {titulo: g.identificador(titulo) for titulo in secciones}
        self.resoluciones = {}
        for resolucion in resoluciones:
            self.resoluciones.setdefault((resolucion["unidad"], resolucion["anotacion"]), []).append(resolucion)
        self.incorporaciones = incorporaciones or {}
        self.incorporacion = None
        self.repetidos = frozenset(repetidos)
        self.cuadros = frozenset(cuadros)
        self.sin_punto_final = frozenset(sin_punto_final)
        self.rotulos = frozenset(rotulos)
        self.citados = frozenset(citados)
        self.anexos = anexos or {}

        self.unidades = {}
        self.pendientes = []
        self.cambios = []
        self.anotaciones = 0

        self.actual = None
        self.citas = []
        self.total_citas = 0
        self.espera = None
        self.anuncio = None
        self.bloque_incorporado = None
        self.derogaciones_anunciadas = {}
        self.bloques_derogados = []
        self.apartados = []

        self.ruta = {}
        self.seccion = None
        self.seccion_singular = False
        self.previa = None
        self.sumilla_tomada = None
        self.listando = False
        self.reabierta = False

    def leer(self, lineas):
        lineas = list(lineas)
        self.reincorporaciones = self.buscar_reincorporaciones(lineas)
        self.reincorporaciones_leidas = set()
        for numero, cruda in lineas:
            texto = g.compactar(cruda)
            if not texto or self.es_editorial(cruda, texto):
                continue
            self.leer_linea(numero, texto)
        self.volcar_previa()
        self.revisar_bloque_abierto()
        self.cerrar_unidad(None)
        for derogacion in self.bloques_derogados:
            self.cerrar_ruta(*derogacion)
        self.fechar_parrafos()
        self.revisar_versiones()
        self.revisar_publicaciones()
        for unidad, linea, anotacion in self.derogaciones_anunciadas.values():
            self.pendientes.append(Pendiente(unidad, linea, "derogación anunciada en el encabezado sin su anotación final", anotacion))
        if self.resoluciones:
            raise ValueError(f"resoluciones de revisión sin anotación en la captura: {sorted(self.resoluciones)}")
        if self.incorporacion:
            raise ValueError(f"incorporación sin cierre: {self.incorporacion.fin}")
        if ajenas := set(self.comienzos) - set(self.unidades):
            raise ValueError(f"fechas de inicio de unidades que la norma no contiene: {sorted(ajenas)}")
        return Norma(list(self.unidades.values()), self.pendientes, self.anotaciones, self.cambios)

    def revisar_bloque_abierto(self):
        """Sin la comilla de cierre, el resto de la ley toma la fecha de la norma que incorporó el bloque."""
        for cita in self.citas:
            if cita.ambito == "bloque" and cita.acto is not None:
                self.pendiente(None, "bloque incorporado sin comillas de cierre", cita.acto.id)

    def buscar_reincorporaciones(self, lineas):
        reincorporaciones = {}
        inicio = None
        for numero, renglon in lineas:
            texto = g.compactar(renglon)
            if g.numero_de_articulo(texto) or g.NIVEL.match(texto):
                inicio = numero if g.APERTURA.match(texto) else None
            nota = g.ANOTACION.match(texto)
            if inicio is None or nota is None:
                continue
            cambio = g.CAMBIO.match(nota[2])
            if cambio and cambio[1].lower() == "artículo" and cambio[3].lower() == "incorporad":
                acto = g.leer_acto(nota[2], self.vigencias)
                if acto and acto.fechado and acto.id in self.actos:
                    reincorporaciones[inicio] = (numero, acto)
                inicio = None
        return reincorporaciones

    def revisar_publicaciones(self):
        primeras = {}
        for cambio in self.cambios:
            primera = primeras.setdefault(cambio.acto.id, cambio)
            if primera.acto.publicacion != cambio.acto.publicacion:
                motivo = "la misma norma figura con dos fechas de publicación"
                detalle = f"{cambio.acto.id}: {primera.acto.publicacion} en {primera.linea}, {cambio.acto.publicacion} en {cambio.linea}"
                self.pendientes.append(Pendiente(cambio.unidad, cambio.linea, motivo, detalle))

    def es_editorial(self, cruda, texto):
        if g.ROTULO_EDITORIAL.match(texto):
            self.listando = True
            return True
        if self.listando and self.sigue_la_lista(cruda, texto):
            return True
        self.listando = False
        return False

    def sigue_la_lista(self, cruda, texto):
        if g.RENGLON_DE_LISTA.match(cruda):
            return True
        return not g.empieza_un_parrafo(texto) and (g.CITA_DE_NORMA.match(texto) or g.continua_una_cita(texto))

    def leer_linea(self, numero, texto):
        if numero in self.incorporaciones:
            self.volcar_previa()
            if self.incorporacion:
                raise ValueError(f"incorporaciones superpuestas: {numero}")
            self.incorporacion = self.incorporaciones[numero]
        anotacion = g.ANOTACION.match(texto)
        if anotacion and not g.es_inciso_entre_parentesis(anotacion[1], anotacion[2]):
            self.volcar_previa()
            if self.incorporacion and numero == self.incorporacion.fin:
                self.terminar_incorporacion(numero, anotacion[2])
                return
            self.leer_anotacion(numero, anotacion[1].replace(" ", ""), anotacion[2])
            return

        if self.leer_encabezado(numero, texto):
            return
        self.volcar_previa()
        self.previa = (numero, texto)
        if self.espera is not None or numero in self.sin_punto_final:
            self.volcar_previa()

    def terminar_incorporacion(self, numero, texto):
        incorporacion = self.incorporacion
        self.incorporacion = None
        self.anotaciones += 1
        for clave in dict.fromkeys(incorporacion.unidades):
            unidad = self.unidades[clave]
            unidad.notas.append(Nota(numero, texto, incorporacion.acto.id))
            self.cambios.append(Cambio(clave, numero, "incorporad", incorporacion.acto))

    def volcar_previa(self):
        if self.previa is not None:
            numero, texto = self.previa
            self.previa = None
            self.agregar(numero, texto)

    def tomar_sumilla(self):
        self.sumilla_tomada = None
        if self.previa is None:
            return ""
        texto = g.sin_aclaraciones(self.previa[1])
        if self.falta_el_nombre_del_nivel() or self.falta_el_texto_del_articulo() or not g.es_rotulo(texto):
            self.volcar_previa()
            return ""
        self.sumilla_tomada, self.previa = self.previa, None
        if self.sumilla_tomada[0] in self.rotulos:
            self.sumilla_tomada = None
            return ""
        return texto

    def falta_el_nombre_del_nivel(self):
        return self.actual is not None and self.actual.clase == "nivel" and not self.vivos()

    def falta_el_texto_del_articulo(self):
        """Tras el título de un artículo sin párrafos viene su texto, aunque la publicación omita el punto final."""
        return self.actual is not None and self.actual.clase in ("articulo", "disposicion") and not self.actual.parrafos

    def leer_encabezado(self, numero, texto):
        sin_marcas, _ = g.separar_marcas(g.sin_rectificacion(texto))
        if numero in self.anexos:
            self.volcar_previa()
            self.ruta, self.seccion = {}, None
            self.abrir(self.anexos[numero], "anexo", numero, g.separar_comillas(sin_marcas)[0], cita=g.APERTURA.match(texto))
            return True
        if self.actual is not None and self.actual.clase == "anexo":
            return self.sustituir_anexo(numero, sin_marcas) or self.titular_anexo(sin_marcas)
        if sin_marcas in self.secciones and self.espera is None:
            self.volcar_previa()
            self.seccion = None
            self.abrir(self.secciones[sin_marcas], "seccion", numero, sin_marcas)
            return True
        if numero in self.citados:
            return False

        disposiciones = g.SECCION_DE_DISPOSICIONES.match(sin_marcas)
        titula_un_nivel = self.previa is None and self.falta_el_nombre_del_nivel()
        if disposiciones and self.espera is None and not titula_un_nivel:
            self.volcar_previa()
            self.empezar_seccion(disposiciones)
            self.actual = None
            return True

        nivel = g.NIVEL.match(sin_marcas) or g.NIVEL_SUELTO.match(sin_marcas)
        if nivel and self.espera is not None and self.espera.ambito == "bloque" and g.APERTURA.match(texto):
            self.sustituir_bloque(nivel)
        if nivel and self.espera is None:
            self.volcar_previa()
            self.abrir_nivel(numero, texto, nivel)
            _, abre, cierra = g.separar_comillas(sin_marcas)
            if abre and cierra and self.citas:
                # La norma reescribe solo el encabezado: los artículos que siguen conservan su origen.
                self.citas.pop()
            return True

        articulo = g.numero_de_articulo(texto)
        if articulo:
            self.leer_articulo(numero, texto, articulo)
            return True

        titulada = g.DISPOSICION_TITULADA.match(sin_marcas)
        if titulada and not self.es_rotulo_de_otra_norma(titulada[2]):
            self.leer_disposicion_titulada(numero, texto, titulada)
            return True

        if self.seccion is None and self.espera is None and g.DISPOSICION.match(texto):
            self.empezar_seccion_del_nivel()
        disposicion = g.DISPOSICION.match(texto) if self.seccion else None
        if disposicion and self.espera is None:
            sumilla = self.tomar_sumilla()
            clave = f"{self.seccion}-{g.identificador(disposicion[1])}"
            if numero in self.repetidos:
                clave += "-repetido"
            self.abrir(clave, "disposicion", numero, disposicion[0].strip(' "“'), sumilla, g.APERTURA.match(texto))
            self.agregar_resto(numero, texto, disposicion.end())
            return True
        if disposicion and self.sustituye_la_disposicion(disposicion[1]):
            self.agregar(numero, texto[: disposicion.start(1)] + texto[disposicion.end():])
            self.reconocer_sumilla()
            return True
        return False

    def sustituir_anexo(self, numero, texto):
        """El texto nuevo de un anexo repite su encabezado, que no es parte del texto."""
        encabezado, abre, _ = g.separar_comillas(texto)
        if self.espera is None or not abre or g.identificador(encabezado) != g.identificador(self.actual.encabezado):
            return False
        self.agregar(numero, texto[: texto.index(encabezado)])
        return True

    def titular_anexo(self, texto):
        """Un anexo solo tiene título y párrafos: sus capítulos y numerales no son unidades de la ley."""
        sin_empezar = self.previa is None and not self.actual.parrafos and not self.actual.sumilla
        if not sin_empezar or self.espera is not None or not g.es_rotulo(texto):
            return False
        self.actual.sumilla = texto
        return True

    def sustituye_la_disposicion(self, ordinal):
        """El texto nuevo de una disposición repite su ordinal, que no es parte del texto."""
        return self.espera is not None and self.actual is not None and self.actual.id.endswith(f"-{g.identificador(ordinal)}")

    def empezar_seccion(self, disposiciones):
        nombre = g.identificador(disposiciones[1])
        self.seccion = nombre.replace("disposiciones-", "").replace("disposicion-", "")
        self.seccion_singular = not nombre.startswith("disposiciones-")
        self.ruta = {}

    def empezar_seccion_del_nivel(self):
        """«CAPÍTULO VII, DISPOSICIONES TRANSITORIAS» puede contener artículos: solo su primera disposición abre la sección."""
        if self.previa is not None:
            nombre = self.previa[1]
        elif self.actual is not None and self.actual.clase == "nivel" and self.vivos():
            nombre = self.vivos()[-1].texto
        else:
            return
        disposiciones = g.SECCION_DE_DISPOSICIONES.match(nombre)
        if disposiciones:
            self.volcar_previa()
            self.empezar_seccion(disposiciones)

    def es_rotulo_de_otra_norma(self, clase):
        """Las disposiciones modificatorias transcriben rótulos ajenos, salvo los que dicen «Disposición Modificatoria»."""
        return "modificatorias" in (self.seccion or "") and "modificatoria" not in clase.lower()

    def leer_disposicion_titulada(self, numero, texto, titulada):
        ordinal = g.identificador(titulada[1])
        if self.sustituye_la_disposicion(ordinal):
            self.agregar(numero, texto[: titulada.start(1)] + texto[titulada.end():])
            return

        sumilla = self.tomar_sumilla()
        self.seccion = "-".join(g.PLURAL_DE_DISPOSICION.get(clase, clase) for clase in titulada[2].lower().split())
        self.abrir(f"{self.seccion}-{ordinal}", "disposicion", numero, titulada[1], sumilla, g.APERTURA.match(texto))
        self.agregar_resto(numero, texto, titulada.end())

    def abrir_disposicion_unica(self, numero):
        """«DISPOSICIÓN FINAL» es a la vez el título de la sección y el rótulo de su única unidad cuando no la numera."""
        clave = self.seccion
        self.seccion = clave.removesuffix("-unica")
        self.abrir(clave, "disposicion", numero, "Única")

    def abrir_disposiciones_sin_ordinal(self, numero):
        """Bajo «DISPOSICIONES FINALES», los párrafos sueltos o con numerales arábigos forman una sola unidad."""
        self.abrir(self.seccion, "disposicion", numero, "")

    def sustituir_bloque(self, nivel):
        espera, self.espera = self.espera, None
        self.cerrar_bloque(nivel, espera.linea, espera.acto)
        self.abrir_cita(espera.acto, "bloque")

    def cerrar_bloque(self, nivel, linea, acto, verbo=BLOQUE_SUSTITUIDO):
        self.cerrar_ruta(tuple(self.ruta_de_nivel(nivel).items()), linea, acto, verbo)

    def cerrar_ruta(self, ruta, linea, acto, verbo):
        self.derogaciones_anunciadas.pop(ruta, None)
        for unidad in self.unidades.values():
            if unidad.ruta[: len(ruta)] != ruta:
                continue
            aplicable = self.acto_de_la_unidad(acto, unidad.id)
            sustituidos = [p for p in unidad.parrafos if p.hasta is None and p.desde <= aplicable.desde]
            for parrafo in sustituidos:
                parrafo.hasta, parrafo.acto_fin = aplicable.desde, aplicable.id
            if sustituidos:
                self.cambios.append(Cambio(unidad.id, linea, verbo, aplicable))

    def acto_de_la_unidad(self, acto, unidad):
        """El acto con la fecha que su norma fija solo para esa unidad, si fija alguna."""
        vigencia = self.actos.get(acto.id, {}).get("vigencia", {})
        for clausula in (vigencia, *vigencia.get("aparte", ())):
            if unidad in clausula.get("unidades", ()) and not clausula.keys() & {"parrafo", "derogado"}:
                return replace(acto, desde=clausula["desde"], fechado=True)
        return acto

    def fechar_parrafos(self):
        """Fecha los párrafos que su norma pone en vigor o deroga otro día que el resto del artículo."""
        for unidad in self.unidades.values():
            for clave in {acto for parrafo in unidad.parrafos for acto in (parrafo.acto, parrafo.acto_fin)}:
                for clausula in self.actos.get(clave, {}).get("vigencia", {}).get("aparte", ()):
                    if unidad.id not in clausula.get("unidades", ()):
                        continue
                    if "parrafo" in clausula:
                        diferir(unidad, clave, clausula)
                    if "derogado" in clausula:
                        fechar_derogacion(unidad, clave, clausula)

    def clase_de_nivel(self, nivel):
        return g.identificador(nivel[1]).replace("sub-capitulo", "subcapitulo")

    def ruta_de_nivel(self, nivel):
        clase = self.clase_de_nivel(nivel)
        superiores = list(self.ruta)
        # El título preliminar precede a la primera sección: no la contiene.
        tras_el_preliminar = clase == "seccion" and self.ruta.get("titulo") == "preliminar"
        if clase == "libro" or tras_el_preliminar:
            superiores = []
        elif clase in superiores:
            superiores = superiores[: superiores.index(clase)]
        return {superior: self.ruta[superior] for superior in superiores} | {clase: g.identificador(nivel[2])}

    def abrir_nivel(self, numero, texto, nivel):
        self.bloque_incorporado = None
        self.ruta = self.ruta_de_nivel(nivel)
        if numero in self.repetidos:
            self.ruta[self.clase_de_nivel(nivel)] += "-repetido"
        self.seccion = None
        clave = "-".join(f"{k}-{v}" for k, v in self.ruta.items())
        self.abrir(clave, "nivel", numero, f"{nivel[1]} {nivel[2]}", cita=g.APERTURA.match(texto))
        if nivel[3]:
            self.agregar(numero, nivel[3] + texto[len(g.separar_marcas(texto)[0]):])

    def leer_articulo(self, numero, texto, articulo):
        sumilla = self.tomar_sumilla()
        inicio = g.ARTICULO.match(texto).end()
        clave = self.clave_articulo(articulo)
        if numero in self.repetidos:
            clave += "-repetido"
        mismo = self.actual is not None and self.actual.id == clave
        citado = g.APERTURA.match(texto) or g.APERTURA.match(sumilla)
        if mismo and self.espera is None and self.anuncio and citado and not self.citas:
            self.cumplir_anuncio("unidad")
        if mismo and self.espera is not None:
            if citado and self.espera.ambito == "extremo":
                self.espera = replace(self.espera, ambito="parrafo")
            self.agregar(numero, texto, inicio)
            self.reconocer_sumilla()
            return
        if mismo and self.citas:
            self.reconocer_sumilla()
            self.agregar(numero, texto, inicio)
            return

        reincorporacion = self.reincorporaciones.get(numero) if mismo and not self.vivos() else None
        if reincorporacion:
            acto = self.acto_de_la_unidad(reincorporacion[1], clave)
        else:
            acto = self.renumerar_unico(clave) if citado else None
        self.abrir(clave, "articulo", numero, f"{g.denominacion(texto)} {articulo}", sumilla, citado, acto)
        if reincorporacion:
            self.reincorporaciones_leidas.add(reincorporacion[0])
        self.agregar_resto(numero, texto, inicio)

    def renumerar_unico(self, clave):
        """La ley que agrega artículos a una norma de artículo único publica ese texto como artículo 1."""
        if clave != "1" or self.actual is None or self.actual.id != "unico":
            return None
        if self.espera is None or self.espera.ambito != "unidad":
            return None
        espera, self.espera = self.espera, None
        self.cerrar(espera, None)
        return espera.acto

    def reconocer_sumilla(self):
        ultimo = self.actual.parrafos[-1]
        if self.citas and ultimo.cita == self.citas[-1].numero and self.es_titulo_de_la_unidad(ultimo.texto):
            ultimo.texto = ultimo.texto.removesuffix("-").rstrip(" .")
            ultimo.es_sumilla = True

    def es_titulo_de_la_unidad(self, texto):
        return g.es_rotulo(texto, maximo=300 if self.actual.clase == "articulo" else 220)

    def clave_articulo(self, articulo):
        articulo = articulo.translate(g.SIN_TILDE)
        if self.seccion:
            return f"{self.seccion}-articulo-{articulo}"
        if articulo.isalpha() and self.ruta.get("titulo") == "preliminar":
            return f"TP-{articulo}"
        return articulo

    def agregar_resto(self, numero, texto, inicio):
        resto = texto[inicio:]
        sin_marcas, marcas = g.separar_marcas(g.sin_aclaraciones(resto))
        if not sin_marcas or marcas or numero in self.sin_punto_final or not self.es_titulo_de_la_unidad(sin_marcas):
            if resto:
                self.agregar(numero, resto)
            return

        sumilla = g.ANTES_DEL_TITULO.sub("", g.separar_comillas(sin_marcas)[0]).removesuffix("-").rstrip(" .")
        if self.actual.sumilla:
            self.revisar_sumilla_tomada()
            desde, acto = self.origen()
            cita = self.citas[-1].numero if self.citas else 0
            self.actual.parrafos.append(Parrafo(sumilla, desde, acto, cita=cita, es_sumilla=True, linea=numero))
        else:
            self.actual.sumilla = sumilla

    def revisar_sumilla_tomada(self):
        """El artículo trae su título en su propia línea: la línea anterior nombra una sección o es texto del artículo previo."""
        if self.sumilla_tomada is None:
            return
        numero, texto = self.sumilla_tomada
        if numero not in self.rotulos and not g.ROTULO_DE_SECCION.match(texto):
            self.pendiente(numero, "línea sin punto final antes de un artículo que ya trae su título", texto)

    def abrir(self, clave, clase, linea, encabezado, sumilla="", cita=None, acto=None):
        self.cerrar_unidad(linea)
        self.olvidar_anuncio(clave)
        ruta = tuple(self.ruta.items())
        if clave in self.unidades:
            self.reabrir(self.unidades[clave], linea, sumilla, ruta)
        else:
            self.actual = Unidad(clave, clase, linea, ruta, self.seccion, encabezado, g.separar_comillas(sumilla)[0])
            self.unidades[clave] = self.actual
        if self.incorporacion:
            self.incorporacion.unidades.append(clave)
        if cita:
            self.abrir_cita(acto)
        if acto and sumilla:
            parrafo = self.actual.parrafos[-1]
            parrafo.desde, parrafo.acto = acto.desde, acto.id

    def reabrir(self, unidad, linea, sumilla, ruta):
        self.actual = unidad
        self.reabierta = True
        unidad.ruta = ruta
        if self.vivos() and self.origen()[1] != SIN_FECHAR:
            self.pendiente(linea, "texto repetido sin cambio que lo explique", unidad.encabezado)
        if sumilla:
            texto, _, _ = g.separar_comillas(sumilla)
            desde, acto = self.origen()
            self.actual.parrafos.append(Parrafo(texto, desde, acto, es_sumilla=True, linea=linea))

    def cerrar_unidad(self, linea):
        if self.espera is not None:
            self.pendiente(self.espera.linea, "la captura anuncia un texto que no contiene", self.espera.anotacion)
            self.espera = None
        while self.citas and self.citas[-1].ambito != "bloque":
            cita = self.citas.pop()
            if cita.acto is not None and cita.ambito != "unidad":
                self.pendiente(linea, "comillas sin cierre en el texto incorporado", cita.acto.id)
        if self.apartados:
            self.reponer()
        self.descartar_sin_fecha(linea)
        self.revisar_origen()

    def cumplir_anuncio(self, ambito):
        """El texto anunciado llegó. Hasta aquí la anotación era una nota, porque no nombra un cambio conocido."""
        anuncio, self.anuncio = self.anuncio, None
        self.espera = replace(anuncio, ambito=ambito)
        self.cambios.append(Cambio(self.actual.id, anuncio.linea, ANUNCIADO, anuncio.acto, anuncio.anotacion))

    def olvidar_anuncio(self, clave):
        """Un texto anunciado y no reconocido es de su artículo: no puede pasar al siguiente."""
        if self.actual is not None and self.actual.id != clave:
            self.anuncio = None

    def revisar_origen(self):
        if self.edicion or self.actual is None or not ARTICULO_AGREGADO.match(self.actual.id):
            return
        if any(p.acto == self.acto_base for p in self.actual.parrafos):
            self.pendiente(self.actual.linea, "artículo con letra sin norma que lo incorpore", self.actual.encabezado)

    def revisar_versiones(self):
        for unidad in self.unidades.values():
            for version in versiones(unidad):
                motivo = self.incoherencia(unidad, version)
                if motivo:
                    detalle = f"{unidad.encabezado}, texto vigente desde {version['desde']}"
                    self.pendientes.append(Pendiente(unidad.id, unidad.linea, motivo, detalle))
                    break

    def incoherencia(self, unidad, version):
        parrafos = [p for p in parrafos_en(unidad, version["desde"]) if not p.es_sumilla and not g.CREDITO.match(p.texto)]
        if unidad.linea not in self.cuadros:
            if self.repite_un_parrafo(parrafos):
                return "versión con un párrafo repetido"
            if self.repite_un_numeral([p.texto for p in parrafos if not p.dentro_de_numeral]):
                return "versión con un numeral repetido"
        if not parrafos and any(p.desde > version["desde"] for p in unidad.parrafos) and not self.derogacion_registrada(unidad, version):
            return "intervalo sin texto vigente"
        return None

    @staticmethod
    def repite_un_numeral(textos):
        """Dentro del numeral 1, un párrafo que termina en dos puntos abre otra lista. Su «1.» no repite el primero."""
        anterior, abre_lista = None, False
        for texto in textos:
            etiqueta = g.etiqueta(texto) or ""
            if not etiqueta.isdigit():
                abre_lista = texto.endswith(":")
                continue

            if etiqueta == anterior and not (etiqueta == "1" and abre_lista):
                return True
            anterior, abre_lista = etiqueta, False
        return False

    def repite_un_parrafo(self, parrafos):
        """La ley puede repetir un inciso en dos listas, o un párrafo bajo dos incisos.

        No puede repetir un párrafo dentro del mismo inciso. Si las copias son de
        normas distintas, falta cerrar la anterior. Los puntos suspensivos marcan
        lo que una cita omite y se repiten.
        """
        vistos, actos = set(), {}
        lista, inciso = ("", ""), ""
        for parrafo in parrafos:
            texto = parrafo.texto
            if g.PARRAFO_OMITIDO.fullmatch(texto):
                continue

            rotulado = g.etiqueta(texto) is not None
            copia = texto, parrafo.cita if parrafo.dentro_de_numeral else 0, lista if rotulado else inciso
            acto = actos.setdefault(copia[:2], parrafo.acto)
            if copia in vistos or not rotulado and acto != parrafo.acto:
                return True

            vistos.add(copia)
            if texto.endswith(":"):
                lista = texto, inciso
            if rotulado:
                inciso = texto
        return False

    def derogacion_registrada(self, unidad, version):
        return any(
            cambio.unidad == unidad.id and cambio.acto.desde == version["desde"]
            and (cambio.verbo in {BLOQUE_SUSTITUIDO, *ANULA} or self.deroga(cambio) or self.se_reincorpora(cambio))
            for cambio in self.cambios
        )

    def se_reincorpora(self, derogacion):
        """Una ley posterior incorpora otra vez el artículo, así que el intervalo sin texto es real."""
        return derogacion.verbo == "derogad" and any(
            cambio.unidad == derogacion.unidad and cambio.linea in self.reincorporaciones_leidas for cambio in self.cambios
        )

    def deroga(self, cambio):
        return cambio.verbo == "derogad" and self.actos.get(cambio.acto.id, {}).get("clase") == "derogación"

    def descartar_sin_fecha(self, linea):
        if self.actual is None:
            self.reabierta = False
            return
        sueltos = [p for p in self.actual.parrafos if p.acto == SIN_FECHAR]
        if sueltos:
            self.actual.parrafos = [p for p in self.actual.parrafos if p.acto != SIN_FECHAR]
            self.pendiente(sueltos[0].linea, "texto repetido sin norma que lo incorpore", sueltos[0].texto)
        self.reabierta = False

    def abrir_cita(self, acto, ambito="unidad", con_comillas=True):
        self.total_citas += 1
        self.citas.append(Cita(self.total_citas, acto, ambito, con_comillas))

    def abrir_comillas(self, texto, cierra):
        """Unas comillas abren las de la cita que las esperaba, o un texto citado dentro de otro.

        Un párrafo que solo empieza con un término entre comillas no cita nada.
        """
        if self.citas and not self.citas[-1].con_comillas:
            self.citas[-1].con_comillas = True
        elif not self.citas or cierra or len(g.COMILLAS.findall(texto)) % 2:
            self.abrir_cita(None)

    def pendiente(self, linea, motivo, anotacion, estado=POR_REVISAR):
        unidad = self.actual.id if self.actual else "encabezado"
        self.pendientes.append(Pendiente(unidad, linea, motivo, anotacion[:500], estado))

    def origen(self):
        for cita in reversed(self.citas):
            if cita.acto is not None:
                acto = self.acto_de_la_unidad(cita.acto, self.actual.id) if cita.ambito == "bloque" else cita.acto
                return acto.desde, acto.id
        if self.incorporacion and (self.reabierta or self.actual.ultimo_total is None):
            acto = self.incorporacion.acto
            return acto.desde, acto.id
        comienzo = self.comienzos.get(self.actual.id, self.base)
        if self.reabierta:
            return comienzo, SIN_FECHAR
        if self.actual.ultimo_total is not None:
            return self.actual.ultimo_total.desde, self.actual.ultimo_total.id
        return comienzo, self.acto_base

    def agregar(self, numero, crudo, inicio=0):
        if self.actual is None and self.seccion:
            if self.seccion_singular:
                self.abrir_disposicion_unica(numero)
            else:
                self.abrir_disposiciones_sin_ordinal(numero)
        if self.actual is None:
            self.pendiente(numero, "texto fuera de toda unidad", crudo)
            return
        texto, marcas = g.separar_marcas(self.separar_rectificacion(numero, crudo))
        cuerpo, abre, cierra = g.separar_comillas(g.LLAMADA_INTERCALADA.sub("", texto))
        if inicio:
            cuerpo = g.ARTICULO.sub("", cuerpo)

        if self.anuncio and self.espera is None and abre and not self.citas and g.etiqueta(cuerpo):
            self.cumplir_anuncio("etiqueta")
        dentro_de_numeral = bool(self.citas and self.citas[-1].ambito == "numeral-citado")
        if self.espera is not None:
            cuerpo = self.empezar_sustitucion(cuerpo, abre)
        elif self.actual.clase == "disposicion" and g.NUMERAL_CON_CITA.match(texto):
            self.abrir_cita(None, "numeral-citado")
        elif abre:
            self.abrir_comillas(texto, cierra)

        if cuerpo:
            if self.citas and self.citas[-1].ambito == "vigencia-pendiente":
                if cierra:
                    self.citas.pop()
                return
            desde, acto = self.origen()
            cita = self.citas[-1].numero if self.citas else 0
            ambito = self.citas[-1].ambito if self.citas else None
            es_sumilla = ambito in {"epigrafe", "epigrafe-y-parrafo"}
            if es_sumilla:
                cuerpo = cuerpo.removesuffix("-").rstrip(" .")
            if ambito == "epigrafe":
                cierra = True
            elif ambito == "epigrafe-y-parrafo":
                self.citas[-1].ambito = "parrafo"
            self.actual.parrafos.append(
                Parrafo(cuerpo, desde, acto, marcas=marcas, cita=cita, linea=numero,
                        es_sumilla=es_sumilla, dentro_de_numeral=dentro_de_numeral, abre_cita=bool(abre))
            )
        elif marcas and self.actual.parrafos:
            self.actual.parrafos[-1].marcas += marcas
        if cierra and self.citas:
            self.citas.pop()
            self.reponer()

    def separar_rectificacion(self, numero, texto):
        texto = g.FIN_DE_NOTA_PEGADA.sub(" ", g.MARCADOR_DE_ENLACE.sub("", texto))
        hallazgo = g.rectificacion(texto)
        if hallazgo:
            self.actual.notas.append(Nota(numero, hallazgo[1], None))
        return g.sin_aclaraciones(texto)

    def empezar_sustitucion(self, cuerpo, abre):
        espera, self.espera = self.espera, None
        if not espera.anunciado and not abre:
            self.pendiente(espera.linea, "modificación sin el texto nuevo", espera.anotacion)
            return cuerpo
        if espera.ambito == "vigencia-pendiente":
            self.abrir_cita(espera.acto, espera.ambito)
            return cuerpo
        if not espera.sustituye and self.repite_numeral(cuerpo):
            espera = replace(espera, ambito="etiqueta", sustituye=True)
        if espera.ambito == "extremo" and self.reescribe_el_parrafo(espera, cuerpo):
            espera = replace(espera, ambito="parrafo")
        if espera.sustituye:
            self.cerrar(espera, g.etiqueta(cuerpo), cuerpo)
            if espera.ambito == "unidad":
                self.actual.ultimo_total = espera.acto
        if espera.ambito == "bloque":
            self.abrir_cita(espera.acto, "bloque", con_comillas=abre)
            return cuerpo
        self.abrir_cita(espera.acto, espera.ambito, con_comillas=abre)
        nivel = g.NIVEL.match(cuerpo.upper()) if self.actual.clase == "nivel" else None
        return g.compactar(cuerpo[nivel.start(3):]) if nivel else cuerpo

    def repite_numeral(self, cuerpo):
        etiqueta = g.etiqueta(cuerpo)
        comienzo = cuerpo.split()[:5]
        return etiqueta is not None and any(p.texto.split()[:5] == comienzo for p in self.vivos())

    def reescribe_el_parrafo(self, espera, cuerpo):
        """Un «extremo» puede ser el párrafo entero: el texto nuevo empieza igual y no lleva puntos suspensivos."""
        vivos = self.vivos()
        if not vivos or espera.marca not in vivos[-1].marcas or g.OMISION.search(cuerpo):
            return False
        if g.DEFINICION.match(espera.anotacion):
            return g.palabras(cuerpo)[:3] == g.palabras(vivos[-1].texto)[:3]
        return cuerpo.split()[:5] == vivos[-1].texto.split()[:5]

    def leer_anotacion(self, numero, marca, texto):
        self.anotaciones += 1
        texto = g.compactar(g.ACLARACION_EN_ANOTACION.sub(" ", texto))
        acto = self.con_comienzo_propio(g.leer_acto(texto, self.vigencias))
        fallo = g.INCONSTITUCIONAL.search(texto)
        cambio = g.CAMBIO.match(self.con_unidad_al_comienzo(texto))
        delimitado = self.actual is not None and (self.actual.id, texto) in self.resoluciones

        if g.BLOQUE_VIGENTE.match(texto) and acto:
            self.abrir_bloque_vigente(numero, texto, acto)
        elif g.BLOQUE_REEMPLAZADO.match(texto) and self.actual is not None:
            self.actual.notas.append(Nota(numero, texto, acto.id if acto else None))
        elif fallo and acto and not delimitado:
            self.anular(numero, texto, acto, fallo[1])
        elif cambio is None:
            self.anotar(numero, marca, texto, acto)
        elif acto is None:
            self.pendiente(numero, "cambio sin norma o fecha de publicación legible", texto)
        elif self.actual is None:
            self.pendiente(numero, "cambio anotado fuera de un artículo", texto)
        else:
            self.cambiar(numero, marca, texto, acto, cambio)

    def con_unidad_al_comienzo(self, texto):
        en_un_articulo = self.actual is not None and self.actual.clase == "articulo"
        if en_un_articulo and g.DEROGADO_SIN_UNIDAD.match(texto):
            return f"Artículo {texto}"
        if self.actual is not None and self.actual.clase == "anexo":
            return g.ANEXO_COMPLETO.sub(r"\1Texto", texto)
        texto = g.CAMBIO_TRAS_LA_VIGENCIA.sub(r"\2 \1 ", texto)
        return g.PARTICIPIO_ANTEPUESTO.sub(r"\2 \1 ", texto)

    def abrir_bloque_vigente(self, numero, texto, acto):
        self.cerrar_unidad(numero)
        self.cerrar_bloque(g.NIVEL.match(texto), numero, acto)
        self.actual = Unidad("bloque", "nivel", numero)
        self.abrir_cita(acto, "bloque")
        self.cambios.append(Cambio("bloque", numero, BLOQUE_SUSTITUIDO, acto))

    def anotar(self, numero, marca, texto, acto):
        if self.actual is not None:
            self.actual.notas.append(Nota(numero, texto, acto.id if acto else None))
            traslado = g.REUBICACION_EN_DESTINO.search(texto)
            if traslado and traslado[1].upper() == self.actual.id and acto and acto.fechado and acto.id in self.actos:
                self.fechar_reubicacion(numero, acto)
            resolucion = self.tomar_resolucion(texto)
            if resolucion:
                self.resolver_mencion(resolucion, numero, marca, texto, acto)
                return
        interpreta = acto and self.actual and self.vivos() and g.INTERPRETACION.search(texto)
        if acto and acto.fechado and self.actual and g.FALLO_QUE_REDACTA.search(texto):
            self.cambios.append(Cambio(self.actual.id, numero, INCONSTITUCIONAL, acto, texto))
            self.espera = Espera(acto, "unidad", marca, texto, numero, True)
            return
        if g.FALLO_EN_UNA_MENCION.search(texto) and not interpreta:
            self.pendiente(numero, FALLO_SIN_DELIMITAR, texto)
            return
        if acto and self.actual and self.actual.clase == "nivel" and g.DEROGACION_DEL_NIVEL.match(texto):
            self.derogaciones_anunciadas[tuple(self.ruta.items())] = (self.actual.id, numero, texto)
            return
        if acto and g.ANUNCIA_TEXTO.search(texto):
            self.anuncio = Espera(acto, "unidad", marca, texto, numero, True)
        if not g.NOTA.match(texto):
            self.pendiente(numero, "anotación sin forma reconocida", texto)
        elif interpreta:
            self.actual.interpretaciones.append(Interpretacion(self.vivos()[-1], acto.desde, texto))
        elif g.CAMBIO_ANUNCIADO.search(texto) and not g.ANUNCIA_TEXTO.search(texto):
            self.pendiente(numero, "modificación anunciada sin su texto", texto)

    def tomar_resolucion(self, anotacion):
        """Las anotaciones idénticas de una unidad toman sus decisiones en el orden de la captura."""
        clave = (self.actual.id, anotacion)
        siguientes = self.resoluciones.get(clave)
        if not siguientes:
            return None
        resolucion = siguientes.pop(0)
        if not siguientes:
            del self.resoluciones[clave]
        return resolucion

    def resolver_mencion(self, resolucion, numero, marca, texto, acto):
        if resolucion["accion"] == "sin-efecto":
            self.pendiente(numero, resolucion["motivo"], texto, SIN_EFECTO)
            return
        if resolucion["accion"] not in {"cerrar", "suprimir", "sustituir", "interpretar"}:
            raise ValueError(f"acción inválida para una mención: {resolucion['unidad']}")

        fallo = self.acto_registrado(resolucion["acto"]) if "acto" in resolucion else acto
        if resolucion["accion"] == "interpretar":
            leido = self.parrafo_vigente(resolucion, resolucion["parrafo"])
            self.actual.interpretaciones.append(Interpretacion(leido, fallo.desde, texto))
            return

        self.cambios.append(Cambio(self.actual.id, numero, INCONSTITUCIONAL, fallo, texto))
        if resolucion["accion"] == "suprimir":
            self.suprimir(resolucion, fallo)
        elif resolucion["accion"] == "sustituir":
            self.aplicar_resolucion(resolucion, Espera(fallo, "unidad", marca, texto, numero, True))
        else:
            self.cerrar_parrafos(resolucion, resolucion["parrafos"], fallo)

    def con_comienzo_propio(self, acto):
        if acto is None or self.actual is None:
            return acto
        return self.desde_que_rige_la_ley(self.acto_de_la_unidad(acto, self.actual.id))

    def desde_que_rige_la_ley(self, acto):
        """Un cambio publicado entre la publicación de la ley y su entrada en vigor rige cuando empieza la ley."""
        comienzo = self.comienzos.get(self.actual.id, self.base)
        if self.edicion or not acto.fechado or acto.desde >= comienzo:
            return acto
        return replace(acto, desde=comienzo)

    def acto_registrado(self, clave):
        return g.acto_registrado(clave, self.actos[clave]["publicacion"], self.vigencias.get(clave))

    def suprimir(self, resolucion, fallo):
        parrafo = self.parrafo_vigente(resolucion, resolucion["parrafo"])
        suprimir_expresiones(self.actual, parrafo, resolucion["expresiones"], fallo)

    def fechar_reubicacion(self, linea, acto):
        dia = acto.desde
        self.actual.parrafos[:] = [p for p in self.actual.parrafos if p.hasta is None or p.hasta > dia]
        for parrafo in self.actual.parrafos:
            if parrafo.desde < dia:
                parrafo.desde, parrafo.acto = dia, acto.id
        self.cambios[:] = [
            cambio for cambio in self.cambios
            if cambio.unidad != self.actual.id or cambio.acto.desde >= dia
        ]
        self.cambios.append(Cambio(self.actual.id, linea, "reubicado", acto))

    def cambiar(self, numero, marca, texto, acto, cambio):
        verbo = g.verbo(cambio)
        ambito = g.ambito(cambio[1])
        if ambito == "epigrafe" and self.actual.clase == "nivel":
            # Un título o capítulo no tiene más texto que su nombre.
            ambito = "unidad"
        if ambito == "epigrafe" and self.actual.parrafos:
            encabezado = self.actual.parrafos[-1]
            if encabezado.linea == self.actual.linea and marca in encabezado.marcas:
                encabezado.es_sumilla = True
        if ambito == "epigrafe" and g.EPIGRAFE_Y_PARRAFO.match(texto):
            ambito = "epigrafe-y-parrafo"
        reescrito = "unidad" if g.ARTICULO_COMPLETO.search(texto) else "etiqueta" if g.NUMERAL_COMPLETO.search(texto) else None
        ambito = reescrito or ambito
        anuncia = g.ANUNCIA_TEXTO.search(texto) is not None
        incorpora = verbo.startswith(("incorpor", "agreg", "adicion", "añad", "anad"))
        restituye = verbo.startswith("restitu")

        if not acto.fechado and g.VIGENCIA_POR_DECRETO.search(texto):
            espera = Espera(acto, "vigencia-pendiente", marca, texto, numero, False)
            self.cambios.append(Cambio(self.actual.id, numero, verbo, acto))
            resolucion = self.tomar_resolucion(texto)
            if resolucion:
                self.aplicar_resolucion(resolucion, espera)
                return
            if incorpora and ambito == "unidad" and not anuncia:
                self.aplazar_incorporacion(espera)
                self.pendiente(numero, "vigencia pendiente de la publicación del reglamento", texto, POR_REGLAMENTAR)
            else:
                self.pendiente(numero, "vigencia pendiente de la publicación del decreto supremo", texto, POR_REGLAMENTAR)
                if verbo != "derogad":
                    self.espera = espera
            return
        if not acto.fechado:
            self.pendiente(numero, "entrada en vigor sin fecha calculable: se cuenta desde el día siguiente a la publicación", texto)
        # Bajo el encabezado, la anotación precede a los artículos que cierra: la aplica «derogar_bloque» al final.
        tras_los_articulos = self.actual.clase != "nivel"
        if verbo == "derogad" and ambito == "bloque" and tras_los_articulos and acto.fechado and acto.id in self.actos:
            nivel = g.NIVEL.match((cambio[1] + cambio[2]).upper())
            citada = tuple(self.ruta_de_nivel(nivel).items()) if nivel else None
            if citada and tuple(self.ruta.items())[:len(citada)] == citada:
                self.cerrar_bloque(nivel, numero, acto, verbo)
                return
        if verbo == "derogad" and ambito == "bloque" and self.derogar_bloque(numero, texto, acto, cambio[1] + cambio[2]):
            return
        self.cambios.append(Cambio(self.actual.id, numero, verbo, acto, texto))
        if not verbo.startswith("derog") and g.DEROGADA_DESPUES.search(texto):
            self.pendiente(numero, "la norma del cambio fue derogada después: falta el fin de su texto", texto)
        if numero in self.reincorporaciones_leidas:
            return
        espera = Espera(acto, ambito, marca, texto, numero, reescrito is not None or not (incorpora or restituye))
        resolucion = self.tomar_resolucion(texto)
        if resolucion:
            self.aplicar_resolucion(resolucion, espera)
            return

        if verbo.startswith(("derog", "suprim", "reubic", "declar")):
            if ambito == "bloque" and self.derogada_por(acto):
                return
            citada = g.ETIQUETA_CITADA.search(cambio[2])
            self.cerrar(espera, citada[1].lower() if citada else None)
        elif anuncia:
            self.espera = espera
        elif incorpora and ambito == "bloque":
            self.incorporar_bloque(espera, cambio[1] + cambio[2])
        elif incorpora:
            self.fechar(espera, cambio[2])
        else:
            self.espera = replace(espera, anunciado=False)

    def derogar_bloque(self, linea, texto, acto, citado):
        """La anotación va bajo el encabezado del bloque o tras su último artículo: se aplica cuando ya se leyeron todos."""
        ruta = tuple(self.ruta.items())
        nivel = g.NIVEL.match(citado.upper())
        if nivel:
            citada = tuple(self.ruta_de_nivel(nivel).items())
        else:
            clases = list(self.ruta)
            clase = g.identificador(citado)
            citada = ruta[: clases.index(clase) + 1] if clase in clases else ()
        if not citada or ruta[: len(citada)] != citada:
            return False
        siguientes = self.resoluciones.get((self.actual.id, texto))
        if siguientes and siguientes[0]["accion"] == "cerrar":
            return False  # La norma deroga solo el encabezado y deja vigentes sus artículos.
        resolucion = self.tomar_resolucion(texto)
        if resolucion:
            if resolucion["accion"] not in {"sin-efecto", "por-reglamentar"}:
                raise ValueError(f"acción inválida para la derogación de un bloque: {resolucion['unidad']}")
            self.registrar_sin_aplicar(resolucion, linea, texto)
        elif not acto.fechado or acto.id not in self.actos:
            self.pendiente(linea, "derogación de un bloque por una norma sin registrar en catalogo/actos", texto)
        else:
            self.bloques_derogados.append((citada, linea, acto, "derogad"))
        return True

    def derogada_por(self, acto):
        """La norma que deroga un bloque puede derogar también, en otra anotación, un artículo suyo."""
        parrafos = self.actual.parrafos
        return bool(parrafos) and not self.vivos() and parrafos[-1].acto_fin == acto.id

    def aplazar_incorporacion(self, espera):
        unidad = self.actual
        texto = unidad.parrafos[-1] if unidad.parrafos else None
        if not texto or not texto.cita or espera.marca not in texto.marcas:
            raise ValueError(f"incorporación pendiente sin bloque citado: {espera.linea}")

        unidad.parrafos[:] = [p for p in unidad.parrafos if p.cita != texto.cita]
        unidad.incorporacion_pendiente = espera.acto.id

    def incorporar_bloque(self, espera, encabezado):
        nivel = g.NIVEL.match(encabezado.upper())
        ruta = tuple(self.ruta_de_nivel(nivel).items()) if nivel else None
        if " " not in encabezado and next(reversed(self.ruta), None) == g.identificador(encabezado):
            ruta = tuple(self.ruta.items())
        if ruta == self.actual.ruta and self.actual.clase == "nivel":
            if self.citas and self.citas[-1].acto is None:
                cita = self.citas[-1]
                cita.acto, cita.ambito = espera.acto, "bloque"
                self.fechar(espera, "")
                self.bloque_incorporado = (ruta, espera.acto)
                return
            if not self.citas and self.actual.parrafos and self.actual.parrafos[-1].cita:
                self.fechar(espera, "")
                return
        if (ruta, espera.acto) != self.bloque_incorporado:
            self.pendiente(espera.linea, "incorporación de un bloque sin delimitar", espera.anotacion)

    def aplicar_resolucion(self, resolucion, espera):
        if resolucion["accion"] in ESTADO_DE_LA_ACCION:
            self.dejar_sin_aplicar(resolucion, espera)
            return
        if resolucion["accion"] == "suprimir":
            self.suprimir(resolucion, espera.acto)
            return
        if resolucion["accion"] not in {"cerrar", "sustituir"}:
            raise ValueError(f"acción de revisión desconocida: {resolucion['accion']}")

        if resolucion["accion"] == "cerrar" and "parrafo" in resolucion:
            self.cerrar_o_retirar([self.parrafo_vigente(resolucion, resolucion["parrafo"])], espera)
            return
        if "desde" in resolucion:
            ultimo = self.cerrar_tramo(resolucion, espera.acto)
        else:
            ultimo = self.cerrar_parrafos(resolucion, resolucion["parrafos"], espera.acto)
        if resolucion["accion"] == "sustituir":
            self.apartar(ultimo)
            self.espera = replace(espera, sustituye=False)

    def cerrar_tramo(self, resolucion, acto):
        """Cierra desde el párrafo señalado hasta la anotación y devuelve el último. Sirve para cuadros con celdas iguales."""
        primero = self.parrafo_vigente(resolucion, resolucion["desde"])
        parrafos = self.actual.parrafos
        tramo = [p for p in parrafos[parrafos.index(primero):] if p.hasta is None]
        for parrafo in tramo:
            parrafo.hasta, parrafo.acto_fin = acto.desde, acto.id
        return tramo[-1]

    def cerrar_parrafos(self, resolucion, prefijos, acto):
        """Cierra los párrafos que empiezan así y devuelve el último."""
        for prefijo in prefijos:
            cerrado = self.parrafo_vigente(resolucion, prefijo)
            cerrado.hasta, cerrado.acto_fin = acto.desde, acto.id
        return cerrado

    def apartar(self, sustituido):
        """El texto vigente que sigue al sustituido va después del texto nuevo, que la captura imprime más abajo."""
        parrafos = self.actual.parrafos
        posteriores = parrafos[parrafos.index(sustituido) + 1:]
        self.apartados = [p for p in posteriores if p.hasta is None]
        self.actual.parrafos = [p for p in parrafos if not any(p is apartado for apartado in self.apartados)]

    def reponer(self):
        self.actual.parrafos.extend(self.apartados)
        self.apartados = []

    def parrafo_vigente(self, resolucion, prefijo):
        hallados = [p for p in self.vivos() if p.texto.startswith(prefijo)]
        if len(hallados) != 1:
            raise ValueError(f"la resolución no señala un único párrafo vigente: {resolucion['unidad']}, {prefijo}")
        return hallados[0]

    def registrar_sin_aplicar(self, resolucion, linea, anotacion):
        """El motivo de la resolución reemplaza los avisos que la misma anotación ya dejó."""
        self.pendientes[:] = [p for p in self.pendientes if (p.unidad, p.linea) != (self.actual.id, linea)]
        self.pendiente(linea, resolucion["motivo"], anotacion, ESTADO_DE_LA_ACCION[resolucion["accion"]])

    def dejar_sin_aplicar(self, resolucion, espera):
        self.registrar_sin_aplicar(resolucion, espera.linea, espera.anotacion)
        if g.ANUNCIA_TEXTO.search(espera.anotacion):
            self.espera = replace(espera, ambito="vigencia-pendiente")
        elif resolucion["accion"] != "sin-efecto" and not espera.sustituye:
            self.aplazar_incorporacion(espera)

    def vivos(self):
        return [p for p in self.actual.parrafos if p.hasta is None]

    def parrafo_con_incisos(self, vivos, nuevo):
        """El párrafo que introduce una lista la lleva consigo: el texto nuevo repite cómo empieza y trae sus incisos."""
        comienzo = nuevo.lower().split()[:5]
        if vivos[-1].texto.lower().split()[:5] == comienzo:
            return vivos[-1:]

        for posicion in range(len(vivos) - 1, -1, -1):
            texto = vivos[posicion].texto.lower()
            if comienzo and texto.endswith(":") and texto.split()[:5] == comienzo:
                return vivos[posicion:]
        return vivos[-1:]

    def tramo(self, espera, etiqueta, nuevo=""):
        vivos = self.vivos()
        if not vivos and espera.ambito == "unidad" and (self.actual.incorporacion_pendiente or self.anulada_entera()):
            return [], None
        if not vivos:
            return [], "no queda texto vigente que cambiar"
        if espera.ambito in {"unidad", "bloque"}:
            return vivos, None
        if espera.ambito == "parrafo" and self.anulado(self.actual.parrafos[-1], espera.marca):
            return [], None
        if espera.marca not in vivos[-1].marcas:
            return [], "el texto anterior no lleva la marca de la anotación"
        if espera.ambito == "parrafo":
            return self.parrafo_con_incisos(vivos, nuevo), None
        if espera.ambito == "epigrafe":
            return [p for p in vivos if p.es_sumilla], None
        if espera.ambito == "epigrafe-y-parrafo":
            return [p for p in vivos if p.es_sumilla] + vivos[-1:], None

        if etiqueta is None and espera.ambito == "extremo":
            return vivos[-1:], "extremo: la captura no delimita la parte sustituida"
        if etiqueta is None:
            etiqueta = next((g.etiqueta(p.texto) for p in reversed(vivos) if g.etiqueta(p.texto)), None)
        for posicion in range(len(vivos) - 1, -1, -1):
            parrafo = vivos[posicion]
            if not parrafo.dentro_de_numeral and g.etiqueta(parrafo.texto) == etiqueta:
                return vivos[posicion:], None
        return [], f"no hay un texto vigente con la etiqueta {etiqueta}"

    def anulada_entera(self):
        """Una sentencia dejó la unidad sin texto: una ley posterior puede escribirla de nuevo."""
        return self.anulo_un_fallo({p.acto_fin for p in self.actual.parrafos if p.hasta == self.ultimo_cierre()})

    def anulado(self, parrafo, marca):
        """Una sentencia dejó sin efecto el párrafo que la ley posterior escribe de nuevo."""
        return marca in parrafo.marcas and self.anulo_un_fallo({parrafo.acto_fin})

    def anulo_un_fallo(self, cierres):
        return any(
            cambio.unidad == self.actual.id and cambio.verbo in ANULA and cambio.acto.id in cierres
            for cambio in self.cambios
        )

    def ultimo_cierre(self):
        return max((parrafo.hasta for parrafo in self.actual.parrafos if parrafo.hasta), default=None)

    def cerrar(self, espera, etiqueta, nuevo=""):
        tramo, motivo = self.tramo(espera, etiqueta, nuevo)
        if motivo:
            self.pendiente(espera.linea, motivo, espera.anotacion)
        self.cerrar_o_retirar(tramo, espera)

    def cerrar_o_retirar(self, tramo, espera):
        """Cierra el tramo. El texto que aún no regía cuando lo alcanza la norma nueva se retira."""
        dia = espera.acto.desde
        diferidos = {parrafo.acto for parrafo in tramo if parrafo.desde > dia}
        if diferidos and not self.desplazar(diferidos, tramo, espera):
            self.pendiente(espera.linea, "cambio anterior al texto que sustituye", espera.anotacion)
            return
        for parrafo in tramo:
            parrafo.hasta, parrafo.acto_fin = dia, espera.acto.id

    def desplazar(self, diferidos, tramo, espera):
        """Retira el texto de una norma publicada antes y diferida que otra posterior reescribió.

        Rige la norma de publicación posterior, aunque la anterior entre en vigor después:
        su texto nunca llega a regir. Devuelve False si el orden no se puede establecer.
        """
        nuevo, unidad = espera.acto, self.actual
        cambios = {cambio.acto.id: cambio for cambio in self.cambios if cambio.unidad == unidad.id}
        if any(clave not in cambios or cambios[clave].acto.publicacion >= nuevo.publicacion for clave in diferidos):
            return False
        retirados = [p for p in tramo if p.acto in diferidos]
        citas = {p.cita for p in retirados}
        if any(p.cita in citas and p not in retirados for p in self.vivos()):
            return False

        self.reabrir_sustituidos(retirados[0], diferidos, nuevo)
        unidad.parrafos[:] = [p for p in unidad.parrafos if p not in retirados]
        tramo[:] = [p for p in tramo if p not in retirados]
        for clave in sorted(diferidos):
            motivo = f"{nuevo.id}, de publicación posterior, reescribió este texto antes de que {clave} entrara en vigor"
            self.pendiente(cambios[clave].linea, motivo, cambios[clave].anotacion, SIN_EFECTO)
        return True

    def reabrir_sustituidos(self, primero, diferidos, nuevo):
        """Prolonga hasta la norma nueva el texto que precede al retirado y que este había cerrado."""
        anteriores = self.actual.parrafos[:self.actual.parrafos.index(primero)]
        for parrafo in reversed(anteriores):
            if parrafo.acto_fin not in diferidos:
                return
            parrafo.hasta, parrafo.acto_fin = nuevo.desde, nuevo.id

    def fechar(self, espera, detalle):
        vivos = self.vivos()
        if not vivos:
            self.pendiente(espera.linea, "no queda texto vigente que fechar", espera.anotacion)
            return

        ultimo = vivos[-1]
        if espera.ambito == "extremo" and (agregado := g.EXTREMO_CITADO.search(ultimo.texto)):
            self.agregar_extremo(ultimo, agregado, espera.acto)
            return
        sueltos = [p for p in vivos if p.acto == SIN_FECHAR]
        if sueltos and espera.ambito == "unidad":
            self.cerrar_texto_repetido(espera, sueltos)
            tramo = sueltos
        elif espera.ambito == "unidad" and ultimo.cita and ultimo.acto == self.acto_base and espera.marca in ultimo.marcas:
            tramo = [p for p in self.actual.parrafos if p.cita == ultimo.cita and p.acto == self.acto_base]
        elif espera.ambito in {"unidad", "bloque"}:
            tramo = vivos
        elif espera.ambito == "etiqueta" and (etiqueta := g.ETIQUETA_CITADA.search(detalle)):
            tramo, motivo = self.tramo(espera, etiqueta[1].lower())
            if motivo:
                self.pendiente(espera.linea, motivo, espera.anotacion)
        elif ultimo.cita:
            tramo = self.tramo_citado(espera, [p for p in vivos if p.cita == ultimo.cita])
        else:
            tramo = self.tramo_incorporado(espera, vivos)

        for parrafo in tramo + self.ya_sustituidos(tramo, espera.acto.desde):
            if parrafo.desde <= espera.acto.desde or parrafo.acto == SIN_FECHAR:
                parrafo.desde, parrafo.acto = espera.acto.desde, espera.acto.id

    def tramo_citado(self, espera, citados):
        """Los párrafos que la nota fecha dentro de una cita.

        Una ley puede agregar párrafos al texto que otra ya había sustituido: los
        agregados empiezan en la última comilla que se abre dentro de esa cita.
        """
        if espera.ambito != "parrafo":
            return citados
        for posicion in range(len(citados) - 1, 0, -1):
            if citados[posicion].abre_cita and citados[posicion - 1].acto not in {self.acto_base, SIN_FECHAR}:
                return citados[posicion:]
        return citados

    def agregar_extremo(self, parrafo, agregado, acto):
        """Separa el párrafo en dos: el anterior, sin la frase citada, y el que la suma."""
        previo = parrafo.texto[:agregado.start()]
        posterior = replace(parrafo, texto=f"{previo} {agregado[1].strip()}", desde=acto.desde, acto=acto.id)
        parrafo.texto, parrafo.hasta, parrafo.acto_fin = previo, acto.desde, acto.id
        self.actual.parrafos.insert(self.actual.parrafos.index(parrafo) + 1, posterior)

    def ya_sustituidos(self, tramo, dia):
        """Los párrafos originales que otra norma sustituyó después de ese día.

        Solo cuentan los de una cita que el tramo abarca entera: la nota de un
        numeral no fecha a sus vecinos.
        """
        ajenas = {parrafo.cita for parrafo in self.vivos() if all(parrafo is not propio for propio in tramo)}
        citas = {parrafo.cita for parrafo in tramo if parrafo.cita} - ajenas
        return [
            p for p in self.actual.parrafos
            if p.hasta and p.hasta > dia and p.acto == self.acto_base and p.cita in citas
        ]

    def tramo_incorporado(self, espera, vivos):
        if espera.ambito == "parrafo":
            marcados = [parrafo for parrafo in vivos if espera.marca in parrafo.marcas]
            if len(marcados) == 1:
                return marcados

        tramo, motivo = self.tramo(espera, None)
        if motivo:
            self.pendiente(espera.linea, motivo, espera.anotacion)
        return tramo

    def cerrar_texto_repetido(self, espera, sueltos):
        for parrafo in self.vivos():
            if parrafo not in sueltos:
                parrafo.hasta, parrafo.acto_fin = espera.acto.desde, espera.acto.id

    def anular(self, numero, texto, fallo, norma):
        if self.actual is None:
            self.pendiente(numero, "sentencia fuera de un artículo", texto)
            return
        anulada = g.identificar_acto(*g.ACTO.search(norma).groups())
        dia = fallo.desde
        self.cambios.append(Cambio(self.actual.id, numero, INCONSTITUCIONAL, fallo))
        self.actual.notas.append(Nota(numero, texto, fallo.id))

        anulados = [p for p in self.actual.parrafos if p.acto == anulada and p.hasta is None]
        if not anulados:
            self.pendiente(numero, "la sentencia no alcanza ningún texto vigente", texto)
        for parrafo in anulados:
            parrafo.hasta, parrafo.acto_fin = dia, fallo.id
        if g.ANUNCIA_TEXTO.search(texto):
            self.espera = Espera(fallo, "unidad", "", texto, numero, False)
            return

        restituidos = [p for p in self.actual.parrafos if p.acto_fin == anulada]
        self.actual.parrafos.extend(
            replace(p, desde=dia, acto=fallo.id, hasta=None, acto_fin=None, marcas=()) for p in restituidos
        )


def diferir(unidad, clave, clausula):
    hallados = [p for p in unidad.parrafos if p.acto == clave and p.texto.startswith(clausula["parrafo"])]
    if len(hallados) != 1 or hallados[0].hasta and hallados[0].hasta <= clausula["desde"]:
        raise ValueError(f"la cláusula de {clave} no señala un único párrafo vigente: {unidad.id}")
    hallados[0].desde = clausula["desde"]


def fechar_derogacion(unidad, clave, clausula):
    hallados = [p for p in unidad.parrafos if p.acto_fin == clave and p.texto.startswith(clausula["derogado"])]
    if len(hallados) != 1 or hallados[0].desde >= clausula["desde"]:
        raise ValueError(f"la cláusula de {clave} no señala un único párrafo derogado: {unidad.id}")
    hallados[0].hasta = clausula["desde"]


def suprimir_expresiones(unidad, anterior, expresiones, fallo, aviso=""):
    """Quita del párrafo las expresiones que una sentencia declaró inconstitucionales."""
    texto = anterior.texto
    for expresion in expresiones:
        if texto.count(expresion) != 1:
            raise ValueError(f"la expresión no figura una sola vez: {unidad.id}, {expresion}")
        texto = texto.replace(expresion, "")

    posterior = replace(anterior, texto=texto, desde=fallo.desde, acto=fallo.id, aviso=aviso)
    anterior.hasta, anterior.acto_fin = fallo.desde, fallo.id
    unidad.parrafos.insert(unidad.parrafos.index(anterior) + 1, posterior)


def lecturas_en(unidad, dia):
    """Avisos de los párrafos vigentes ese día sobre cómo una sentencia ordena leerlos."""
    vigentes = parrafos_en(unidad, dia)
    propios = [parrafo.aviso for parrafo in vigentes if parrafo.aviso]
    impuestas = [
        f"Interpretación obligatoria desde el {lectura.desde}. «{lectura.texto}»"
        for lectura in unidad.interpretaciones
        if lectura.desde <= dia and any(parrafo is lectura.parrafo for parrafo in vigentes)
    ]
    return list(dict.fromkeys(propios + impuestas))


def parrafos_en(unidad, dia):
    return [p for p in unidad.parrafos if p.desde <= dia and (p.hasta is None or p.hasta > dia)]


def sin_regir(unidad):
    """El texto publicado que otro acto cambió antes de que rigiera, en una versión que no figura en la historia."""
    parrafos = [p for p in unidad.parrafos if p.hasta and p.hasta <= p.desde]
    if not parrafos:
        return []
    texto = "\n\n".join(p.texto for p in parrafos if not p.es_sumilla)
    sumilla = next((p.texto for p in parrafos if p.es_sumilla), unidad.sumilla)
    return [{"desde": parrafos[0].desde, "actos": [parrafos[0].acto], "sumilla": sumilla, "texto": texto}]


def versiones(unidad):
    fechas = sorted({p.desde for p in unidad.parrafos} | {p.hasta for p in unidad.parrafos if p.hasta})
    resultado = []
    for dia in fechas:
        vigentes = parrafos_en(unidad, dia)
        actos = sorted({p.acto for p in unidad.parrafos if p.desde == dia} | {p.acto_fin for p in unidad.parrafos if p.hasta == dia})
        texto = "\n\n".join(p.texto for p in vigentes if not p.es_sumilla)
        sumilla = next((p.texto for p in vigentes if p.es_sumilla), unidad.sumilla)
        if resultado and (resultado[-1]["texto"], resultado[-1]["sumilla"]) == (texto, sumilla):
            continue
        resultado.append({"desde": dia, "actos": actos, "sumilla": sumilla, "texto": texto})
    return resultado
