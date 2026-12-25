# Corpus y procedencia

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

Las fuentes de consulta incluyen el [SPIJ público](https://spij.minjus.gob.pe/spij-ext-web/#/sidenav),
[El Peruano](https://busquedas.elperuano.pe/) y el
[Archivo Digital de la Legislación](https://leyes.congreso.gob.pe/).

Ejecuta `mise run check` para validar las referencias del corpus, la
proyección consolidada y las consultas.
