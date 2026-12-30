# Códigos que comienzan por distrito judicial

## Código Procesal Penal

El código comenzó a regir por distrito judicial, entre el 1 de julio de 2006 en
Huaura y el 15 de junio de 2021 en Lima. El archivo fecha el texto desde su
publicación y guarda aparte dónde se aplicaba:

```sh
python -m leyes calendario
python -m leyes ver 230 --norma pe-codigo-procesal-penal-dl-957 --fecha 2017-06-30 --distrito Callao
```

La primera orden lista los distritos con su fecha y su norma. La segunda muestra
el texto y avisa que el código todavía no regía en el Callao.

Los datos están en
[`calendario.json`](../catalogo/normas/pe-codigo-procesal-penal-dl-957/calendario.json),
en la carpeta de la norma:

- `distritos`: la fecha de cada distrito. Hasta 2019 proceden del cuadro 16 del
  anuario del MINJUSDH. El dato del Callao y los posteriores proceden de El
  Peruano.
- `materias`: los delitos de corrupción de funcionarios, que se juzgaron con el
  código desde 2011 en los distritos pendientes.
- `adelantos`: los artículos que una ley puso en vigor en todo el país antes que
  el resto. Cada uno cita la línea de la captura del SPIJ. Si `alcance` limita
  el adelanto a un numeral o a una clase de proceso, la consulta lo dice.

### Distritos que cambiaron

Sullana se separó de Piura el 1 de julio de 2011, y la Selva Central se separó
de Junín. El calendario les da la fecha del distrito del que salieron. El
distrito de Puente Piedra pasó de Lima Norte a Ventanilla el 3 de marzo de 2020.
[Historia de la Corte de Sullana](https://www.pj.gob.pe/wps/wcm/connect/CorteSuperiorSullanaPJ/s_csj_sullana_nuevo/as_corte_superior_sullana/as_conocenos/as_historia/),
[Corte de la Selva Central](https://www.pj.gob.pe/wps/wcm/connect/cortesuperiorselvacentral/s_csj_selvacentral_nuevo/as_inicio/as_imagen_prensa/as_noticias/csjsc_corte_de_la_selva_central_celebro_el_iv_aniversario_del_ncpp_030720198),
[Unidad de Implementación](https://scc.pj.gob.pe/wps/wcm/connect/ncpp/s_ncpp/as_info/),
[Corte de Puente Piedra–Ventanilla](https://busquedas.elperuano.pe/dispositivo/NL/1877170-1).

### Lo que el calendario no cubre

- Las reglas para los procesos que ya estaban en trámite.
- Los artículos que otra ley modificó con vigencia nacional sin decir que
  adelantaba el código. Por ejemplo, los que cambió el Decreto Legislativo 1307
  fuera del proceso inmediato.
- Las disposiciones modificatorias del código, que rigen en todo el país desde
  el 1 de febrero de 2006. Los numerales 5, 6 y 7 de la segunda rigen desde el 1
  de julio de 2006.

## Código de Responsabilidad Penal de Adolescentes

El código está vigente desde el 25 de marzo de 2018, el día siguiente de la
publicación de su reglamento. Aún no se aplica entero en ningún distrito. El
Decreto Supremo 007-2026-JUS fija el primer inicio en Lima Norte, el 1 de junio
de 2027, y el último, el 1 de agosto de 2032.
[Calendario oficial](https://busquedas.elperuano.pe/dispositivo/NL/2511513-2).

Se aplican ya en todo el país las medidas socioeducativas y su ejecución: los
títulos I y II de las secciones VII y VIII. El título III de la sección VIII los
sigue desde el 16 de diciembre de 2026.

### Artículos derogados que se siguen aplicando

Mientras un distrito espera su fecha, el proceso sigue los capítulos III a VI
del título II del libro IV del Código de los Niños y Adolescentes. Lo dispone la
disposición transitoria del Decreto Legislativo 1348, y lo confirma la Corte
Suprema en la
[Casación 2172-2021](https://cdn.www.gob.pe/uploads/document/file/2795076/CAS%202172-2021.pdf.pdf).

El historial registra que esos artículos se derogaron el 25 de marzo de 2018. La
consulta muestra su último texto mientras quede un distrito pendiente, y avisa
hasta cuándo se aplica en el distrito que se indique:

```sh
python -m leyes ver 200 --norma pe-codigo-ninos-adolescentes-ley-27337 --distrito Tumbes
```

[`ultractividad.json`](../catalogo/normas/pe-codigo-ninos-adolescentes-ley-27337/ultractividad.json),
en la carpeta del código, guarda la regla: los artículos, la cláusula que los
mantiene y la norma cuyo calendario los reemplaza. Los artículos 193 a 199 no
figuran, porque el Decreto Legislativo 1204 los derogó en 2015.
