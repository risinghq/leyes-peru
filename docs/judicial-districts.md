# Codes that start by judicial district

## Criminal Procedure Code

The code started by judicial district, from July 1, 2006 in Huaura to June 15,
2021 in Lima. The archive dates the text from its publication and keeps apart
where it applied:

```sh
python -m laws calendar
python -m laws show 230 --law pe-codigo-procesal-penal-dl-957 --date 2017-06-30 --district Callao
```

The first command lists the districts with their day and their act. The second
one shows the text and warns that the code did not apply yet in Callao.

The data is in
[`calendar.json`](../catalog/laws/pe-codigo-procesal-penal-dl-957/calendar.json),
in the folder of the law:

- `districts`: the day of each district. Up to 2019 they come from table 16 of
  the yearbook of MINJUSDH. Callao and the later ones come from El Peruano.
- `subjects`: the crimes of corruption of officials. They were tried under the
  code from 2011 in the districts that still waited.
- `early_starts`: the articles that a law put in force in the whole country
  before the rest. Each one cites the line of the SPIJ capture. If `scope`
  limits it to a numeral or to a kind of proceeding, the query says so.

### Districts that changed

Sullana left Piura on July 1, 2011, and Selva Central left Junín. The calendar
gives them the day of the district they left. The district of Puente Piedra
moved from Lima Norte to Ventanilla on March 3, 2020.
[History of the Court of Sullana](https://www.pj.gob.pe/wps/wcm/connect/CorteSuperiorSullanaPJ/s_csj_sullana_nuevo/as_corte_superior_sullana/as_conocenos/as_historia/),
[Court of Selva Central](https://www.pj.gob.pe/wps/wcm/connect/cortesuperiorselvacentral/s_csj_selvacentral_nuevo/as_inicio/as_imagen_prensa/as_noticias/csjsc_corte_de_la_selva_central_celebro_el_iv_aniversario_del_ncpp_030720198),
[Implementation unit](https://scc.pj.gob.pe/wps/wcm/connect/ncpp/s_ncpp/as_info/),
[Court of Puente Piedra-Ventanilla](https://busquedas.elperuano.pe/dispositivo/NL/1877170-1).

### What the calendar leaves out

- The rules for proceedings that were already open.
- The articles that another law changed for the whole country without saying
  that it brought the code forward, such as those that D. Leg. 1307 changed
  outside the immediate proceeding.
- The amending provisions of the code, in force in the whole country since
  February 1, 2006. Numerals 5, 6 and 7 of the second one are in force since
  July 1, 2006.

## Code on the criminal responsibility of adolescents

The code is in force since March 25, 2018, the day after its regulation was
published. No district applies all of it yet. D. S. 007-2026-JUS sets the first
start on June 1, 2027, in Lima Norte, and the last one on August 1, 2032.
[Official calendar](https://busquedas.elperuano.pe/dispositivo/NL/2511513-2).

The socio-educational measures and their enforcement already apply in the whole
country: titles I and II of sections VII and VIII. Title III of section VIII
follows them since December 16, 2026.

### Repealed articles that still apply

While a district waits for its day, proceedings follow chapters III to VI of
title II of book IV of the Código de los Niños y Adolescentes. The transitory
provision of D. Leg. 1348 orders it, and the Supreme Court confirms it in
[Casación 2172-2021](https://cdn.www.gob.pe/uploads/document/file/2795076/CAS%202172-2021.pdf.pdf).

The history records that those articles were repealed on March 25, 2018. A query
shows their last text while any district waits, and says until when it applies
in the district given:

```sh
python -m laws show 200 --law pe-codigo-ninos-adolescentes-ley-27337 --district Tumbes
```

[`residual-force.json`](../catalog/laws/pe-codigo-ninos-adolescentes-ley-27337/residual-force.json),
in the folder of that code, holds the rule: the articles, the clause that keeps
them and the law whose calendar replaces them. Articles 193 to 199 are not
there, because D. Leg. 1204 repealed them in 2015.
