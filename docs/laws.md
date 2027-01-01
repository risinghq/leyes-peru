# Notes on the laws

What the sources say about particular laws: dates that needed a decision, text
that SPIJ omits or prints wrong, annexes left out, and gaps that no source found
so far closes. The figures are from December 29, 2026.
`python -m leyes cobertura` prints the current ones. The
[delivery plan](plan.md) lists the work that is still open.

## Constitution

The archive covers the original text of 1993, the transitory provisions, the 36
reforms, the later ordinary law and the rulings that changed the text. The main
text of ruling 050-2004-AI was not found at an official address.

The reforms had 88 votes, and 84 have a list of names. Four votes of 1994 and
1995 have a recorded gap: both rounds of Ley 26470 and of Ley 26472. The Diario
prints no list for them, and no vote sheet of those years was found.

Votes since 2014 have their names on the signed vote sheet in the file of the
bill, even when the Diario prints none.

The legal number of the Senate and of the Chamber of Deputies is in
`leyes/votaciones.py`, and the steps of an amending law use it. The vote files
of a reform do not name a chamber yet. The first reform that passes through both
needs that field.

## Civil, Penal and Criminal Procedure Codes, and Ley 27444

| Law                     | Articles       | Without a date | Paragraphs that match the reference edition |
| ----------------------- | -------------- | -------------- | ------------------------------------------- |
| Civil Code              | 2,122 of 2,122 | 0              | 3,722 of 3,740                              |
| Penal Code              | 452 of 452     | 6              | 2,091 of 2,113                              |
| Criminal Procedure Code | 566 of 566     | 3              | 2,456 of 2,490                              |
| TUO of Ley 27444 (2019) | 265 of 265     | 0              | 1,450 of 1,462                              |
| TUO of Ley 27444 (2026) | 244 of 244     | 0              | 1,451 of 1,457                              |

All of them are `verificado`. The Criminal Procedure Code started by judicial
district. Its text is dated from publication, and a
[calendar](vigencia-procesal.md) says where it applied on each date.

Records per law:

1. Criminal Procedure Code: its annotations are in the table below.
2. TUO of Ley 27444: the 2019 edition includes the six amending acts announced
   in the archived copy between 2020 and 2024. The 2026 edition has its own
   numbering and applies the May 13 errata.
3. Civil Code: articles 2030 through 2035 were repealed on July 13, 1995 and
   reinstated on April 19, 1996.
   [Ley 26497, Seventh Final Provision](https://portal.jne.gob.pe/portal_documentos/files/923b709c-99ac-4277-bd88-8986a8fd7462.pdf#page=83),
   [Ley 26589, article 1](https://www.leyes.congreso.gob.pe/documentos/Leyes/26589.pdf#page=1).
   Article 337 follows ruling 18-96-I/TC, which removes two of its three
   grounds. Article 557 keeps the original text, because Decreto Ley 26102
   announced a change and printed no text. Article 718 cites an errata notice of
   September 7, 1984 that was not found, so its wording follows SPIJ.
   [Ruling 18-96-I/TC](https://www.tc.gob.pe/jurisprudencia/1997/00018-1996-AI.html).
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
before the regulation appeared. The later publication prevails, so the archive
shows the text of D. Leg. 1237 and marks the Ley 30299 wording `sin efecto`. D.
Leg. 1244 supplies the text from October 30, 2016.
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
appears. Article 296 and numeral 6 of article 297 show the text of D. Leg. 982,
which was published after Ley 29037 and before that law took effect. Ley 28002
repeals article 296-C on June 18, 2003. Ley 32250 updates numeral 7 of article
297 and adds its last paragraph on January 20, 2025.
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

Ruling 00008-2025-PI/TC removes the criminal liability of adolescents from
articles 20 and 22 on January 24, 2026. D. Leg. 1743 replaces the opening of
article 20.3 and its items a) and b). Item c) and the closing paragraph stay in
force. Articles 129-F and 153-F regain their fifth ground, which SPIJ omits.
Article 46-B has an open question: D. Leg. 1513 limited its own validity, which
ended on August 23, 2023, and no source says which text returned.
[Ruling 00008-2025-PI/TC](https://tc.gob.pe/jurisprudencia/2026/00008-2025-AI.pdf),
[D. Leg. 1743](https://busquedas.elperuano.pe/dispositivo/EX/2572858-1),
[Ley 30963](https://leyes.congreso.gob.pe/Documentos/2016_2021/ADLP/Normas_Legales/30963-LEY.pdf#page=4),
[D. Leg. 1619](https://leyes.congreso.gob.pe/Documentos/2021_2026/Decretos/Legislativos/2023/DL-1619-2023-D.pdf).

The Penal Code and Criminal Procedure Code reference transcriptions read each
printed column in order. Both editions include the amendments published on their
cover dates. The archive compares the texts in force on November 9 and December
16, 2026 respectively. The archive also checks the exact paragraphs published
for the 11 Penal Code articles changed or added by D. Leg. 1744.
[Penal Code edition](https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=2),
[Criminal Procedure Code edition](https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=70003),
[D. Leg. 1744](https://busquedas.elperuano.pe/dispositivo/EX/2572858-2).

### Penal Code: annotations without effect on dated text

The [annotation table](../revision/pe-codigo-penal-dl-635.tsv) has 14 entries,
and none is `por revisar`. Two have no date in any source found so far, four
wait for a regulation, and eight have no effect on the dated text.

| Rows                                  | Evidence and remaining work                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 29-A, 52 at H682692:2910 and :3916    | Ley 29499 makes commencement district-specific. The calendar of its districts was not found, so both annotations stay `sin fecha`. Article 29-A appears from the first later act with a known date, and article 52 keeps the wording of Ley 27186. An official district calendar with evidence of implementation would settle them. [Ley 29499](https://busquedas.elperuano.pe/dispositivo/NL/447517-2), [D. S. 013-2010-JUS](https://www2.congreso.gob.pe/sicr/cendocbib/con2_uibd.nsf/E231A21D0B93DE08052577BD006F7FB1/%24FILE/DS_013-2010-JUS.pdf), [R. M. 0163-2016-JUS](https://busquedas.elperuano.pe/dispositivo/NL/1403444-1). |
| 29-A at H682692:2884                  | Ley 29499 added the article, with no known date. Dated text starts on June 5, 2020 with D. Leg. 1514.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| 271-A, 272-A                          | The December 25, 2026 notice publishes a draft. The effective date awaits the approved regulation named by Ley 32329. [Ley 32329](https://busquedas.elperuano.pe/dispositivo/NL/2398238-3), [R. M. 2024-2026-IN](https://busquedas.elperuano.pe/api/visor_html/2586961-1).                                                                                                                                                                                                                                                                                                                                                             |
| 296-A, 299                            | Ley 32195 awaits its regulation, and only a draft was published, on August 22, 2025. The prior text stays in force. [Ley 32195](https://busquedas.elperuano.pe/dispositivo/NL/2354079-4), [R. M. 0319-2025-MIDAGRI](https://busquedas.elperuano.pe/dispositivo/NL/2430532-1).                                                                                                                                                                                                                                                                                                                                                          |
| 279                                   | The dates are known: D. Leg. 1237 starts September 27, 2015; Ley 30299 starts July 6, 2016; D. Leg. 1244 starts October 30, 2016. D. Leg. 1237 was published later than Ley 30299, so its text prevails and the Ley 30299 wording has no effect. [Ley 30299](https://busquedas.elperuano.pe/api/visor_html/1191480-1), [D. S. 008-2016-IN](https://busquedas.elperuano.pe/dispositivo/SE/1400743-1), [D. Leg. 1237](https://busquedas.elperuano.pe/dispositivo/NL/1292707-7), [D. Leg. 1244](https://busquedas.elperuano.pe/dispositivo/NL/1447951-1).                                                                                 |
| 296, 297                              | Ley 29037 starts November 20, 2007, after D. Leg. 982 on July 23. D. Leg. 982 was published later and rewrote the same texts, so its wording prevails and the Ley 29037 wording of these two articles has no effect. [Ley 29037](https://www2.congreso.gob.pe/sicr/cendocbib/con4_uibd.nsf/EE5DB1E29B4E030E05257CB30074CB39/%24FILE/13.pdf#page=13), [D. Leg. 982](https://busquedas.elperuano.pe/dispositivo/NL/87526-1), [publication date for D. S. 092-2007-PCM](https://www.sunat.gob.pe/legislacion/resumen/2007/noviembre/nov20.htm).                                                                                           |
| 52 at H682692:3904                    | D. Leg. 1514 repeals only the second paragraph, which Ley 29499 added. That paragraph never had a date, so the repeal changes no dated text. The first paragraph stays in force.                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Chapter heading under Title XVII, 359 | Ley 30997 renames Chapter Único as Chapter I on August 28, 2019. It leaves article 359's text untouched. The table records this as a heading-level change without effect on dated text. [Ley 30997, article 1](https://busquedas.elperuano.pe/dispositivo/NL/1801519-3), [Congressional technical sheet](https://leyes.congreso.gob.pe/Documentos/2016_2021/ADLP/Ficha_Tecnica_Espanol/30997-FTE.pdf#page=1).                                                                                                                                                                                                                          |
| 307-A                                 | Ley 29263 repeals the earlier article on October 3, 2008. D. Leg. 1102 incorporates the illegal-mining article on March 15, 2012. The interval without an article text is source-backed. [Congressional amendment register](https://www3.congreso.gob.pe/Docs/DGP/DIDP/files/nir_2024-2025/nir_59_modificaciones_al_c%C3%93digo_penal.pdf#page=30), [Ley 29263](https://www.leyes.congreso.gob.pe/Documentos/Leyes/29263.pdf), [D. Leg. 1102](https://busquedas.elperuano.pe/dispositivo/NL/757871-1).                                                                                                                                 |

### Criminal Procedure Code: annotations checked

Run `python -m leyes revision pe-codigo-procesal-penal-dl-957` to get the exact
SPIJ lines. For every change, record the act, provision locator, date rule and
evidence. Check the affected text on both sides of the effective date.

| Batch                            | Units                                                       | Verification                                                                                                                                                                         |
| -------------------------------- | ----------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Conditional commencement         | 473, 477, 480                                               | Find the implementing decree named in [D. Leg. 1757](https://busquedas.elperuano.pe/dispositivo/NL/2583679-3). Keep these amendments out of dated text until the trigger is sourced. |
| Publication and replacement      | TP-III, 68, 261                                             | Dated text checked across the changes by Ley 32735, D. Leg. 1605, Ley 32181 and Ley 32255.                                                                                           |
| Quoting and paragraph boundaries | 222, 472                                                    | The heading and numbered paragraphs are checked separately against D. Leg. 1735.                                                                                                     |
| Competing histories              | 289, 476-A, Segunda disposición modificatoria y derogatoria | Dated text checked. The first version of 476-A starts on the national commencement date under D. Leg. 1301.                                                                          |
| Competing histories              | 230                                                         | Numeral 4 follows the order of publication. Numeral 3 was printed twice from January 31, 2026, and is corrected. See below.                                                          |
| Territorial commencement         | Judicial districts                                          | Closed. `ver --distrito` answers from the [calendar](vigencia-procesal.md), which also holds the articles that a law put in force early.                                             |

The commencement search on December 25, 2026 found no decree implementing the
rule in article 6 of D. Leg. 1757. The decree that amended the same regulations
in February 2026 implements Ley 31990. Continue to show the prior text for
articles 473, 477 and 480 until the required publication is sourced.
[D. Leg. 1757, article 6 and Fourth Final Provision](https://busquedas.elperuano.pe/dispositivo/NL/2583679-3),
[D.S. 003-2026-JUS](https://busquedas.elperuano.pe/dispositivo/NL/2483144-1).

For article 230.4, Ley 30096 and its errata amend the text attributed to
Ley 30077. Ley 30171 then rewrites the same numeral on March 10, 2014. SPIJ
dates the start of Ley 30077 on July 1, 2014, after both later laws. The later
publication prevails, so the Ley 30077 wording has no effect. OSIPTEL applied
the Ley 30171 wording in 2016, which agrees with that rule.
[Ley 30077](https://elperuano.pe/normaselperuano/2013/08/20/976948-1.html),
[Ley 30096 and errata](https://leyes.congreso.gob.pe/Documentos/Leyes/30096.pdf#page=6),
[Ley 30171](https://www.leyes.congreso.gob.pe/Documentos/Leyes/Textos/30171.pdf),
[OSIPTEL Informe 202-GAL/2016](https://www.osiptel.gob.pe/media/xkwjqhzc/res107-2016-cd_inf202-gal-2016.pdf#page=3).

### Bills and votes of these four laws

Of the 306 laws that amend these four, 298 have a bill and a dated approval, and
260 a tally. The 97 laws that amend only the seven codes below are counted
there. [`catalogo/expedientes/`](../catalogo/expedientes) holds the facts, the
sources and the doubts of each law. `python -m leyes expediente ley-<number>`
prints one law. The coverage counts links per instrument, so a law that amends
two instruments counts twice there.

What is missing:

- **Bills.** Eight laws have a recorded gap. For 25291, 25372, 25399 and 25404,
  the printed indexes of the Archive of Congress do not name the bill that
  became the law. For 26205, 26222 and 26223, the online Diario has no working
  session between June 1993 and January 1994. For 26447, the morning session of
  April 18, 1995 is missing. No online source found so far closes them. The next
  place to ask is the Archive of Congress.
- **Tallies before 2007.** 39 laws with a dated approval. The Diario prints no
  count for the approvals whose `detalle` says so. They stay without `votos`.
- **Lists of names.** 214 laws have at least one, in 422 lists. Congress
  publishes names since 2001. Thirteen tallies since then have no list, and
  `sin_lista` gives the reason for each.

Take the year and suffix of a bill from the register of its Congress, never from
an act or from the date of the vote. The year is the first one of the
parliamentary year, so a bill of March 2009 is a 2008 bill. Before 2006 the
register prints most numbers without a suffix. The follow-up page of the bill
then gives its proposer, its legislature and its date.

## Bill registers

The eight periods since 1995 are complete, with 57,049 bills, and keep rejected,
archived and withdrawn bills. The periods 1980-1985, 1985-1990 and 1990-1992
have the 10,742 rows of the six indexes that the Archive of Congress publishes.
An index gives the number, date, author and subject of a bill, and not its
outcome. In 126 rows the printed date is missing, does not exist or falls
outside the period.

An index lists only the files the Archive keeps. These numbers are missing, up
to the last number of each chamber:

| Period    | Senate | Deputies |
| --------- | ------ | -------- |
| 1980-1985 | 1,459  | 480      |
| 1985-1990 | 1,624  | 656      |
| 1990-1992 | 280    | 191      |

The file of the Deputies for 1980-1985 has 170 pages, and each says "of 340".
Its name ends in `-1`, but the Archive links no second part.

The period 1992-1995 is open: the historical archive has no view of it and no
index was found. For 1993 to 1995 the Diario names the bill in each debate.

The six indexes:
[Senate, 1980-1985](https://www3.congreso.gob.pe/Docs/Archivo/files/proyectos_ley-senado_republica_1980-1985.pdf),
[Chamber of Deputies, 1980-1985](https://www3.congreso.gob.pe/Docs/Archivo/files/diputados-1980-1985-1.pdf),
[Senate, 1985-1990](https://www3.congreso.gob.pe/Docs/Archivo/files/proyectos_ley_senado_1985-1990.pdf),
[Chamber of Deputies, 1985-1990](https://www3.congreso.gob.pe/Docs/Archivo/files/c%C3%A1mara_de_diputados_1985-1990.pdf),
[Senate, 1990-1992](https://www3.congreso.gob.pe/Docs/Archivo/files/senado_90-92.pdf),
[Chamber of Deputies, 1990-1992](https://www3.congreso.gob.pe/Docs/Archivo/files/copia_de_diputados_90-92.pdf).

## National inventory and index

The denominator is the list of El Peruano in
[`catalogo/inventario.csv`](../catalogo/inventario.csv), with 157 rows. One row,
the reader's guide, is not a law: it stays pending in the inventory and out of
the count, which leaves 156 laws. The archive holds the 156.

The list does not contain every law in force. On December 29, 2026 it was
compared with the subject index of SPIJ, which
[`catalogo/indice-spij.csv`](../catalogo/indice-spij.csv) keeps. The index has
2,181 laws, decree laws and legislative decrees. `python -m leyes indice` prints
the state of each one, and `--estado ausente` prints those the archive lacks.

The absent entries all appear under territorial demarcation. The title of each
one was read, and those without a title were opened. Each one concerns a single
place: it creates, annexes, renames or redraws its districts or provinces, so it
stays out. Three general rules were under that subject and are archived: Leyes
27795, 28920 and 29533. The index does not say which ones were repealed, so the
page of each was read:
[`catalogo/indice-descartes.csv`](../catalogo/indice-descartes.csv) keeps those
that are, with the act that repealed them. A law repealed with exceptions is
there too, with a note. The Código de Comercio is in the index without a number,
so these counts leave it out.

The archive took four laws from El Peruano, because SPIJ gives no open text of
them. It shows Leyes 28126 and 28175 only to its subscribers and links Leyes
28110 and 28920 to other documents. For these the comparison with the
publication only proves that the reader kept every word, since both sides are
the same text. The scan that Congress keeps was the second reading of the first
two.

It took 12 more from the scans of Congress, because SPIJ shows only an image of
them: Leyes 4428, 10395, 12633, 13770, 14084, 14104, 15641, 16447, 16699, 16700
and 26171, and D. L. 10959. The scans are under
`leyes.congreso.gob.pe/Documentos/Leyes/`, with five digits in the name, such as
`04428.pdf`. Each text was typed from the page image and compared word by word
with an OCR reading. Misprints stay as printed. The heading of the SPIJ page
gives the day of publication and the repeal, even when the text is an image. No
day was found for Ley 4428, so its start is counted from its promulgation. Ley
6278 and D. L. 17105 also show only an image, and they are repealed.

Leyes 29477, 29563, 29629 and 29744 took 13,950 norms out of the legal order. No
archived law and no entry of the backlog is in their lists. The gazette prints
the numbers in columns, and the archive writes them in that order, separated by
commas. Every number was compared with the gazette. SPIJ has 23 wrong ones, most
of them a neighbor printed twice, and each correction names both numbers.

Ley 24710, on extradition, stays in the archive with a notice. Book Seven of the
Código Procesal Penal rules the same matter since February 1, 2006, but D. Leg.
957 repeals only what opposes it and does not name the law.

## Seven more codes

The seven texts are `verificado`.

| Code                                | Articles   | Without a date | Paragraphs that match the reference edition |
| ----------------------------------- | ---------- | -------------- | ------------------------------------------- |
| Procesal Constitucional             | 124 of 124 | 0              | 493 of 493                                  |
| Procesal Civil                      | 840 of 840 | 0              | 2,312 of 2,333                              |
| Tributario                          | 194 of 194 | 1              | 1,985 of 1,998                              |
| Niños y Adolescentes                | 252 of 252 | 0              | 544 of 544                                  |
| Ejecución Penal                     | 148 of 148 | 9              | 591 of 608                                  |
| Responsabilidad de Adolescentes     | 183 of 183 | 2              | 994 of 997                                  |
| Protección y Defensa del Consumidor | 160 of 160 | 0              | 822 of 822                                  |

Of the 97 laws that amend only these codes, 83 have a tally. For the other 14
the record of the session prints no count, and `detalle` says so. 70 laws have
at least one list of names, in 163 lists. Two tallies since 2001 have no list,
and `sin_lista` gives the reason.

What is missing:

- **Tributario.** The SPIJ capture lacks the tables of infractions and sanctions
  I, II and III. The change to article 39 waits for the decree that D. Leg. 1533
  names.
  [D. Leg. 1533](https://busquedas.elperuano.pe/dispositivo/NL/2049959-3).
- **Ejecución Penal.** Nine changes wait for the adaptation of its regulation,
  D. S. 015-2003-JUS.
- **Procesal Civil.** D. Leg. 1070 changed the rules on conciliation by
  district. The archive uses August 27, 2008, the date of Lima, Trujillo,
  Arequipa and Cono Norte, and queries say so. The other districts follow
  official calendars that the archive does not hold.
  [D. Leg. 1070, First Final Provision](https://www.leyes.congreso.gob.pe/Documentos/DecretosLegislativos/01070.pdf).
- **Computed dates.** Two laws that amend the Código Procesal Civil give a
  number of days and no date. The archive counted them: Ley 30293 starts on
  February 10, 2015, except its change to article 167, which starts on June
  19, 2015. Ley 30201 starts on August 1, 2014.
  [Ley 30293](https://busquedas.elperuano.pe/dispositivo/NL/1182576-2),
  [Ley 30201](https://busquedas.elperuano.pe/dispositivo/NL/1088754-2).

SPIJ omitted text or printed it wrong in the Código Procesal Civil. The catalog
corrects it from the gazette:

- Ley 27524 rewrote two closing paragraphs of article 122, and D. Leg. 1384 the
  opening of article 827. SPIJ records neither.
- The ruling that struck numeral 1 of article 648 is 006-96-AI/TC. SPIJ prints
  006-97.
  [Ruling 006-96-AI/TC](https://tc.gob.pe/jurisprudencia/1997/00006-1996-AI.html).
- Articles 519 to 532 have their first text from the gazette, because SPIJ keeps
  only the text of Ley 27117.

## Organic laws of the State

The twelve texts are `verificado`: nine organic laws, and the rules of the
Congress and of each chamber, which El Peruano prints as one row.

| Text                             | Articles   | Without a date | Paragraphs that match the reference edition |
| -------------------------------- | ---------- | -------------- | ------------------------------------------- |
| Poder Ejecutivo                  | 48 of 48   | 0              | 376 of 376                                  |
| Poder Judicial                   | 304 of 304 | 0              | 1,044 of 1,049                              |
| Ministerio Público               | 107 of 107 | 0              | 312 of 315                                  |
| Elecciones                       | 394 of 394 | 0              | 1,082 of 1,084                              |
| Jurado Nacional de Elecciones    | 43 of 43   | 0              | 177 of 177                                  |
| Municipalidades                  | 166 of 166 | 0              | 988 of 988                                  |
| Gobiernos Regionales             | 92 of 92   | 0              | 602 of 610                                  |
| Defensoría del Pueblo            | 34 of 34   | 0              | 94 of 94                                    |
| Contraloría                      | 60 of 60   | 1              | 380 of 389                                  |
| Rules of the Congress            | 153 of 153 | 0              | 611 of 612                                  |
| Rules of the Chamber of Deputies | 197 of 197 | 0              | 743 of 743                                  |
| Rules of the Senate              | 204 of 204 | 0              | 793 of 793                                  |

No law amends the three sets of rules yet. The organic laws have 166 amending
laws that none of the laws above shares. Of these, 163 have a bill and a dated
approval, and 156 a tally. 122 have at least one list of names, in 271 lists.
Every tally since 2001 has its list.

What is missing:

- **Bills.** Three laws have a recorded gap: 23506, 25037 and 26270. `brecha` in
  the catalog names the sources that were searched.
- **Tallies.** For seven laws of 1995 to 1998 the record of the session prints
  no count, and `detalle` says so: 26535, 26567, 26624, 26636, 26640, 26819
  and 26966.
- **Contraloría.** Ley 30742 repeals the second paragraph of article 17 when the
  control office of each entity joins the Contraloría. No single date exists, so
  the paragraph stays `sin fecha`.
  [Ley 30742](https://www.leyes.congreso.gob.pe/Documentos/Leyes/30742.pdf).

Two first days in force needed a decision:

- **Rules of the Senate and the Chamber of Deputies.** They start on the day
  after the official results of the 2026 elections are published. The archive
  uses June 25, 2026, the day after the results for the Senate appeared, because
  the rules of the Congress speak of the results "de las elecciones para el
  Congreso". The presidential results came out on July 5.
  [Resolución 1412-2026-JNE](https://busquedas.elperuano.pe/dispositivo/NL/2528732-1).
- **Texto Único Ordenado of the judicial law.** D. S. 017-93-JUS appeared on
  June 2, 1993 without the text. The text appeared on July 20, so the archive
  starts it on July 21.

## Laboral

The 28 rows are verified. A row closes when the law and its regulation are both
in the archive.

- **Micro and small enterprises.** Ley 32353 replaces the consolidated text of
  D. S. 013-2013-PRODUCE from the day after its own regulation is published. No
  regulation was found up to December 28, 2026, so the consolidated text still
  rules. The archive holds both, and the text of the law says so. When the
  regulation appears, date the repeal and the start of the law.
- **Regulation of the Carrera Administrativa.** The sources disagree on the day
  D. S. 005-90-PCM was published. SPIJ gives January 18, 1990, the edition of El
  Peruano January 22 and Natlex January 17. The archive uses the day of SPIJ,
  because no scan of the gazette was found.
- **Regulation of the modalidades formativas.** SPIJ does not carry the annex of
  occupations of D. S. 007-2005-TR, and the text says so.
- **Annexes of telework and of safety at work.** SPIJ links the annexes of D. S.
  002-2023-TR and the forms of D. S. 005-2012-TR as PDF files. The archive holds
  neither, and both texts say so.
- **Annexes of the Servicio Civil.** SPIJ links annexes 1 to 3 of D. S.
  040-2014-PCM and the amounts of D. S. 138-2014-EF as PDF files. The archive
  holds neither, and both texts say so.
- **Bills.** Ley 25224 has a recorded gap. The Senate index lists bill 3028 on
  the same article, but does not say that it became the law.

## Administrativo

The 18 rows are verified.

- **Virtual sessions of 2020.** Their vote sheets are tables with tick marks,
  which the sheet reader does not parse. The three lists of Ley 31112 were read
  by eye, and each adds up to its printed tally.
- **Norms that SPIJ does not return.** Their text comes from El Peruano's own
  page. Later acts are applied from their publications, since no annotation
  announces them. Row 120020 is the first one made this way.
- **Cultural heritage, row 80006.** The reference edition leaves out Decreto
  Supremo 008-2024-MC. The archive has its text, compared word by word with the
  gazette of December 28, 2024.
- **Coercive enforcement, row 19.** The third paragraph of article 3 and the
  third transitional provision are suspended without an end date. The archive
  shows their text with that notice.
- **Tourism, row 70004, and cooperatives, row 120024.** SPIJ does not return
  these norms of 2025 and 2026. The text of both decrees comes from the special
  supplement of El Peruano, which is a PDF in two columns.
- **The consolidated text of cooperatives of 1991.** D. S. 001-2026-PRODUCE
  repeals it except numeral 3 of article 12 and article 73. The new text repeats
  both provisions, so the archive holds only the new one. The older versions of
  the law are not in the archive.

## Medio Ambiente

The 11 rows are verified: single-use plastic, beaches, animal welfare, vehicle
scrapping, renewable electricity, natural gas, the general environmental law,
environmental impact assessment, hydrocarbons, water resources and forestry.

- **Hydrocarbons.** The inventory names the consolidated text of D. S.
  042-2005-EM. It only gathers Law 26221 and its changes, so the archive holds
  the law with its own history.
- **The regulation of environmental impact assessment.** El Peruano published
  the decree without the regulation. The text is the one that the ministry sent
  to SPIJ.
- **The date of Law 29895.** SPIJ and Congress date it June 6, 2012. The scanned
  gazette is dated July 6, 2012, so its change to the general environmental law
  starts on July 7.
- **The edition of water resources.** Its cover is dated May 25, 2021, but it
  prints the changes of Law 31801, which started on June 27, 2024. The archive
  compares it on that date.
- **Water users.** Law 31801 starts the day after its regulation is published.
  Congress dates that publication June 26, 2024.
- **Forestry.** Law 29763 started with its regulations, on October 1, 2015.
  Seven articles and three transitional provisions started on July 23, 2011.

## Familia

The 6 rows are verified: paternity suits, physical punishment of children,
debtors of child support, older adults, children without parental care and
violence against women.

- **Debtors of child support.** Law 28970 starts 45 days after its publication,
  on March 13, 2007.
- **Its change by Law 31932.** The first vote, 86 to 0, has no list of names:
  the file of Congress repeats the sheet of the second one.
- **Older adults.** SPIJ omits the table of infractions of the regulation. The
  archive takes it from the gazette, one row to a line.
- **Children without parental care.** D. Leg. 1297 starts with its regulation,
  on February 11, 2018. Law 30690 amended it before that day, so its text is the
  first one in force.
- **Violence against women.** The archive holds the TUO of Law 30364 and applies
  each later change to the article of the TUO that carries the amended text. The
  reference edition prints articles 37 to 39 of Law 31439 over those of the TUO.

## Penal

The 5 rows are verified: human trafficking, sexual harassment, money laundering,
tax crimes and computer crimes.

- **Human trafficking.** Law 28950 rewrote articles of other laws. The archive
  keeps the wording it enacted. The reference edition prints their later wording
  or leaves them out.
- **Tax crimes.** The changes of the Criminal Procedure Code to D. Leg. 813
  start on July 1, 2006, the date set by Law 28671. Law 31740 repeals article 17
  from November 13, 2023, and the reference edition still prints it.
- **Sexual harassment.** Law 29430 added a disposition First-A. The archive
  keeps it apart from the First.

## Tributario

The 5 rows are verified: municipal taxes, the early recovery of sales tax, the
fight against tax evasion, the banking law and payment receipts, whose
regulation 85 later acts amend.

- **Payment receipts.** Resolution 255-2015/SUNAT gives no start date for its
  changes to the regulation. The archive starts them on October 1, 2015, and
  `criterio` gives the reason. The original publication of 1999 was not found,
  so its typing errors are recorded without an official source.

- **Votes on Law 27693 and Law 31143.** Congress publishes only the attendance
  of the first vote on Law 27693, of March 6, 2002. The address of the two votes
  on Law 31143, of December 30, 2020, gives no sheet. The archive has no tally
  for these three.

- **Municipal taxes.** Law 29363 changes the property tax, which is annual. The
  archive starts it on January 1, 2010, because article 74 of the Constitution
  delays such changes to the next year.
- **Annexes.** The archive leaves out two annexes of D. S. 084-2007-EF, the
  model contract and the list of activities, and the appendix of D. S.
  150-2007-EF. Both texts say so.
- **The second vote on Law 28976.** The transcript says 12 abstentions and the
  sheet says 5. The archive uses the sheet.

## Digital

The 5 rows are verified, each law with its regulation: digital signatures,
commercial e-mail, broadband, personal data and digital government.

- **Digital certificates.** SPIJ drops the last two paragraphs of article 16 of
  D. S. 052-2008-PCM. D. S. 029-2021-PCM ends the article with an ellipsis, so
  the paragraphs remain in force and the archive keeps them.
- **Personal data.** D. S. 016-2024-JUS starts on March 30, 2025, 120 days after
  its publication. A notice of El Peruano says March 31.

## Short texts of other subjects

Seventeen rows are verified, 26 texts in total. They are prior consultation,
equal opportunities, reading and books, rondas campesinas, non-contentious
notarial matters, nationality, cemeteries, citizen participation, port work,
arbitration, unfair competition, bureaucratic barriers, the use of force by the
armed forces and by the police, justices of the peace, labor procedure, and
consumers of financial services.

- **Citizen participation.** Law 27520 repeals Laws 26592 and 26670 and restores
  the text of Law 26300. SPIJ only mentions it, so the archive takes the
  restored articles from the original law.
- **Equal opportunities.** One paragraph of article 11 of Law 32535 starts on
  July 6, 2026, the day after the results of the elections were proclaimed. The
  rest of the law follows the ordinary date.
- **Nationality.** Law 32421 repeals Law 26574 on the day after its regulation
  is published. No regulation was found on December 28, 2026, so Law 26574 is
  still in force.
- **Prior consultation.** A ruling on a popular action annulled the fifteenth
  final provision of D. S. 001-2012-MC with retroactive effect.
- **Reading and books.** The printed edition also has Law 31893, D. S.
  003-2024-MC and D. S. 058-2024-EF. The row names only Law 31053, so the
  archive has that law and its regulation.
- **Votes without names.** The record of the Permanent Committee on Law 28710,
  of February 2, 2006, and the record of the first vote on Law 31699 give only
  the total.

Thirteen more rows add 23 texts. They are divorce before a mayor or a notary,
judicial review of administrative acts, outsourcing, business licenses,
simplified closed companies, land transport, formal property, telehealth, the
association of journalists, the national supply system, safety inspections of
buildings, the compensation fund for traffic accidents, and mining rights.

- **Outsourcing.** The ruling on Popular Action 30989-2023 Lima annulled D. S.
  001-2022-TR. The earlier text of five articles returns on May 25, 2026, the
  day after the ruling was published. No source gives it retroactive effect.
- **National supply system.** Several articles of D. S. 217-2019-EF wait for
  directives that the regulation does not name. The archive shows them from
  October 13, 2019, and the text says so.
- **Old laws without a vote.** Law 25002 has no confirmed bill. Its record lists
  three that may match.
- **Dates not confirmed.** No official PDF was found for Laws 32598 and 32616 or
  for D. Leg. 1707 and 1758. They have the ordinary date.

## Medium and long texts

The 29 rows are verified, 52 texts in total: political organizations, the career
of prosecutors, the law and the general regulation of the public registries, the
regulations of the registries of real property, vehicles and companies,
companies, insolvency, universities, negotiable instruments, military service,
police discipline, universal health insurance, general health, the identity
registry, the career of teachers, casinos, copyright, the regularization of
buildings, conciliation, access to public information, urban development and
building permits, fishing, the traffic regulation, migration, the national
pension system, civil aviation, the police and public procurement. From military
service on, each row has its regulations too.

- **Political organizations.** Law 28711 starts on July 28, 2006, the day its
  article 2 names. Two changes of Law 29490 waited for the end of the elections
  of 2011, which the electoral court declared on December 13 of that year.
- **Company registry.** Resolution 00272-2026-SUNARP/SN starts on January
  1, 2027. Its articles 35, 35-A and 122 wait for computer systems that have no
  date, so the archive shows them as pending.
- **Vehicle registry.** Resolution 165-2013-SUNARP-SN changed the regulation
  before it started and moved its start to August 15, 2013.
- **Insolvency.** D. Leg. 1511 starts on June 8, 2020, the day after its
  regulation was published. D. Leg. 1189 starts 60 days after publication,
  except its change of article 74, which starts on August 22, 2015.
- **General health.** Law 26842 starts on January 16, 1998, but its articles 49
  to 75 and 88 to 95 start on July 21, 1997.
- **Waiting for a regulation.** D. Leg. 1568 and 1595, on buildings, start a
  number of days after their regulations. No approved regulation was found, so
  the archive shows their changes as pending.
- **Casinos.** Law 28945 repeals Law 28872 and keeps the text it gave to
  articles 36 to 39. The archive has annexes A to D of the regulation. It leaves
  out E, F and G, which are forms, and the table of infractions of annex H.
- **Conciliation.** Law 26872 starts on January 12, 1998. D. Leg. 1070 repealed
  its chapters V and VI on August 27, 2008. Its regulation is the consolidated
  text of 2021, read from a copy of the official supplement.
- **Changes that SPIJ omits.** Two decrees change the traffic regulation without
  a note there: D. S. 034-2019-MTC, article 299, and D. S. 006-2025-MTC,
  article 105. SPIJ also leaves out article 2 of D. S. 023-2021-MTC. The archive
  takes the three from the gazette.
- **Traffic annexes.** The tables of infractions are not in the archive. Only
  the articles are.
- **Migration.** The changes of D. S. 003-2023-IN and 004-2023-IN start on
  October 23, 2023, except item 67.5 of the regulation, which starts on
  April 28. The changes of D. Leg. 1687 wait for the regulation to be amended,
  so the archive shows them as pending.
- **Pensions.** SPIJ dates D. L. 20604 on May 7, 1974, the day it was signed.
  The archive uses May 8, the publication date in the official edition. Its
  article 5 applies the new texts back to May 1, 1973. The archive dates them
  from May 9, 1974, and the act records that clause. The changes of D. S.
  310-2022-EF start on January 1, 2023. SPIJ lost the plus sign and the fraction
  bar of the formula in article 54 of the regulation, so the archive takes that
  formula from the official edition.
- **Civil aviation.** SPIJ cut four provisions of Law 28525, and the archive
  takes them from the gazette. The regulation's technical annexes and the
  resolution printed with it are not in the archive.
- **Public procurement.** Law 32069 and its regulation start on April 22, 2025.
  Four final provisions and the amending one start on June 25, 2024. The change
  of Law 32732 waits for the regulation, so the archive shows it as pending.
  SPIJ prints it as in force. The annexes of the regulation are not in the
  archive.
- **Police.** Law 32758, on article 45, is the first archived law that passed
  through both chambers. Its record joins the docket of each one.
- **One date for each act.** SPIJ printed a wrong publication date for Law 27616
  and D. Leg. 1451 in four texts. They are fixed, and the check now stops when
  two texts give one act different dates. The gazette also corrects two dates of
  SPIJ: D. U. 001-2002 came out on January 5, 2002, and Ley 31025 on June
  18, 2020.
- **A lost quotation mark.** SPIJ left out the mark that closes an added block
  in Ley 27692 and D. Leg. 1343, so the provisions after it took the date of the
  later act. They start on April 13, 2002 and January 8, 2017. `check` now stops
  at an open block.
- **Ley 26671.** It ended article 1 of Ley 26447 on October 15, 1997. SPIJ does
  not note it, and the copy of Congress proves it.
- **Votes.** The Permanent Commission marks some votes by hand on a printed
  table. Those lists were read by eye and add up to the totals on the sheet.

## Laws that only SPIJ lists

These are the 143 absent laws that the index prints under three or more
subjects, the Código de Comercio and the Código de Justicia Militar Policial.
Six of the 145 are not archived. The other 139 are.

No annotation is open and none lacks a date: 15 wait for a regulation and 14
have no effect on the dated text.

The state of each depends on a text outside SPIJ:

- **Never amended, 53 laws.** Each was compared with its publication and is
  `verificado`. Those publications are scans. A program read them, and every
  passage that differed from the archive was then read on the image. A mistake
  that the program and SPIJ share would not show.
- **Amended, 86 laws.** El Peruano has no compilation of them. Each needs its
  publication and that of every act that gave it text. All have them, match them
  in all their versions and are `verificado`. The Código de Comercio has a
  private printing instead of the official one.
- **Electric concessions.** SPIJ prints definition 17 of D. L. 25844 again, in
  the words of Resolution 244-2016-OS-CD. A resolution of the regulator does not
  amend a law, so the archive leaves that text out.

The six left out:

| Law         | Reason                                                                                                                                |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Ley 28237   | Ley 31307 repealed it, published on July 23, 2021                                                                                     |
| Ley 9024    | D. Leg. 957 repealed it district by district. Old cases may still use it                                                              |
| D. Leg. 638 | The same rule as Ley 9024                                                                                                             |
| Ley 29426   | Ley 32114 repealed it, published on September 3, 2024, from 90 days later                                                             |
| Ley 28411   | D. Leg. 1440 repealed it from January 1, 2019, except final provisions 4, 7, 8, 10, 12 and 13 and transitory ones 2, 3, 4, 6, 7 and 9 |
| Ley 26891   | Leyes 27082 and 29477 repealed it. The index prints it as Ley 26821 (H661021). The real Ley 26821 is H775246, and it is archived      |

The index has a second wrong number: H921099 is Ley 28778, not Ley 28779.

- **Votes.** 173 laws of Congress amend only these texts. Of these, 164 have a
  bill and a dated approval, and 159 a tally. 132 have a list of names, in 264
  lists. Nine have a recorded gap: 6190, 6500, 7566, 13253, 16123, 16587, 23327,
  25008 and 25411. The record of the Permanent Commission gives only the total
  for 27887, 28322, 28329 and 28337.
- **A tie on the board.** The board of Ley 32434 shows 35 to 35. The law passed
  with the votes stated aloud, which `votos_finales` holds.
- **Código de Comercio.** It is compared with the Spanish text in
  [The Commercial Laws of the World](https://archive.org/details/commerciallawsof05scru),
  volume 5, printed in London in 1911. Four readings of its pages were put to a
  vote, and the doubts were read on the image. Where SPIJ and that edition
  differ, the
  [Spanish code of 1885](https://www.boe.es/buscar/act.php?id=BOE-A-1885-6627),
  which Peru adapted, helped to decide. SPIJ had about 350 slips. Some turned
  the rule around, as in articles 386 and 787, which had lost a "no". The
  corrections of Ley 1175 apply from the start.
- **Its repealed sections.** SPIJ omits articles 64 to 115, 434 to 556 and 883
  to 952. The archive takes them from the edition of 1911 alone, with its
  misprints: "en juez mandará" in article 944, for example. Article 119 was
  hidden inside 118.
- **The printing of 1902.** HathiTrust has the
  [official edition](https://catalog.hathitrust.org/Record/100353907), but opens
  it only inside the United States. The code in the library of Congress, number
  018520, is the one of 1853. The copies of the OAS and of esford.pe are
  transcriptions without an official source.
- **Article 307 of the Código de Comercio.** Ley 23327 replaced one paragraph,
  and SPIJ shows it as the whole article. The other two ruled until 1984.
- **Military code of 1980.** The copy of SPIJ for D. L. 23214 has about 150
  slips, corrected from the page images of Congress. Some turned the rule
  around, as in articles 122 and 720. The Constitutional Court put off the
  effect of ruling 0023-2003-AI for twelve months, so its articles fall on
  October 31, 2005.
- **Military code of 2006.** Leyes 28934 and 29182 put off the procedural part
  of D. Leg. 961. It starts on July 10, 2009, a reading of both laws together.
  No other law that puts it off was found.
- **Companies book.** Ley 16123 only authorised it, and no source gives the day
  it started. The archive uses August 2, 1967, the first date that proves it was
  in force. Earlier dates show a notice.
- **Own start dates.** Among others, D. Leg. 1278 starts on December 22, 2017,
  D. Leg. 1435 on January 5, 2019 and D. Leg. 932 on September 20, 2004. The
  date of Ley 26361, June 24, 1995, comes from a search summary. The decree
  itself, D. S. 105-95-EF, was not opened.
- **Two dates for D. L. 25950.** The copy of Congress says it was published on
  December 14, 1992, and SPIJ says December 13. The archive follows SPIJ. The
  gazette of those days was not seen.
- **Acts not found.** The decree that regulates article 9 of D. Leg. 1310, and
  the act that completes the restructuring named by Ley 27617. Both texts show a
  notice. Only a draft of the regulation of D. Leg. 1670 was found.
- **No deferral clause found.** D. L. 770, D. L. 26002 and Ley 13253 have the
  ordinary date. Their scans were read only in part.
- **Laws without a repeal.** Some of these laws approve a treaty or ruled for a
  limited time. No act repeals them, so the archive keeps them.

## Laws of the backlog with their own start date

Some laws archived from the index of SPIJ wait for a regulation or for a date.
Each `ficha.json` has the day, and `comienzos` has the parts that start apart.

- **They wait for a decree.** The archive counts from the decree that each law
  names: D. Leg. 1326 starts on November 24, 2019, with D. S. 018-2019-JUS; D.
  Leg. 1284 on April 27, 2017, with D. S. 009-2017-VIVIENDA; D. Leg. 1304 on
  October 10, 2017, with D. S. 015-2017-PRODUCE; and D. Leg. 943 on September
  18, 2004, with Resolution 210-2004/SUNAT. Articles 7 to 12 of D. Leg. 1359
  start on December 10, 2018, with D. S. 017-2018-VIVIENDA.
- **Ley 29239.** It starts on October 13, 2011, 120 days after D. S.
  008-2011-PRODUCE. The day of that decree, June 15, 2011, comes from a
  resolution of the ministry. The gazette was not seen.
- **D. Leg. 1024.** It starts on October 29, 2008, 90 working days after its
  publication. The count leaves out weekends, July 28 and 29, and October 8.
- **Ley 28301.** It starts with the first Código Procesal Constitucional, on
  December 1, 2004. The copy of Ley 28237 at Congress cannot be read as text, so
  the clause was read in the copy of the Constitutional Court.
- **Ley 29816, article 5.** D. U. 017-2019 changes it from June 25, 2020, 150
  days after D. S. 005-2020-EF was published. The second transitory provision
  delays only part of a paragraph, on the balance of 2012, and the archive does
  not date that part.
- **Ley 26487, articles 8 and 12.** Leyes 27370 and 27369 suspended them for the
  appointment of a chief in 2000. Neither law says when that ends. For article 8
  the archive uses December 7, 2000, the day the new chief took office, which
  comes from a transcript of Congress.
- **Ley 27669.** Its fe de erratas was not found.
- **They wait for their regulation.** Ley 28024 starts on January 19, 2004, with
  D. S. 099-2003-PCM; Ley 30003 on February 16, 2014, with D. S. 007-2014-EF; D.
  Leg. 1266 on February 25, 2017, with D. S. 004-2017-IN; D. Leg. 1693 on March
  29, 2025, with D. S. 292-2024-EF; and Ley 32123 on September 6, 2025, with D.
  S. 189-2025-EF. Articles 4 to 17, 19 and 23 of D. Leg. 1504 start on June 12,
  2023, with D. S. 016-2023-SA.
- **D. Leg. 1213.** Most of it waited for a regulation until Ley 31615 put it in
  force on January 14, 2023, 60 days after that law was published.
- **They start some days after their publication.** Ley 30037 on September 5,
  2013; Ley 30078 on November 19, 2013; D. Leg. 1220 on October 24, 2015; and D.
  Leg. 1617 on March 20, 2024.
- **Ley 30424.** It starts on January 1, 2018. The law said July 1, 2017, and D.
  Leg. 1352 changed that day before it came.
- **Ley 32434.** Its tax provisions start on January 1, 2026. The law does not
  list them. The archive counts articles 11 to 16 and the twelfth final
  provision, which deal with the income tax and the sales tax.
- **Parts without a date.** Articles 8 to 21 of D. Leg. 1747 and article 13 of
  Ley 32123 wait for a decree that was not found. `suspensiones.json` keeps them
  out of force.
- **D. Leg. 1084.** D. U. 019-2011 changed it for a limited time. The first text
  of articles 15, 16 and 17 returns on May 1, 2012.
- **Customs, D. Leg. 1053.** It starts on March 17, 2009, with its regulation,
  D. S. 010-2009-EF. Article 31 and the first final provision start on June 28,
  2008, and paragraph a) of article 150 on August 26, 2008. Paragraph d) of
  article 31 waits for the regulation.
- **Ley 27688.** It starts on December 18, 2002, with its regulation, D. S.
  011-2002-MINCETUR. The gazette of that decree was not seen. Its date comes
  from pages of SUNAT, and the text of Ley 28629 agrees with it.
- **They name a day or a term.** Leyes 29108 and 29173 start on January 1, 2008;
  Ley 30077 on July 1, 2014; and D. Leg. 937 on January 1, 2004. Ley 27728
  starts 90 days after its publication, on August 22, 2002; Ley 28278 after 120
  days, on November 13, 2004; and D. Leg. 862 after 45 working days, on December
  26, 1996. Articles 9 to 14 of Ley 27853 start on January 1, 2004. Ley 26848
  starts 30 days after its publication, on August 28, 1997. D. Leg. 910 and its
  regulation, D. S. 020-2001-TR, start on July 1, 2001.
- **Ley 28991, article 17.** The special early retirement ran from May 29, 2007,
  when D. S. 063-2007-EF published the regulation, to December 31, 2008.
- **Ley 30021, articles 8 a) and 10.** They wait 120 days after the regulation
  is in force. D. S. 017-2017-SA was published on June 17, 2017 and names a term
  of six months. The day depends on how both terms are counted, so `aviso` gives
  the rule and no date.
- **Police career, D. Leg. 1149.** It starts on January 1, 2013, and its
  articles 36 to 38 a year later. Its errata says that the changes of D. Leg.
  1230 start in 2016, except numeral 31 of article 3.
- **Ley 28359, article 45.** Ley 28418 delayed it to January 1, 2005, when the
  law was already in force. `suspensiones.json` has the period.
- **Electronic surveillance, D. Leg. 1322.** It starts by judicial district. The
  archive dates its text from publication and says so in `aviso`.
- **D. L. 25844, definition 12.** D. Leg. 1041 added two paragraphs on firm
  power. The first waited 18 months from the end of an auction whose date is
  unknown, and D. U. 032-2010 removed both on April 30, 2010.
- **D. Leg. 1130.** D. Leg. 1236 was to repeal it 90 working days after its own
  regulation was published. That regulation was not found, and D. Leg. 1350
  repealed D. Leg. 1236, so the archive leaves that repeal out.
- **They wait for a regulation.** Each starts the day after its regulation was
  published, a date read in the booklet of that day. `comienzos` has the parts
  that started earlier.

  | Law          | Starts             | Regulation              |
  | ------------ | ------------------ | ----------------------- |
  | Ley 26935    | January 1, 1999    | D. S. 024-98-ITINCI     |
  | Ley 27767    | January 19, 2003   | D. S. 001-2003-MIMDES   |
  | Ley 28905    | February 9, 2008   | D. S. 021-2008-EF       |
  | Ley 29022    | November 14, 2007  | D. S. 039-2007-MTC      |
  | Ley 30952    | August 6, 2019     | D. S. 023-2019-VIVIENDA |
  | Ley 31564    | July 20, 2023      | D. S. 082-2023-PCM      |
  | D. Leg. 1203 | March 24, 2018     | D. S. 031-2018-PCM      |
  | D. Leg. 1252 | February 24, 2017  | D. S. 027-2017-EF       |
  | D. Leg. 1399 | January 12, 2019   | D. S. 007-2019-EF       |
  | D. Leg. 1684 | September 14, 2025 | D. S. 116-2025-PCM      |

- **More that name a day or a term.** Ley 27130 starts on July 1, 1999. Ley
  28530 starts 120 days after its publication, on September 22, 2005, and Ley
  28559 after 30 days, on July 28, 2005. Chapter V of Ley 28561 starts on
  January 1, 2006.
- **D. Leg. 1341.** It starts 15 days after the change to the procurement
  regulation, D. S. 056-2017-EF, was published on March 19, 2017. Its changes to
  D. Leg. 1252 therefore start on April 3, 2017.
- **Ley 29022, telecommunications infrastructure.** It was made for four years,
  so it lapsed on November 15, 2011, a day after its fourth anniversary. Ley
  29868 restored it on May 30, 2012. Its `aviso` says that the current term ends
  in May 2032.
- **Ley 27131, article 5.** It expired on August 31, 1999, the day the article
  names.
- **Corrections of 1998.** The booklet shows that SPIJ miscopied Leyes 26983,
  26997, 27005 and 27040. In article 13 of Ley 26983 the word is "supresión",
  not "suspensión". Article 13.2 of Ley 27005 denies both "compensación" and
  "devolución".
- **Ley 28579, Fondo MIVIVIENDA.** Its `aviso` says when the fund became a
  company. That date comes from the fund's annual report, not from the gazette.

## Consolidated texts in place of the decrees they order

The archive holds the consolidated text that courts and ministries cite, not the
decree it orders.

| Consolidated text                       | Orders      | Compared with                                                            |
| --------------------------------------- | ----------- | ------------------------------------------------------------------------ |
| Telecommunications, D. S. 013-93-TCC    | D. Leg. 702 | A copy typed for Congress                                                |
| Mining, D. S. 014-92-EM                 | D. Leg. 109 | Two editions of the ministry and the decrees of 1981 and 1991 it gathers |
| Sales and excise taxes, D. S. 055-99-EF | D. Leg. 821 | The gazette of April 15, 1999, and the text that SUNAT publishes         |

- **Old numbers.** Some laws cite the decree and not the consolidated text. Ley
  32387, for one, changes D. Leg. 821.
- **Telecommunications.** SPIJ misplaces or omits three changes of 2020: numeral
  18 of article 75 and numerals 10 and 11 of article 87. The archive takes them
  from the gazette. The gazette of 1993 was not seen.
- **Mining.** The gazette of 1992 was not seen. About 20 paragraphs of 1992 that
  were later replaced rest on SPIJ alone. D. Leg. 1010 started on October 11,
  2008, with its regulation. By then D. Leg. 1054 had replaced three of the
  articles it changed.
- **Sales tax, appendices.** The archive leaves out the lists of goods and
  rates. They change by decree, and `aviso` links to the copy of SUNAT.
- **Sales tax, rate.** Ley 32387 lowers the rate by half a point a year from
  2026 to 2029, but prints only the final 14 %. Article 17 shows 16 % until the
  end of 2028, and `aviso` gives the rate of each year.
- **Sales tax, changes that wait.** No resolution of SUNAT that starts D. Leg.
  1669 was found, nor the regulation of article 49-B, added by D. Leg. 1623.

## Notes of SPIJ on tacit repeal

A letter of a ministry that calls a law tacitly repealed is an opinion. The
archive keeps the law in force, and `aviso` cites the letter. For a decree law
that approves a treaty, the archive has the decree and not the treaty.

## Start clauses

On December 28, 2026 the start clause of each amending law was read again in its
official PDF and compared with the archive. Five laws had the ordinary date
instead of their own: 25224, 26326, 26332, 26488 and 28677. They are fixed.
Fourteen laws have no official PDF at the address of Congress.

The same comparison covered the 101 legislative decrees with a PDF at Congress.
Two had the ordinary date: 822, on copyright, starts 30 days after publication,
and 861, on the securities market, 45 days after. They are fixed.

On December 29 the comparison went on with 191 other acts, taken from the daily
gazettes of SPIJ. It read 169 and found no difference. The text of the other 22
was not found. Those gazettes are SPIJ's own transcription. On December 31 the
clauses that the archive quotes from them were found again in the editions of El
Peruano or in the page of the act that its ministry keeps.
