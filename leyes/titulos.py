"""Los títulos que una captura cierra con punto. El lector toma por texto todo lo que termina en punto."""

from leyes import gramatica

# Con esta proporción de artículos titulados, la línea corta que cierra en punto es un título más.
TITULADA = 0.75
TITULO_MAXIMO = 300
CORTES = (gramatica.ARTICULO, gramatica.DISPOSICION, gramatica.NIVEL, gramatica.ANOTACION)


def quitar_puntos(lineas, registro):
    """La lectura del artículo distingue su título de su texto por el punto final, así que a los títulos se les quita."""
    if "titulos_con_punto" in registro:
        lineas = list(quitar_punto_sobre_el_articulo(lineas, registro["titulos_con_punto"]["salvo"]))
    return list(quitar_punto_en_su_linea(lineas, registro.get("titulos_en_su_linea")))


def quitar_punto_sobre_el_articulo(lineas, excepciones):
    """El título impreso sobre su artículo parece, con el punto, el final del artículo anterior."""
    lineas = [(numero, texto) for numero, texto in lineas if gramatica.compactar(texto)]
    comprobar(excepciones, {numero for numero, _ in lineas})

    for (numero, texto), (_, siguiente) in zip(lineas, [*lineas[1:], ("", "")]):
        titulo = gramatica.compactar(texto).removesuffix(".").rstrip()
        encabeza = gramatica.ARTICULO.match(siguiente) or gramatica.DISPOSICION.match(siguiente)
        es_titulo = encabeza and numero not in excepciones and gramatica.es_rotulo(titulo)
        yield numero, titulo if es_titulo else texto


def quitar_punto_en_su_linea(lineas, declarados):
    """El título impreso en la línea del artículo parece, con el punto, su primer párrafo."""
    titulados, con_punto = leer_encabezados(lineas)
    titulos = elegir(declarados, titulados, con_punto)

    for numero, texto in lineas:
        yield numero, gramatica.compactar(texto).removesuffix(".").rstrip() if numero in titulos else texto


def leer_encabezados(lineas):
    """La proporción de artículos que el lector ya ve titulados, y las líneas que serían un título si no cerraran en punto."""
    lineas = [(numero, compacto) for numero, texto in lineas if (compacto := gramatica.compactar(texto))]
    articulos = titulados = 0
    con_punto = set()

    for (numero, texto), (_, siguiente) in zip(lineas, [*lineas[1:], ("", "")]):
        encabezado = gramatica.ARTICULO.match(texto)
        if not encabezado:
            continue
        articulos += 1
        resto = texto[encabezado.end():].strip()
        if not resto or not siguiente or any(corte.match(siguiente) for corte in CORTES):
            continue
        if gramatica.es_rotulo(resto, maximo=TITULO_MAXIMO):
            titulados += 1
        elif resto.endswith(".") and ".- " not in resto and gramatica.es_rotulo(resto[:-1].rstrip(), maximo=TITULO_MAXIMO):
            con_punto.add(numero)
    return titulados / articulos if articulos else 0, con_punto


def elegir(declarados, titulados, con_punto):
    if declarados is None:
        return con_punto if titulados >= TITULADA else set()
    [(modo, lineas)] = declarados.items()
    comprobar(lineas, con_punto)
    return {"solo": set(lineas), "salvo": con_punto - set(lineas)}[modo]


def comprobar(declaradas, presentes):
    if ajenas := set(declaradas) - presentes:
        raise ValueError(f"líneas de títulos que la captura no contiene: {sorted(ajenas)}")
