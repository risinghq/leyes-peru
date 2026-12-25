# Delivery plan

The goal is a national archive in which every version of a law leads to an
official source, and every amendment by Congress leads to its bill and its
votes. A milestone closes when its measure reaches its denominator. An example
never closes one.

The figures here are from 25 December 2026. These commands print the current
ones:

```sh
python -m leyes cobertura
python -m leyes check
```

## State

| Milestone                  | Measure                                                  | Done           | State  |
| -------------------------- | -------------------------------------------------------- | -------------- | ------ |
| 1. Constitution, text      | Indexed reforms with source, commencement and dated text | 36 of 36       | Closed |
| 1. Constitution, text      | Annotations without a decision                           | 0 open         | Closed |
| 2. Constitution, procedure | Reforms with a bill and dated votes                      | 36 of 36       | Closed |
| 2. Constitution, procedure | Distinct votes with a list of names                      | 62 of 88       | Open   |
| 3. Four laws, text         | Articles present                                         | 3,405 of 3,405 | Closed |
| 3. Four laws, text         | Annotations without a decision                           | 15 open        | Open   |
| 3. Four laws, procedure    | Amending laws since July 2021 linked to a bill           | 57 of 57       | Closed |
| 3. Four laws, procedure    | Amending laws with a bill and a dated vote               | 176 of 302     | Open   |
| 4. Bills                   | Parliamentary periods since 1980 with a register         | 2 of 12        | Open   |
| 5. National inventory      | Laws verified                                            | 1 of 157       | Open   |
| 5. National inventory      | Laws with dated text                                     | 5 of 157       | Open   |

## Milestone 1: text of the Constitution

Closed. It closes again after each reform when the check passes with the new
capture. It covers the original text of 1993, the transitory provisions, the 36
reforms, the later ordinary law and the rulings that changed the text.

Known gap: the main text of ruling 050-2004-AI was not found at an official
address.

## Milestone 2: procedure of the reforms

Closes when each of the 88 votes has a list of names or a statement by Congress
that no list exists. Today 26 votes have a recorded gap:

| Period    | Votes without a list | Reason                                                    |
| --------- | -------------------- | --------------------------------------------------------- |
| 1994-1995 | 4                    | The Diario prints no list. Two votes have no count either |
| 2014-2015 | 2                    | The Diario prints no list                                 |
| 2018      | 6                    | The Diario prints no list                                 |
| 2020      | 6                    | Party spokespersons voted for their groups                |
| 2021-2022 | 7                    | The Diario prints no list                                 |
| 2023      | 1                    | The published report cannot be read name by name          |

Next step: ask Congress for the electronic voting reports of 2014 to 2022
through an access to information request. A maintainer must send it.

The first reform that passes through the Senate and the Chamber of Deputies
needs the legal number of each chamber in `leyes/votaciones.py`.

## Milestone 3: the four laws

| Law                     | Articles       | Open annotations | Paragraphs that match the reference edition |
| ----------------------- | -------------- | ---------------- | ------------------------------------------- |
| Civil Code              | 2,122 of 2,122 | 0                | 3,717 of 3,740                              |
| Penal Code              | 452 of 452     | 11               | 2,056 of 2,112                              |
| Criminal Procedure Code | 566 of 566     | 5                | 2,431 of 2,494                              |
| TUO of Ley 27444 (2019) | 265 of 265     | 0                | 1,421 of 1,462                              |
| TUO of Ley 27444 (2026) | 244 of 244     | 0                | 1,387 of 1,458                              |

A law closes when it has no open annotation, each paragraph that does not match
has a decision, and each amending law of Congress has a bill or a recorded gap.
Work in this order:

1. Criminal Procedure Code. Follow the worklist below.
2. TUO of Ley 27444: the 2019 edition includes the six amending acts announced
   in the archived copy between 2020 and 2024. Its 2019 comparison has 41
   unmatched paragraphs. The 2026 edition has its own numbering and applies the
   May 13 errata. Its comparison with the July MINJUSDH edition has 71 unmatched
   paragraphs, including differences in the numeral labels printed in each
   edition.
3. Civil Code: the annotation queue is empty. The 23 remaining comparison
   differences have a [review record](cotejo-codigo-civil.md). Articles 2030
   through 2035 were repealed on July 13, 1995 and reinstated on April 19, 1996.
   [Ley 26497, Seventh Final Provision](https://portal.jne.gob.pe/portal_documentos/files/923b709c-99ac-4277-bd88-8986a8fd7462.pdf#page=83),
   [Ley 26589, article 1](https://www.leyes.congreso.gob.pe/documentos/Leyes/26589.pdf#page=1).
4. Penal Code: the 17 transfers under Ley 31146 take effect on March 31, 2021.
   The former article numbers lead to the earlier text, and Article 129-B
   includes the added numeral from that date. The changes to articles 102 and 36
   take effect on February 2, 2019 and February 14, 2020 respectively.
   [Ley 31146, articles 2–4](https://busquedas.elperuano.pe/dispositivo/NL/1939453-1),
   [D. S. 007-2019-JUS](https://busquedas.elperuano.pe/dispositivo/NL/1737282-3),
   [D. S. 004-2020-MINEDU](https://www3.congreso.gob.pe/Docs/DGP/DIDP/files/ds_004-2020-minedu.pdf#page=1).
   Dated queries show the May 7, 1992 repeal of articles 319–324 and their later
   use for distinct offenses. The abigeato chapter takes effect on August 3,
   1994, after the June 10 errata to Article 189-B. The archive also dates the
   other sourced chapter incorporations, including the genetic identification
   provisions in force on May 17, 2026.
   [Decreto Ley 25475, articles 22–23](https://www2.congreso.gob.pe/sicr/cendocbib/con3_uibd.nsf/78EF1A354B2A6A56052579900050EFF6/%24FILE/6_DECRETO_LEY_25475.pdf#page=20),
   [Ley 26326](https://www.leyes.congreso.gob.pe/Documentos/Leyes/26326.pdf),
   [Congressional register of amendments](https://www2.congreso.gob.pe/sicr/cendocbib/con2_uibd.nsf/771198DA8AB8D48A052577BD006EABC3/%24FILE/DLeg_635.pdf#page=178),
   [Ley 32595](https://busquedas.elperuano.pe/dispositivo/NL/2516162-1). Article
   243-B enters into force on March 24, 2002, sixty days after publication.
   Article 107 gains its final paragraph on May 8, 2015. Articles 271-A and
   272-A await the publication of the regulation under Ley 32329. The December
   25, 2026 ministerial resolution orders publication of the draft regulation.
   [Ley 27649, Eleventh and Sixteenth Provisions](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27649.pdf#page=15),
   [Ley 30323, article 1](https://busquedas.elperuano.pe/dispositivo/NL/1234092-2),
   [Ley 32329, Second Final Provision](https://busquedas.elperuano.pe/dispositivo/NL/2398238-3),
   [R. M. 2024-2026-IN, article 1](https://busquedas.elperuano.pe/api/visor_html/2586961-1).

For Penal Code article 36, Ley 29439 changes the heading, opening paragraph and
numeral 7. Ley 29988 adds numeral 9 in January 2013. The date of the repeal of
articles 262–267 follows article 109 of the Constitution and the third final
provision of Ley 26461. The gazette published the law on June 8, 1995. The
published text sets a deadline to issue regulations and gives no later effective
date. The SUNAT change log lists August 9, 1995 without explaining its basis.
The archive uses June 9 and keeps the discrepancy in this record.
[Ley 29439, article 1](https://www.leyes.congreso.gob.pe/Documentos/Leyes/29437.pdf#page=2),
[Ley 29988, First Modifying Provision](https://cdn.www.gob.pe/uploads/document/file/3270843/1c.%20ANEXO%201.%20Compendio%20Normativo_V11.05.2022_11-05-2022_20-13-32.pdf.pdf?v=1655497117#page=53),
[Ley 26461, Third Final Provision](https://www.sunat.gob.pe/legislacion/procedim/normasadua/gja-05/ctrlCambios/anexos/Ley26461.pdf#page=4),
[SUNAT change log](https://www.sunat.gob.pe/legislacion/procedim/normasadua/gja-05/ctrlCambios/cc-gja-05-26461-08.06.1995.htm).

The regulation published on July 6, 2016 starts the Ley 30299 version of article
279-C. For article 279, D. Leg. 1237 rewrote the same article in September 2015
before the regulation appeared. The archive displays the text of D. Leg. 1237
with a warning about the competing wording from July 6 through October 29, 2016.
D. Leg. 1244 supplies the text from October 30.
[Ley 30299, First and Second Modifying Provisions](https://busquedas.elperuano.pe/api/visor_html/1191480-1),
[D. Leg. 1237](https://busquedas.elperuano.pe/dispositivo/NL/1292707-7),
[D. S. 008-2016-IN](https://busquedas.elperuano.pe/dispositivo/SE/1400743-1),
[D. Leg. 1244](https://busquedas.elperuano.pe/dispositivo/NL/1447951-1).

Articles 296-A and 296-B first take effect on December 12, 1991 and return on
April 12, 1992 after their repeal on February 11. Article 331-A starts on
December 15, 1991 and also ends on February 11. Article 404 returns to its
original wording on February 11 and changes again on April 12. The archive
retains the former Article 394-A through October 6, 2004 and records its
rewording and transfer to Article 376-A on October 7. The same law repeals
articles 398-A and 398-B before those numbers are reused in 2017. Article 243-A
ends on July 10, 1999. Article 168-A starts on August 21, 2011 and changes on
July 12, 2014.
[D. Leg. 736](https://img.lpderecho.pe/wp-content/uploads/2024/01/DL-736-LPDerecho.pdf#page=1),
[D. Leg. 747](https://img.lpderecho.pe/wp-content/uploads/2024/01/DL-747-LP-Derecho.pdf#page=1),
[D. Leg. 762](https://img.lpderecho.pe/wp-content/uploads/2024/01/DL-762-LP-Derecho.pdf#page=1),
[Ley 25399](https://img.lpderecho.pe/wp-content/uploads/2024/01/LEY-25399-LP-Derecho.pdf#page=1),
[Decretos Leyes 25428 and 25429](https://img.lpderecho.pe/wp-content/uploads/2024/01/D-Ley-25429-LPDerecho.pdf#page=1),
[Ley 28355](https://www.leyes.congreso.gob.pe/Documentos/Leyes/28355.pdf#page=2),
[Ley 27153](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27153.pdf#page=7),
[Ley 29783](https://busquedas.elperuano.pe/dispositivo/NL/680588-1),
[Ley 30222](https://leyes.congreso.gob.pe/Documentos/Leyes/30222.pdf#page=1).

Ley 27765 repeals articles 296-A and 296-B on June 28, 2002. Ley 29037 reuses
article 296-B on November 20, 2007, the day after the implementing regulation
appears. Article 296 and numeral 6 of article 297 show the text of D. Leg. 982
for the intervals with competing wording. The queries display the source gap.
Ley 28002 repeals article 296-C on June 18, 2003. Ley 32250 updates numeral 7 of
article 297 and adds its last paragraph on January 20, 2025.
[Ley 27765, repealing provision](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27765.pdf#page=2),
[Ley 28002, article 3](https://docs.peru.justia.com/federales/leyes/28002-jun-16-2003.pdf#page=2),
[Ley 29037, First Final Provision](https://www2.congreso.gob.pe/sicr/cendocbib/con4_uibd.nsf/EE5DB1E29B4E030E05257CB30074CB39/%24FILE/13.pdf#page=13),
[D. S. 092-2007-PCM publication register](https://www.sunat.gob.pe/legislacion/resumen/2007/noviembre/nov20.htm),
[Ley 32250](https://busquedas.elperuano.pe/dispositivo/NL/2363369-3).

The replacement of article 310 and the addition of articles 310-A through 310-C
take effect on January 1, 2009. The rest of the title changes on October
3, 2008. Article 309 gains its fifth ground and new sentencing range on May
29, 2026. Article 401-C never takes effect. D. Leg. 1352 repeals the provision
that introduced it before the delayed effective date of Ley 30424.
[Ley 29263, Second Final Provision](https://www.leyes.congreso.gob.pe/Documentos/Leyes/29263.pdf#page=5),
[Ley 32615, Second Modifying Provision](https://busquedas.elperuano.pe/dispositivo/NL/2519873-1),
[Ley 30424, First Final Provision](https://www.leyes.congreso.gob.pe/Documentos/Leyes/30424.pdf#page=3),
[D. Leg. 1352, repealing provision](https://img.lpderecho.pe/wp-content/uploads/2023/08/DL-1352-LPDerecho.pdf#page=4).

Article 195 retains the last paragraph of D. Leg. 1215 until the change by Ley
30924 on March 30, 2019. The archive applies the intervening changes to numerals
3, 6 and 7 from November 7, 2016. Ley 27939 replaces the first two paragraphs of
article 441 on February 13, 2003. The third paragraph stays in force. Article
122-B has a recorded repeal from November 24, 2015 through January 6, 2017,
before D. Leg. 1323 reuses the number.
[D. Leg. 1215](https://elperuano.pe/normaselperuano/2015/09/24/1291565-5.html),
[D. Leg. 1245, article 2](https://busquedas.elperuano.pe/dispositivo/NL/1450260-1),
[Ley 30924](https://busquedas.elperuano.pe/dispositivo/NL/1754996-1),
[Ley 27939, article 8](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27939.pdf),
[Ley 30364](https://busquedas.elperuano.pe/dispositivo/NL/1314999-1).

The Penal Code and Criminal Procedure Code reference transcriptions read each
printed column in order. Both editions include the amendments published on their
cover dates. The archive compares the texts in force on November 9 and December
16, 2026 respectively. The archive also checks the exact paragraphs published
for the 11 Penal Code articles changed or added by D. Leg. 1744.
[Penal Code edition](https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=2),
[Criminal Procedure Code edition](https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=70003),
[D. Leg. 1744](https://busquedas.elperuano.pe/dispositivo/EX/2572858-2).

### Penal Code worklist

The [annotation queue](../revision/pe-codigo-penal-dl-635.tsv) has eleven
entries. It records source-backed treatment where a publication settles the text
and explicit gaps where commencement or text intervals remain unsettled.

| Rows                                  | Evidence and remaining work                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 29-A, 52 at H682692:2910 and :3916    | Ley 29499 makes commencement district-specific. The catalog has no district calendar model and `leyes ver` has no district option, so one date cannot be verified for each district. The source interval remains open until an official district calendar and implementation evidence establish the start. [Ley 29499](https://busquedas.elperuano.pe/dispositivo/NL/447517-2), [D. S. 013-2010-JUS](https://www2.congreso.gob.pe/sicr/cendocbib/con2_uibd.nsf/E231A21D0B93DE08052577BD006F7FB1/%24FILE/DS_013-2010-JUS.pdf), [R. M. 0163-2016-JUS](https://busquedas.elperuano.pe/dispositivo/NL/1403444-1).                                                |
| 29-A at H682692:2884                  | The capture has the article text but no incorporation citation at its heading. The later Ley 29499 note at H682692:2910 supplies the likely source, but its district-specific effective date does not identify a single incorporation date. The origin and date remain open.                                                                                                                                                                                                                                                                                                                                                                                 |
| 271-A, 272-A                          | The December 25, 2026 notice publishes a draft. The effective date awaits the approved regulation named by Ley 32329. [Ley 32329](https://busquedas.elperuano.pe/dispositivo/NL/2398238-3), [R. M. 2024-2026-IN](https://busquedas.elperuano.pe/api/visor_html/2586961-1).                                                                                                                                                                                                                                                                                                                                                                                   |
| 279                                   | The dates are known: D. Leg. 1237 starts September 27, 2015; Ley 30299 starts July 6, 2016; D. Leg. 1244 starts October 30, 2016. The captured Ley 30299 block precedes the D. Leg. 1237 block despite its later effective date. Applying both creates overlapping article text, so the July 6–October 29, 2016 query remains explicitly unverified. [Ley 30299](https://busquedas.elperuano.pe/api/visor_html/1191480-1), [D. S. 008-2016-IN](https://busquedas.elperuano.pe/dispositivo/SE/1400743-1), [D. Leg. 1237](https://busquedas.elperuano.pe/dispositivo/NL/1292707-7), [D. Leg. 1244](https://busquedas.elperuano.pe/dispositivo/NL/1447951-1).   |
| 296, 297                              | Ley 29037 starts November 20, 2007, after D. Leg. 982 on July 23. Its partial changes are printed before the later full D. Leg. 982 blocks in the capture. The current parser duplicates those full blocks; article 296's paragraph and article 297's numeral 6 remain unverified from November 20, 2007 through September 26, 2015. [Ley 29037](https://www2.congreso.gob.pe/sicr/cendocbib/con4_uibd.nsf/EE5DB1E29B4E030E05257CB30074CB39/%24FILE/13.pdf#page=13), [D. Leg. 982](https://busquedas.elperuano.pe/dispositivo/NL/87526-1), [publication date for D. S. 092-2007-PCM](https://www.sunat.gob.pe/legislacion/resumen/2007/noviembre/nov20.htm). |
| 52 at H682692:3904                    | The June 5, 2020 revision supplies a heading but no body paragraph in the captured text. Later versions contain body text. The historical interval is therefore open until the missing 2020 wording is matched to an official publication.                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Chapter heading under Title XVII, 359 | Ley 30997 renames Chapter Único as Chapter I on August 28, 2019. It leaves article 359's text untouched. The queue records this as a heading-level change. [Ley 30997, article 1](https://busquedas.elperuano.pe/dispositivo/NL/1801519-3), [Congressional technical sheet](https://leyes.congreso.gob.pe/Documentos/2016_2021/ADLP/Ficha_Tecnica_Espanol/30997-FTE.pdf#page=1).                                                                                                                                                                                                                                                                             |
| 307-A                                 | Ley 29263 repeals the earlier article on October 3, 2008. D. Leg. 1102 incorporates the illegal-mining article on March 15, 2012. The interval without an article text is source-backed. [Congressional amendment register](https://www3.congreso.gob.pe/Docs/DGP/DIDP/files/nir_2024-2025/nir_59_modificaciones_al_c%C3%93digo_penal.pdf#page=30), [Ley 29263](https://www.leyes.congreso.gob.pe/Documentos/Leyes/29263.pdf), [D. Leg. 1102](https://busquedas.elperuano.pe/dispositivo/NL/757871-1).                                                                                                                                                       |

The [comparison queue](../revision/pe-codigo-penal-dl-635-contraste.tsv) holds
56 paragraphs and headings. The [comparison record](cotejo-codigo-penal.md)
records an individual decision for every row. Seven rows name a primary-source
gap; the other rows record their comparison with the last-amending publication.
The Penal Code remains in review because the annotation queue and other
legal-text questions remain open.

[Ley 32314](https://busquedas.elperuano.pe/dispositivo/NL/2394851-2),
[Ley 30077](https://www.leyes.congreso.gob.pe/Documentos/Leyes/30077.pdf#page=5),
[D. Leg. 1513](https://busquedas.elperuano.pe/api/visor_html/1867337-1),
[Ley 32195](https://busquedas.elperuano.pe/dispositivo/NL/2354079-4),
[Ley 32615](https://busquedas.elperuano.pe/dispositivo/NL/2519873-1),
[Ley 32684](https://busquedas.elperuano.pe/api/visor_html/2530996-5),
[D. Leg. 1744](https://busquedas.elperuano.pe/dispositivo/EX/2572858-2).

### Criminal Procedure Code worklist

Run `python -m leyes revision pe-codigo-procesal-penal-dl-957` to get the exact
SPIJ lines. For every change, record the act, provision locator, date rule and
evidence. Check the affected text on both sides of the effective date.

| Batch                            | Units                                                       | Verification                                                                                                                                                                                   |
| -------------------------------- | ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Conditional commencement         | 473, 477, 480                                               | Find the implementing decree named in [D. Leg. 1757](https://busquedas.elperuano.pe/dispositivo/NL/2583679-3). Keep these amendments out of dated text until the trigger is sourced.           |
| Publication and replacement      | TP-III, 68, 261                                             | Dated text checked across the changes by Ley 32735, D. Leg. 1605, Ley 32181 and Ley 32255.                                                                                                     |
| Quoting and paragraph boundaries | 222, 472                                                    | The heading and numbered paragraphs are checked separately against D. Leg. 1735.                                                                                                               |
| Competing histories              | 289, 476-A, Segunda disposición modificatoria y derogatoria | Dated text checked. The first version of 476-A starts on the national commencement date under D. Leg. 1301.                                                                                    |
| Competing histories              | 230                                                         | Still open. The publication order and effective dates disagree for numeral 4. See below.                                                                                                       |
| Consolidation                    | 63 unmatched comparison paragraphs                          | Classify each mismatch as formatting, version date, source disagreement or missing text. The comparison queue retains the exact paragraphs.                                                    |
| Territorial commencement         | Judicial districts                                          | The [implementation calendar](vigencia-procesal.md) records the general dates and several exceptions. The archive still needs dated queries by district and the remaining national exceptions. |

The commencement search on December 25, 2026 found no decree implementing the
rule in article 6 of D. Leg. 1757. The decree that amended the same regulations
in February 2026 implements Ley 31990. Continue to show the prior text for
articles 473, 477 and 480 until the required publication is sourced.
[D. Leg. 1757, article 6 and Fourth Final Provision](https://busquedas.elperuano.pe/dispositivo/NL/2583679-3),
[D.S. 003-2026-JUS](https://busquedas.elperuano.pe/dispositivo/NL/2483144-1).

For article 230.4, Ley 30096 and its errata amend the text attributed to
Ley 30077. Ley 30171 then rewrites the same numeral on March 10, 2014. The
delayed implementation of Ley 30077 is dated July 1, 2014 in SPIJ. OSIPTEL
applied the Ley 30171 wording in 2016. The sources checked do not settle every
intermediate interval. The archive still warns about the overlapping texts.
[Ley 30077](https://elperuano.pe/normaselperuano/2013/08/20/976948-1.html),
[Ley 30096 and errata](https://leyes.congreso.gob.pe/Documentos/Leyes/30096.pdf#page=6),
[Ley 30171](https://www.leyes.congreso.gob.pe/Documentos/Leyes/Textos/30171.pdf),
[OSIPTEL Informe 202-GAL/2016](https://www.osiptel.gob.pe/media/xkwjqhzc/res107-2016-cd_inf202-gal-2016.pdf#page=3).

Keep the code under review until these batches pass and every remaining
exception has an official source. Verify historical queries across dates and
districts, then rerun `mise run check` and the coverage report.

### Congressional links and coverage

All 57 amending laws published since July 27, 2021 have a bill and a dated vote.
The bills for Ley 31333, Ley 31338 and Ley 31347 come from the 2016–2021
Congress. For Ley 31960, the bill page gives December 19, 2023 and the
publication register gives December 18. The archive records both dates and uses
December 18 as the publication date. The archive also links Leyes 27153, 29263,
29783, 29819, 29824, 29859, 29867, 29973, 29986, 29988, 30007, 30030, 30037,
30050, 30054, 30068, 30076, 30077, 30084, 30096, 30111, 30124, 30151, 30162,
30171, 30179, 30214, 30219, 30222, 30230, 30251, 30253, 30292, 30299, 30304,
30311, 30313, 30323, 30327, 30364, 30403, 30997, 31146 and 31312 to Congress
records with dated votes. Ley 27024 links to Executive Project 3869/98-PE; the
December 11 plenary record confirms its individual title and vote count. Ley
26993 links to Executive Project 3875/98-PE; the Justice Committee record gives
its proposed article 78 wording and the November 5 plenary record confirms
unanimous approval. Ley 26981 links to Project 3622/97-PE, whose own Congress
dossier gives the bill title and whose plenary record reports the September 24,
1998 vote. Ley 26926 links to Projects 1167/95-CR, 2640/96-CR, 2641/96-CR,
2644/96-CR, 2666/96-CR, 2668/96-CR, 2680/96-CR and 2950/97-CR; the January 28,
1998 plenary record names the individual proposal for each project and records
unanimous approval of the substitute text. Ley 26572 links to
[Project 640/95-CR, approved by unanimous vote on December 7, 1995](https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno/8E42873B977293D705257816005A1BFC/$FILE/PLO-1995-19A.pdf#page=77).
Ley 27048 links to Project 2708/96-CR. Its Congress dossier gives the project
title and lists Projects 2481, 2588 and 2591 as grouped initiatives. The
December 22, 1998 plenary record gives the four project numbers, their authors,
the collective subject and a vote of 54–6–7. Individual Congress dossiers with
the titles of Projects 2481/96-CR, 2588/96-CR and 2591/96-CR were not located;
the docket gap is recorded with the vote. Of the 302 distinct amending laws, 73
still need bill links or individual gap records. Ley 27054 links to Project
3278/97-CR and ten grouped initiatives. The official voting act identifies
Projects 3414, 3443, 3469, 3472, 3488, 3533 and 3627/97-CR, and Projects 4053,
4214 and 4250/98-CR. It records 75 votes in favor, none against and one
abstention on January 13, 1999. The December 22 agenda lists ten projects and
their authors, then separately records the request to include 4214/98-CR. The
plenary draft gives inconsistent suffixes for 4214 and 4250. No individual
project title records were located for Projects 3278, 3414, 3443, 3469, 3472,
3488, 3533, 3627, 4053 and 4250. The diary gives their collective subject. The
agenda describes 4214/98-CR as a proposal to modify the Code of Criminal
Procedure on homicide, negligent injuries and driving while intoxicated or
drugged.
[January 13 voting act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/Acta_Pleno/05256D7B00750443052566FB0001D35F),
[December 22 agenda](https://www2.congreso.gob.pe/sicr/apoycomisiones/agendaO.nsf/Agant/0394972c6e2c53f8052566e20004c4b7?Click=&OpenDocument=),
and
[plenary draft](https://www2.congreso.gob.pe/sicr/diariodebates/Publicad.nsf/2b66b8a68552546d05256f1000575a5c/05256d6e0073dfe9052576ce005e64d8?Click=&OpenDocument=).
Ley 27074 links to Project 3872/98-CR. The March 11, 1999 plenary record gives
its individual article 397 subject and records approval by 60–0–3.
[Plenary record](https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno/05256D6E0073DFE905256732000783B3/$FILE/SLO-1998-3.pdf#page=36).
Ley 27115 links to Projects 3991/98-CR and 4185/98-CR. The April 22 plenary act
records 57 votes in favor, 12 against and 19 abstentions. The Defensoría del
Pueblo identifies Beatriz Merino Lucero and Ana Elena Townsend Diez Canseco as
the respective authors and describes the proposals' shared subject. The
individual project titles were not located; the record names that gap.
[April 22 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/FDAAC7759A95B60A05256D810053DAF8),
[Informe Defensorial 21](https://www.defensoria.gob.pe/modules/Downloads/informes/defensoriales/informe_21.pdf#page=107),
[Congress law record](https://www.leyes.congreso.gob.pe/DetLeyNume_1p.aspx?xNorma=6&xNumero=27115&xTipoNorma=0).
Ley 27118 links to Project 3249/1997-CR. The April 8 plenary act attributes the
initiative to Flores-Araoz Esparza and records unanimous approval with 69 votes
in favor. The act prints 3249/1998-CR; the archive uses the number of the bill's
own page, December 1997, which the March 1999 plenary transcript also gives. The
law was published on May 23, 1999.
[April 8 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/4D9E0DC67646C4BC05256D810053DAF6),
[March 18, 1999 plenary transcript](https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno/05256D6E0073DFE905256739005AE169/$FILE/SLO-1998-4.pdf#page=2),
[Law 27118](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27118.pdf). Ley
27146 links to Project 4806/1998-PE, a proposal from the Executive. The June 3,
1999 plenary act records approval of the substitute text with 82 votes in favor,
none against and five abstentions. The law was published on June 24.
[June 3 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/1AA40F19C0F95B1005256D810053DB00),
[Law 27146](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27146.pdf). Ley
27151 links Projects 2029/96-CR and 3870/98-CR, attributed in the act to Estrada
Choque and Samalvides Dongo. The June 10 plenary act records unanimous approval
with 80 votes in favor and 83 members present; it gives no separate against or
abstention count. The law was published on July 7.
[June 10 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/67E9CE5F8B0936D405256D810053DB03),
[Law 27151](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27151.pdf). None
of the 302 has a nominal vote list transcribed in the archive. Ley 27184 links
Project 4607/98-CR, attributed in the plenary act to Alva Orlandini. On
September 30, 1999, the Pleno approved the article 458 amendment by 75–0–3, with
80 members present. The law was published on October 18.
[September 30 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/CC9EA286B2659E4705256D810053DB15),
[Law 27184](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27184.pdf). None
of the 302 has a nominal vote list transcribed in the archive. Ley 27186 links
Project 4877/98-CR, whose author Avendaño Valdez is named in the October 7
plenary act. The Pleno approved the amendments to articles 32 and 52 by 85–0–0.
The law was published on October 20.
[October 7 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/E9337135BF8C73C705256D810053DB16),
[Law 27186](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27186.pdf). Ley
27201 links Projects 3531 and 3561/97-CR. The November 4 plenary act records
approval of the Civil Code amendments by 62–6–17. The law was published on
November 14.
[November 4 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/DDECD10F01BC9EBA05256D810053DB1B),
[Law 27201](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27201.pdf). Ley
27202 links Project 4183/98-CR. On November 4, the Pleno resolved the
presidential observation and approved a modified substitute text by 80–0–1. The
law was published on November 15.
[November 4 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/DDECD10F01BC9EBA05256D810053DB1B),
[Law 27202](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27202.pdf). Ley
27225 links Project 5509/99-PE, presented by the Poder Ejecutivo. On December
14, the Pleno approved the final wording to amend articles 296-B and 402 by
68–16–12. The law was published on December 17.
[December 14 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/21DDB99381C6CA5505256D810053DB23),
[official law record](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27224.pdf).
Ley 27244 links Projects 3856, 4193 and 4233/98-CR. The vote heading uses
4233/98-CR, while the debate introduction says 4233/99-CR. On December 9, the
Pleno approved the substitute text on cultural heritage offenses unanimously,
with 93 votes in favor. The law was published on December 26.
[December 9 Diario de Debates](https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno/05256D6E0073DFE905256843000526C3/$FILE/PLO-1999-21.pdf#page=31),
[Law 27244](https://www2.congreso.gob.pe/sicr/cendocbib/con2_uibd.nsf/A9FC1BA552AFDE11052577E30074E77F/$FILE/7Ley27244.pdf#page=1),
[official Penal Code publication note](https://www2.congreso.gob.pe/sicr/cendocbib/con5_uibd.nsf/930F1C21337D6263052586F40028372A/$FILE/CODIGOPENAL.pdf#page=158).
Ley 27265 links Project 2505/96-CR. After the Executive observed the autógrafa,
the Pleno approved the corrected text on May 3, 2000, by 52–3–12. The law was
published on May 22, 2000.
[May 3 plenary act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/D0C0BCDAF26C230205256D810053DB27),
[Law 27265](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27265.pdf). Ley
27270 links Projects 4173 and 4184/98-CR. On May 4, the Pleno approved their
substitute text unanimously, with 65 votes. On May 10, it approved a
reconsideration by 69–2–4 to remove the redundant phrase “por su identidad
sexual” from article 323; the published law excludes that phrase. The law was
published on May 29.
[May 4 Diario de Debates](https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno/05256D6E0073DFE9052568D6001517A0/$FILE/SLO-1999-3C.pdf#page=1),
[May 10 Diario de Debates](https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno/05256D6E0073DFE9052568DB007649D1/$FILE/SLO-1999-4.pdf#page=3),
[Law 27270](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27270.pdf#page=1).
Ley 27287 links Project 4195/98-PE. On May 19, the Comisión Permanente approved
the new Law of Negotiable Instruments by 13–0–1 under delegated authority. Its
fourth modifying provision amended Penal Code article 215. The law was published
on June 19.
[May 19 Comisión Permanente act](https://www2.congreso.gob.pe/sicr/RedacActas/Actas.nsf/actas/A2B3B8A4221CC6AA05256D810053DB2C),
[Law 27287](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27287.pdf). None
Ley 27291 links Project 5650/99-CR. On June 1, the Pleno unanimously approved
the substitute text with 65 votes. The law was published on June 24.
[June 1 Diario de Debates](https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno/05256D6E0073DFE9052568F200148741/$FILE/SLO-1999-6C.pdf#page=29),
[Law 27291](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27291.pdf). Ley
27295 links Project 5763/99-CR. On June 22, the Pleno approved the substitute
text by 53–4–12. The law, which also amended Penal Code articles 209 and 211,
was published on June 29.
[June 22 Diario de Debates](https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno/05256D6E0073DFE905256906006FC9C6/$FILE/SLO-1999-9B.pdf#page=20),
[Law 27295](https://www.leyes.congreso.gob.pe/Documentos/Leyes/27295.pdf). None
of the 302 has a nominal vote list transcribed in the archive. The period totals
in `python -m leyes cobertura` count law links per instrument, so a law
modifying two instruments appears in both totals. Use
`expedientes.leyes_modificatorias()` for the distinct denominator.
[2016–2021 law register](https://www2.congreso.gob.pe/Sicr/TraDocEstProc/Expvirt_2011.nsf/D_v07?Count=1000&Expand=2&OpenForm=&Seq=1&Start=1),
[2023–2024 publication register](https://www3.congreso.gob.pe/Docs/DGP/GestionInformacionEstadistica/files/publicaciones-24/leyes-2023-2024.pdf#page=7).

The laws sourced so far are linked in `catalogo/expedientes.json`. Continue with
older laws in Congress registers and record a gap by law when no bill or dated
vote can be sourced. Use `python -m leyes expediente ley-<number>` to inspect a
link and `python -m leyes cobertura` to check the distinct-law denominator.

Take the year and suffix of a bill from the register of its Congress, never from
an act or from the date of the vote. The year is the first one of the
parliamentary year, so a bill of March 2009 is a 2008 bill. Before 2006 the
register prints most numbers without a suffix. The follow-up page of the bill
then gives its proposer, its legislature and its date.

The Civil Code comparison has a decision record. The Criminal Procedure Code and
the two TUO editions still need one for their respective queues. In the 2019 TUO
reference, some paragraphs cross columns that the PDF extraction reads out of
order. For example, the end of article 14.3 starts in the second column of
page 6. The July 2026 edition inserts running headings at page breaks and prints
the uncorrected labels for articles 116, 117 and 143. Remove the extraction
noise from the comparison and record the remaining differences.
[2019 TUO, official gazette](https://cdn.www.gob.pe/uploads/document/file/320709/DS_004-2019-JUS.pdf#page=6),
[2026 TUO, July edition](https://cdn.www.gob.pe/uploads/document/file/10399631/8441836-tuo-ley-27444-ley-procedimiento-administrativo-general-julio-2026-ok.pdf?v=1785866517),
[2026 TUO errata](https://busquedas.elperuano.pe/dispositivo/EX/2515226-1).

## Milestone 4: bill registers

Closes when each period since 1980 has a register or a statement that none
exists. The periods 2021-2026 and 2026-2031 are complete, with 16,174 bills, and
keep rejected, archived and withdrawn bills. The older bills are in other
systems of Congress. Start with 2016-2021, which contains 15 of the 36 reforms.

## Milestone 5: national backlog

The denominator is the list of El Peruano in
[`catalogo/inventario.csv`](../catalogo/inventario.csv), with 157 rows. One row,
the reader's guide, is not a law. The list does not contain every law in force.
Before this milestone closes, compare it with the index of SPIJ, which was not
obtained.

`python -m leyes inventario --estado pendiente` prints the backlog. Take it in
waves, and finish the open annotations of a wave before the next one:

1. **Codes**: Procesal Constitucional, Procesal Civil, Tributario, Niños y
   Adolescentes, Ejecución Penal, Responsabilidad de Adolescentes and Protección
   y Defensa del Consumidor.
2. **Organic laws of the State**: Poder Ejecutivo, Poder Judicial, Ministerio
   Público, Elecciones, Jurado Nacional de Elecciones, Municipalidades,
   Gobiernos Regionales, Defensoría del Pueblo and Contraloría, with the rules
   of the Congress and its two chambers.
3. **The other subjects**, by number of pending rows: Laboral (28),
   Administrativo, Medio Ambiente, Familia and the rest.

Codes come first because many other laws refer to them. The reader was built on
SPIJ's annotations of three codes, so it should need the fewest changes there.

## Routine work

Run these after each change in the law, and at least once a month:

1. Capture the Constitution and the codes again and ingest the differences.
2. Update the bill registers of 2026 and the national inventory.
3. Link new amending laws to their bills.
4. Run `mise run check`.

[Adding and updating sources](ingestion.md) has the commands.
