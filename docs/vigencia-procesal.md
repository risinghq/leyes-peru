# Entrada en vigencia del Código Procesal Penal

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
[`catalogo/calendarios/`](../catalogo/calendarios/pe-codigo-procesal-penal-dl-957.json):

- `distritos`: la fecha de cada distrito. Hasta 2019 proceden del cuadro 16 del
  anuario del MINJUSDH. El dato del Callao y los posteriores proceden de El
  Peruano.
- `materias`: los delitos de corrupción de funcionarios, que se juzgaron con el
  código desde 2011 en los distritos pendientes.
- `adelantos`: los artículos que una ley puso en vigor en todo el país antes que
  el resto. Cada uno cita la línea de la captura del SPIJ. Si `alcance` limita
  el adelanto a un numeral o a una clase de proceso, la consulta lo dice.

## Distritos que cambiaron

Sullana se separó de Piura el 1 de julio de 2011, y la Selva Central se separó
de Junín. El calendario les da la fecha del distrito del que salieron. El
distrito de Puente Piedra pasó de Lima Norte a Ventanilla el 3 de marzo de 2020.
[Historia de la Corte de Sullana](https://www.pj.gob.pe/wps/wcm/connect/CorteSuperiorSullanaPJ/s_csj_sullana_nuevo/as_corte_superior_sullana/as_conocenos/as_historia/),
[Corte de la Selva Central](https://www.pj.gob.pe/wps/wcm/connect/cortesuperiorselvacentral/s_csj_selvacentral_nuevo/as_inicio/as_imagen_prensa/as_noticias/csjsc_corte_de_la_selva_central_celebro_el_iv_aniversario_del_ncpp_030720198),
[Unidad de Implementación](https://scc.pj.gob.pe/wps/wcm/connect/ncpp/s_ncpp/as_info/),
[Corte de Puente Piedra–Ventanilla](https://busquedas.elperuano.pe/dispositivo/NL/1877170-1).

## Lo que el calendario no cubre

- Las reglas para los procesos que ya estaban en trámite.
- Los artículos que otra ley modificó con vigencia nacional sin decir que
  adelantaba el código. Por ejemplo, los que cambió el Decreto Legislativo 1307
  fuera del proceso inmediato.
- Las disposiciones modificatorias del código, que rigen en todo el país desde
  el 1 de febrero de 2006. Los numerales 5, 6 y 7 de la segunda rigen desde el 1
  de julio de 2006.
