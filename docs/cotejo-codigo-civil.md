# Civil Code comparison

The reference is the El Peruano edition dated January 23, 2025. The
[extractor](../herramientas/extraer-codigo-civil.py) reads the two columns in
page order. The [source catalog](../catalogo/fundacionales.json) records the
hashes of the PDF and the transcription. The
[comparison queue](../revision/pe-codigo-civil-dl-295-contraste.tsv) lists the
exact SPIJ paragraphs.
[Official edition](https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=60).

| Provision                       | Finding                                                                                                                                                                                                                                                           |
| ------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 173 and 197                     | SPIJ spells the terms `adquiriente` and `subadquirientes`. The reference uses `adquirente` and `subadquirentes`.                                                                                                                                                  |
| 337                             | SPIJ joins `y la`. The dated article still needs the effect of the partial ruling. The court held that the article applies exclusively to serious insult after publication. [Judgment 018-96-I/TC](https://www.tc.gob.pe/jurisprudencia/1997/00018-1996-AI.html). |
| 366.3, 471, 731, 732 and 1727   | The PDF wraps hyphenated words and article numbers across lines.                                                                                                                                                                                                  |
| 557                             | El Peruano prints the heading with no body. SPIJ preserves the original body and says that Decreto Ley 26102 announced a modification without supplying its text. The subsequent legal effect needs review.                                                       |
| 658 and 850                     | Singular and plural differ in `mismo(s)` and `vencimiento(s)`.                                                                                                                                                                                                    |
| 665, both paragraphs, and 1749  | The spelling of `reivindicatoria` or `reivindicar` differs between the editions.                                                                                                                                                                                  |
| 696.3                           | The gazette and SPIJ include `medios de` before `tecnología informática`. The consolidated edition omits those words. [Ley 31338, article 1](https://busquedas.elperuano.pe/dispositivo/NL/1980772-2).                                                            |
| 718                             | The reference prints `del buque` where SPIJ prints `de la nave`. It cites the September 7, 1984 errata. The errata needs to be checked against the two readings.                                                                                                  |
| 886.6                           | The reference prints the replacement that took effect on March 3, 2025. The January 23 comparison uses the earlier text. [SUNARP resolution 00011-2025](https://busquedas.elperuano.pe/dispositivo/NL/2364343-1).                                                 |
| 970                             | The reference says `copropietarios` where SPIJ says `propietarios`. The original publication and errata need to be checked.                                                                                                                                       |
| 999 and 1196                    | The editions differ in `artículo(s)` and in one spelling of `interrumpe`.                                                                                                                                                                                         |
| Pledge, chapters three and four | El Peruano omits the chapter headings after the repeal of articles 1055 through 1090 by Ley 28677. SPIJ still prints the headings.                                                                                                                                |
| 1268                            | The reference omits `contra` before `el verdadero deudor`. The original publication and errata need to be checked.                                                                                                                                                |
