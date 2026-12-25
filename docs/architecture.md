# Corpus y procedencia

Las [ediciones](../ediciones/) contienen transcripciones de publicaciones
oficiales. El JSON junto al texto identifica el editor, la edición y el PDF.
La fecha del nombre identifica la edición. El PDF de diciembre de 2023 indica
el mes de edición.

```sh
python -m leyes edicion
python -m leyes edicion 2023-12-31
python -m leyes ver 1 --edicion 2026-05
python -m leyes buscar sufragio --edicion 2023-12-31
python -m leyes comparar 102-A 2023-12-31 2026-05
```

La consulta con `--edicion` lee un ejemplar concreto. La consulta con
`--fecha` usa los historiales de vigencia incorporados. La búsqueda sin
opciones usa la fecha del sistema y se limita a esos historiales.
La edición de mayo de 2026 incluye redacciones anteriores y cambios en
notas del Congreso. La comparación refleja el contenido de los ejemplares.
El historial de un artículo lista los ejemplares que lo contienen y las
reformas que lo afectan. Las entradas con fecha de publicación enlazan el
instrumento. Las redacciones fechadas tienen su propia entrada.

El [catálogo de reformas](../catalogo/reformas.json) recoge el índice del
apéndice de la edición de mayo de 2026. La búsqueda por artículo usa las
menciones del apéndice. Los registros de `reformas/` aportan la publicación
oficial y las votaciones cuando están incorporadas.

```sh
python -m leyes reformas --articulo 90
python -m leyes reforma ley-31042
```

Los índices de [versiones](../versiones/constitucion/1993/90/indice.json)
vinculan cada artículo con su fuente y sus textos fechados. La primera fecha
del índice marca el inicio de la cobertura. Las siguientes corresponden al
inicio de vigencia de cada redacción incorporada.

Si la primera redacción documenta la creación del artículo, su entrada
lleva `"estado": "incorporado"` y enlaza la reforma. Una consulta anterior
a esa fecha informa cuándo se incorporó el artículo.

[La herramienta de consulta](../leyes.py) selecciona la última redacción con
vigencia en la fecha solicitada. El archivo en `normas/` proyecta la última
redacción incorporada para que sus cambios puedan verse con Git.

Una derogación se registra con `"estado": "derogado"` en el índice. Desde esa
fecha, la consulta y el archivo consolidado muestran la derogación con su
fuente. La búsqueda omite el texto derogado para ese período. Las versiones
anteriores siguen disponibles por fecha.

```sh
git log -p -- normas/constitucion/1993/articulos/90.md
git blame normas/constitucion/1993/articulos/90.md
```

Al incorporar una reforma, conserva un párrafo por línea y actualiza el
índice y la proyección en el mismo commit. Cita el instrumento publicado y
el fundamento de la fecha de vigencia si requieren fuentes distintas.
El autor del commit es quien incorporó el cambio al repositorio.

Los registros en `reformas/` enlazan la publicación oficial con las
votaciones de la versión aprobada. Cada registro en `votaciones/` identifica
la sesión, el texto votado y la fuente. Un CSV con el mismo nombre contiene
las entradas del registro nominal cuando están verificadas. Conserva los
recuentos de otras fuentes con el alcance de cada publicación y registra las
constancias orales por separado.
Los registros en `proyectos/` conservan
el expediente y el resultado, incluso cuando el proyecto se archiva.

Los [registros de SPLEY](../catalogo/proyectos.json) conservan número, fecha
de presentación, estado y título tal como los devuelve el Congreso en la
fecha de captura. La consulta enlaza los expedientes del período 2021–2026.
Para el período 2026–2031, conserva las filas que devuelve SPLEY y enlaza a
su buscador.

```sh
python -m leyes proyectos bicameralidad --periodo 2021 --estado "Al Archivo"
python herramientas/importar-proyectos.py 2021 proyectos/registro-2021.csv
```

El importador verifica el total devuelto por SPLEY y los números de proyecto
antes de reemplazar el CSV. Actualiza la fecha y el total en el catálogo
después de verificar una captura nueva.

Las [compilaciones fundacionales](../catalogo/fundacionales.json) son copias
de consulta en texto de las ediciones de El Peruano. El catálogo conserva la
fecha de corte editorial de cada PDF. Las copias pueden incluir notas de la
edición. El PDF enlazado conserva la presentación original.
En páginas con varias columnas, la extracción puede alterar el orden de
lectura. El Código Civil incluye material suplementario de la compilación.

```sh
python -m leyes norma
python -m leyes norma pe-codigo-civil-dl-295 --buscar propiedad
```

Las fuentes de consulta incluyen el [SPIJ público](https://spij.minjus.gob.pe/spij-ext-web/#/sidenav),
[El Peruano](https://busquedas.elperuano.pe/) y el
[Archivo Digital de la Legislación](https://leyes.congreso.gob.pe/).

Ejecuta `mise run check` para validar las referencias del corpus, la
proyección consolidada y las consultas.
