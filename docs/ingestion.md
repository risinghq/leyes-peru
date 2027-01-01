# Adding and updating sources

Every change starts with a new copy of an official source. You compare it with
the archived copy, review what is ambiguous, and save it. The derived files are
rebuilt by command. Never edit `normas/`, `versiones/` or the tables in
`revision/` by hand.

## Requirements

`mise install` installs Python and the documentation formatter. The capture
tools also need [agent-browser](https://github.com/vercel-labs/agent-browser),
because SPIJ and the Congress portal draw their pages with JavaScript. Set
`NAVEGADOR` to use another command that accepts the same orders:

```sh
export NAVEGADOR="agent-browser"
```

The capture tools read the public pages. They do not sign in.

## Update a law

Take the capture identifier from `ficha.json` in
[the folder of the law](architecture.md#the-folder-of-a-law). The Penal Code has
two. The TUO of Ley 27444 comes from a PDF and has no capture tool.

```sh
mkdir -p capturas
python herramientas/capturar-spij.py H682695 capturas/H682695.txt
python -m leyes ingerir H682695 capturas/H682695.txt
```

`ingerir` reads the new capture and lists each difference in one of two groups:

- **Routine**: a new version later than every version of the article, or a new
  article written by an act that the archive did not have.
- **To review**: everything else. That is a past version whose text, heading or
  amending act changed, a past version that disappeared or was inserted, a
  missing article, an article whose title, place or order changed, an annotation
  that disappeared, a new annotation whose act wrote no new version of that same
  article, or an annotation that the reader cannot apply. An annotation on a
  whole chapter is routine if its act wrote a new version of an article in it.

The last line counts the lines that differ from the archived capture. If that
count is not zero and both groups are empty, the difference is outside what the
reader dates, such as a note. Compare the two files before you save.

It writes nothing. When the list is right, save it:

```sh
python -m leyes ingerir H682695 capturas/H682695.txt --aplicar
```

If there are changes to review, `--aplicar` stops. Compare each one with the
source, then add `--revisado`. The command stores the capture, its date and its
hash, and rebuilds the derived files. `--revisado` alone is an error. A law in
the state `verificado` accepts no annotation without a resolution. Then remove
`capturas/` and run `mise run check`.

## Record an act of the Constitution

The Constitution accepts only acts with a file in
[`catalogo/actos/`](../catalogo/actos). Before you apply a capture with a new
reform:

1. Capture the reform law from SPIJ into `fuentes/spij/`. The `.json` file
   beside the text holds its URL, date and SHA-256 hash.
2. Write `catalogo/actos/<act>.json` with the title, publication date, capture
   and class of the act.
3. If the law defers its commencement, add `vigencia` with the date, the clause,
   the source of the date and the rule used. If no source gives the date, do not
   apply the capture yet.
4. Add the reform to [`catalogo/reformas.json`](../catalogo/reformas.json) and
   its bills and votes to [`catalogo/tramites.json`](../catalogo/tramites.json).

A deferred act of a code uses the same `vigencia` entry. It clears the review
entry that says the commencement date cannot be calculated.

An act has one publication date in every text it modifies. `check` stops when
two annotations give the same act different dates. Read the date in the gazette
and correct the annotation that is wrong.

## Resolve a review entry

Read the entry in `revision/<law>.tsv` and find the amending law. Only an entry
in the state `por revisar` needs a decision. These are the outcomes:

- **The annotation needs a decision.** Add a resolution to `resoluciones.json`
  in the folder of the law, as in
  [that of the Penal Code](../catalogo/normas/pe-codigo-penal-dl-635/resoluciones.json).
  It copies the annotation, gives the reason, links the source and names one
  `accion`:

  | `accion`          | Effect                                                                                     |
  | ----------------- | ------------------------------------------------------------------------------------------ |
  | `cerrar`          | Ends the paragraph that starts with the words in `parrafo`                                 |
  | `sustituir`       | Ends the paragraphs that start with the words in `parrafos` and puts the quoted text there |
  | `suprimir`        | Removes the words in `expresiones` from `parrafo`, when a ruling struck only those words   |
  | `interpretar`     | Keeps the text of `parrafo` and warns how a ruling orders it to be read                    |
  | `sin-fecha`       | Leaves the change out of the dated text, because no source gives its date                  |
  | `por-reglamentar` | Leaves the change out until the act that starts it is published                            |
  | `sin-efecto`      | Leaves the change out, because it never altered a dated text                               |

  When the replaced text is a table, its cells repeat and first words do not
  name one paragraph. Then `cerrar` and `sustituir` take `desde` in place of
  `parrafo` or `parrafos`. It ends every live paragraph from the one that starts
  with those words up to the annotation.

  `sin-efecto` also settles a change that waited for a regulation that was never
  published.

  `cerrar` with `parrafo` removes a paragraph that a later act repeals before it
  starts. The queue then marks the act that added it as `sin efecto`.

  When an article carries the same annotation twice, write one resolution for
  each. They apply in the order of the capture.

  An annotation that only mentions a ruling accepts `cerrar`, `suprimir`,
  `sustituir`, `interpretar` and `sin-efecto`. There, `cerrar` takes a list in
  `parrafos`, and `sustituir` puts the text after the annotation in place of the
  article. An annotation that repeals a whole chapter or title accepts
  `sin-efecto` and `por-reglamentar`, and `cerrar` when the act repeals the
  heading and keeps the articles.

- **The date is known but SPIJ does not print it.** Add `vigencia` to the act.
  If only some articles start on that day, list them in `vigencia.unidades`. The
  others keep the ordinary date of the act. If the act gives a second date to
  other articles, add that clause to `vigencia.aparte` with its own `unidades`.
  Add `norma` to a clause that names articles of only one of the laws the act
  changes. If it defers a single paragraph, add its first words as `parrafo`. If
  it repeals a single paragraph on another day, add the first words of the
  repealed text as `derogado`. If the date applies only in some districts, name
  them in `territorio` and explain the others in `resto`. With `unidades`, the
  notice appears only on those articles.
- **SPIJ omits a change that the gazette prints.** Add a correction to
  `correcciones.json`. `linea` names the line. Without it, give `captura`, and
  the correction applies to the line of that capture that starts with `empieza`.
  Its `leer` repeats the line, then adds the missing annotation and the new text
  after `\n`. Give the gazette as `fuente`. `leer` takes the place of the words
  in `empieza` and keeps the rest of the line. Add `"linea_completa": true` to
  replace the whole line, or to remove it with an empty `leer`.
- **SPIJ glues two words, splits one or loses a final mark.** Add a correction
  with `dice`, the wrong words, in place of `empieza`. The line must hold them
  exactly once, and `leer` replaces only them. A `\n` in `leer` splits the line,
  as when an annotation is glued to the text it closes. The comparison with the
  official publication ignores spaces and marks, so it does not show these
  faults. Search for them after each new capture:

  ```sh
  python herramientas/revisar-espaciado.py pe-codigo-penal-dl-635 --guardar capturas/erratas.json
  ```

  It proposes only what the publication prints otherwise. Read each proposal: a
  publication also splits words, and a title can match the words of a sentence.

- **SPIJ splits a table cell into several lines.** Add a correction with
  `hasta`, the last line of the cell. `leer` takes the place of all the lines
  from `linea` to `hasta`.
- **A later act repealed the act that made the change.** SPIJ says so in the
  same annotation, after "Posteriormente". Add a correction that splits the line
  in two: one annotation for the change and one for the repeal, each with its
  act and date. If several paragraphs share the annotation, give each its own
  pair.
- **A repealed article still applies in some judicial districts.** Add it to
  `ultractividad.json` with the clause that keeps it and the law whose calendar
  replaces it.
- **A law suspended the article.** Add the period to `suspensiones.json` with
  the clause that suspends it and the one that ends it. Read both laws, because
  SPIJ's annotations leave out some articles and overstate others. If the law
  suspends only part of an article, name the part in `partes`. If no law ends
  the suspension, leave out `hasta` and set `"indefinida": true`. Do the same
  for an article that waits for an act that was not found, from the day the law
  starts.
- **The reader does not know the form of the annotation.** Extend the grammar in
  `leyes/gramatica.py` or the reader in `leyes/spij.py`, and check every version
  that the change moves.

Then rebuild and check:

```sh
python -m leyes construir
python -m leyes check
```

If the official sources give no date, use `sin-fecha`. If they leave any other
doubt, leave the entry open.

## Add a vote

Create `votaciones/<law>-<date>.json` with the session, stage, text, result,
counts and sources. If a list of names exists, add a CSV with the same name and
the columns `name,vote`. The vote is `favor`, `contra` or `abstencion`.

- `nominal.metodo` says how the list was read: text, oral roll call, OCR or
  visual reading. Compare OCR with the image before you save it.
- `nominal.recuento` is the count printed on the list.
- `nominal.diferencia` explains a list that differs from the announced result.
- `rige: true` on one entry of `recuentos` says that this published count, and
  not the list, decides the result. Use it only when the list lacks members and
  `diferencia` says so. The count must give the final total of all three votes,
  with the stated votes included, and must be larger than the list. The names
  and their votes stay as printed: do not add a member the source does not name.
- `constancias` holds the votes stated aloud after the electronic count. Each
  one replaces the vote of the listed member whose name contains its words. If
  more than one listed member matches, the check fails: write the full name. If
  the member meant is not on the list but shares a surname with one who is, the
  full name is also needed.
- `brecha` says why there is no list. Before you write it, look at the vote
  sheet in the file of the bill: the Diario often omits names that the sheet
  prints.

The check compares each round with the legal number of members on its date. From
26 July 2026 write the chamber in `camara`: `D` or `S`. When both chambers vote
on one day, end the name of each file with its letter, as in
`<law>-<date>-S.json`.

Then add the identifier to the reform in `catalogo/tramites.json` or to the file
of the failed bill in `proyectos/`.

## Update the bill registers

```sh
python herramientas/importar-proyectos.py 2026
```

The argument is the first year of the parliamentary period. A period with a
`vista` in [`catalogo/proyectos.json`](../catalogo/proyectos.json) comes from
the historical archive, and the others come from the portal. If Congress prints
a new state, the command or the check fails until you give it a class in that
file.

The registers of 1980 to 1992 come from six PDF indexes of the Archive of
Congress, which do not change. Run this only after a change in the importer:

```sh
uv run herramientas/importar-indices.py capturas/indices
```

It downloads the missing PDFs, writes one CSV per chamber and prints the row
count of each, which you copy to `registros` in the catalog. It also lists what
to look at on the page: repeated numbers, dates that do not exist or fall
outside the period, and empty cells. A date it cannot accept stays as printed in
`fecha_impresa`.

When a register contradicts the first page of a bill, add the number and the URL
of its PDF to `leidos` in the period. The check then takes the number as read.

## Link a law to its bill

Find the candidate bills, capture their data and import it:

```sh
python -m leyes proyectos "código penal" --disposicion publicado --periodo 2021
python herramientas/capturar-expedientes.py capturas/expedientes 1011 2280
python herramientas/importar-expedientes.py capturas/expedientes
```

Since July 2026 each chamber numbers its own bills. One chamber approves a bill
and the other reviews it under another number. Capture both dockets in the same
folder, each with its chamber: `D` for the Deputies, `S` for the Senate. The
importer joins them, and stops if the original bill is missing:

```sh
python herramientas/capturar-expedientes.py capturas/expedientes 535 --periodo 2026 --camara D
python herramientas/capturar-expedientes.py capturas/expedientes 41 --periodo 2026 --camara S
```

The capture saves, for each bill, the JSON data that the portal page loads. Each
step has its exact time there. The importer turns it into the date in Lima: an
evening vote read in UTC falls on the next day.

The importer links a bill only when its data says that it was published as a law
that changed one of the codes. It keeps the links it already had. For a law that
is already linked, the main bill stays the same: its steps change only when you
import that same bill, and another bill adds to the joined bills. For a new law,
the main bill is the one with the most steps, so import all its bills together.

The importer gives each approval the first document of its step as `fuente`.
That document is usually the vote sheet, an image that you read by eye:

1. Write the printed result in `votos`, and add the same numbers to `detalle`.
2. If the step has several documents, set `fuente` to the sheet you read.
3. If the sheet contradicts the label of the portal, leave out `votos` and
   record the case in
   [`catalogo/discrepancias.json`](../catalogo/discrepancias.json).

A later import of the same bill keeps these readings.

For a law of 1995-2021, capture its docket from the historical archive:

```sh
python herramientas/capturar-archivo.py capturas/registros ley-30924
```

[`proyectos/leyes-1995-2021.csv`](../proyectos/leyes-1995-2021.csv) holds the
bill that Congress published as each law, and the command finds the docket
there. If the file has no docket for the law, or has several, pass the page with
`--expediente URL`. The command needs `poppler-utils`. It saves the vote sheets
as images, the debates as text and a draft `ley-30924.json`. The follow-up sheet
of the bill gives the draft its year, its suffix, the bills joined to it and one
step for each dated approval. If the server fails, repeat the command: it
downloads only what is missing.

Complete the draft by eye. Each of its laws has the format of a file in
[`catalogo/expedientes/`](../catalogo/expedientes):

- A bill number that ends in `??` has no proposer in the register or in the
  follow-up sheet. Read it on the first page of the bill, not in the minutes or
  the debate, which sometimes cite it wrongly.
- Give each vote its tally in `votos`, with the vote sheet and its page as
  `fuente`. `votos` is the result printed on the sheet. It leaves out the votes
  stated aloud afterwards. An approval without `votos` stays in the table of
  `python -m leyes cobertura` as a vote to find.
- If the printed result does not approve, read the minutes on the last page.
  When the votes stated aloud decided, put their total in `votos_finales` and in
  `detalle`.
- A rejected motion has no `votos`. Its count goes in `detalle`.
- A sheet can cover several bills. Check that it names the bill of this law, and
  whether the Pleno or the Comisión Permanente voted.

Then add the folder to the catalog and read the result:

```sh
python herramientas/incorporar-expedientes.py capturas/registros
python -m leyes expediente ley-30924
```

The command replaces the record of a law that already has one. It writes nothing
when a record breaks a rule of `python -m leyes check`. One of those rules
requires each law to include the bill that Congress published as that law, as
its main bill or as a joined one.

`python herramientas/importar-vinculos.py` downloads the list of published bills
again. The list is closed: the archive ends in 2021.

For a law of 1993-1995, search the Diario de los Debates by the words of the
law. This address lists the sessions that contain them:

```text
https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno?SearchView&SearchMax=0&Count=2000&Query=<words>
```

The search does not cover the text of the sessions of January-May 1993. Search
for the date instead, such as `mayo+1993`, download each session and read it
with `pdftotext -layout`.

The debate names the bill. Write its number as `00364/1993-CCD`. The Diario
online has no working session between June 1993 and January 1994.

When no source identifies the bill, omit `proyecto` and record `brecha.detalle`
with the search result and `brecha.fuentes` with the official sources checked.
Such a law can still have steps, and each one needs its own `fuente`.
`python -m leyes expediente ley-<number>` prints the gap, its sources and the
steps.

## Add the names of a vote on a code law

The sheet that gives the tally in `votos` usually prints how each member voted.
Its list goes in `votaciones/leyes/`, in a file named after the date and the
`fuente` of the step. Laws that cite the same sheet share the list.

1. Print the tallies that have no list, and download each URL as
   `capturas/hojas/<document>.pdf`:

   ```sh
   python herramientas/reconocer-hojas.py --pendientes
   ```

2. Read the sheets with OCR. This needs `poppler-utils` and `tesseract` with its
   Spanish data:

   ```sh
   python herramientas/reconocer-hojas.py capturas/hojas capturas/lecturas
   ```

3. Write the lists that are certain:

   ```sh
   python herramientas/leer-hojas.py capturas/borradores capturas/lecturas
   ```

   A list is written only when every name belongs to a member of that period and
   the votes add up to the tally. The other readings go to
   `capturas/borradores`. Compare them with the image.

4. Write what you read by eye in a text file, and save it with
   `python herramientas/anotar-hojas.py FILE`. The command also refuses a list
   that does not add up.

If the sum is wrong, the tally in the catalog can be the error. Read the printed
result again before you doubt the list.

Votes of 2001 to 2007 can have their names in the minutes or in the Diario
instead. Extract the text with `pdftotext` to `TEXTS/<document>.txt` and run
`python herramientas/leer-actas.py TEXTS --escribir`.

If the source prints no names, write the reason in `sin_lista`, in the step. The
check fails when a tally since 2001 has neither a list nor a reason.

[`catalogo/congresistas.json`](../catalogo/congresistas.json) holds the members
of each period. For a new period, add its first day to `PERIODOS` in
`leyes/congresistas.py`. Then
`python herramientas/reunir-congresistas.py capturas/lecturas` proposes the list
from the sheets already read. Compare it with the official one.

## Update the national inventory

```sh
python herramientas/importar-inventario.py
```

The command prints the laws that El Peruano added or changed. It stops without
writing if the response omits a law already recorded. The server sometimes drops
the connection. If it does, wait a few seconds and run it again, or download the
response and pass it with `--captura FILE`.

## Update the subject index of SPIJ

```sh
python herramientas/capturar-indice-spij.py capturas/indice-spij
python -m leyes indice --estado ausente
```

The tool reads the 94 subjects of the index and rewrites
`catalogo/indice-spij.csv`. It saves one file per subject and does not read
again a subject whose file exists, so run it again if it stops, and use an empty
directory for a new copy. SPIJ does not answer every network: if the pages stay
blank, run the tool on another computer and copy the directory of captures.

When the page of an absent law says that it was repealed, or opens another
document, add a row to `catalogo/indice-descartes.csv` with its identifier,
`derogada` or `enlace errado`, and a note that names the act or the document.

1. Capture it from SPIJ and store it in the archive. The name of the file is its
   SPIJ identifier:

   ```sh
   python herramientas/capturar-spij.py H767998 capturas/H767998.txt
   python herramientas/registrar-fuente.py captura capturas/H767998.txt --titulo "Ley Orgánica de Municipalidades"
   ```

   When SPIJ does not carry the law, archive it as El Peruano published it, and
   give the acts that change it an `enmiendas` file, as below. The number in the
   address is the one of the page of the law:

   ```sh
   curl -s https://busquedas.elperuano.pe/api/visor_html/2039240-2 -o capturas/ley-31419.html
   python herramientas/registrar-fuente.py publicacion capturas/ley-31419.html --titulo "Ley 31419" \
     --url https://busquedas.elperuano.pe/dispositivo/NL/2039240-2 --fecha 2022-02-15
   ```

2. Write its `ficha.json` with the tool below. The two numbers are the first
   line of the text in the capture and the line that follows its last one:

   ```sh
   python herramientas/registrar-instrumento.py pe-ley-control-tabaco-ley-32159 H1388988 22 258 \
     --titulo "Ley del Control del Consumo de Productos de Tabaco, Nicotina o Sucedáneos de Ambos"
   ```

   The tool counts the articles and takes the ordinary first day in force. Pass
   `--desde` when the law or its regulation sets another day. If the law has a
   row in `catalogo/inventario.csv`, name it in `inventario`. A law without that
   row must be in the subject index of SPIJ.

   If the law puts some articles in force on another day, list them in
   `comienzos` with that day, the clause and its source. A range such as
   `143..311` names every article between the two numbers. When the clause
   delays one paragraph and not the whole article, add `parrafo` with the first
   words of that paragraph. A part may also start before the rest of the law.

   Read the final provisions for an end date too. Add the period to
   `suspensiones.json` with `vencimiento`. When the clause names an event whose
   day is not known, explain it in `aviso`.

   The comparison with the printing cannot show a wrong start or a missed end,
   because the text matches either way. This tool prints the clauses of a law
   that its `ficha.json` does not answer:

   ```sh
   python herramientas/revisar-plazos.py pe-ley-control-tabaco-ley-32159
   ```

   Each line is a lead, not an error. Some rule a contract or another law, and
   others repeat a `desde` that is already right. The tool misses a clause that
   does not use a verb such as "entra en vigencia" or "rige".

   A line marked `desacorde` says that the law changes another one on a day when
   none of its own parts starts. One of the two dates is wrong. Correct the
   `desde` of the law, or record the start of its changes in `catalogo/actos/`.

   A line marked `cláusula desoída` says that an amending act orders its own
   start for the day after its publication, but its changes start on another
   day. This happens with acts of 1980 to 1993: without a clause, those started
   on the 16th day. Copy the clause to the `vigencia` of the act in
   `catalogo/actos/`. The tool reads only acts whose printing is archived, and
   it misses a clause that the scan garbled.

   A law may wait for its regulation. Search El Peruano for that act by its
   number: `numeroDispositivo` holds it. If the regulation is not published yet,
   suspend every unit from the first day with `"indefinida": true`, and add the
   regulation to the table of [the plan](plan.md).

3. If El Peruano has a compilation, extract the pages of the law from the PDF
   with `herramientas/extraer-codigos.py`, into a file with the key of the law
   as its name. Use `--sin-pie` when its pages have no footer. Then run
   `python herramientas/registrar-fuente.py edicion`, which writes its data
   beside it in [`ediciones/fundacionales/`](../ediciones/fundacionales), and
   name it in `contraste`. Add to `cabeceras` a regular expression for each
   thing the edition prints around the law, such as page headers and the
   approving decree.

   Without a compilation, a law that no act has amended is compared with its own
   publication, on the first day in force. Register the text of the publication
   and name it in `contraste`:

   ```sh
   python herramientas/registrar-fuente.py publicacion capturas/ley-27304.txt --titulo "Ley 27304" \
     --url https://leyes.congreso.gob.pe/Documentos/Leyes/27304.pdf --fecha 2000-07-12 \
     --editor elperuano-en-congreso --metodo "Lectura óptica de la imagen del PDF"
   ```

   `--editor` says who printed the text: `elperuano`, `elperuano-en-congreso`
   for a page of the gazette that Congress keeps, `mtc` for the updated text of
   the transport ministry, `minem` for the annotated edition of the mining
   ministry, `produce` for a page of the production ministry, `congreso` for a
   copy that Congress typed, or `tc` for a ruling of the Constitutional Court.
   `--metodo` says how a scan was read. Read on the image each passage where the
   scan and the capture differ, and correct the reading, never the capture,
   unless the image proves the capture wrong. If a program restored misread
   words by comparing them with SPIJ, say so in `--metodo`.

   These places have the text of a publication, the best first:

   - The edition of the day in El Peruano. Its search page keeps the PDF of each
     edition from May 1997 on, with real text. Editions from January 1996 to
     April 1997 are page images, so read them with OCR. The tool finds the
     edition, cuts each act that the law still needs and registers it:

     ```sh
     python herramientas/reunir-publicaciones.py pe-ley-refineria-talara-ley-30130
     ```

     It refuses a cut that lacks the words the act gave to the law. It reads
     `ley`, `decreto-ley`, `decreto-legislativo`, `decreto-de-urgencia`,
     `decreto-supremo` and `resolucion-sbs`. A few days have no edition, such as
     2014-04-24. The tool then tries the bulletin of Congress. An act printed in
     a special supplement is missing from the edition, so the tool also reads
     the PDF of each notice of the day that names it.

     SPIJ dates a few acts wrongly. When no edition of the day has the act, the
     tool looks for its number a year before and after, and says the day it came
     out. Correct the date in `correcciones.json`. The search only knows the
     number of a notice since the end of 2006. For an older act, look for it in
     the summary of each edition: SPIJ dates D. U. 001-2002 on February 5, 2002,
     and it was printed on January 5.

   - The page of the notice in El Peruano,
     `busquedas.elperuano.pe/dispositivo/NL/` and its number, links a PDF with
     real text. For a supplement, `SE` replaces `NL`, and for an extraordinary
     edition, `EX`. Its text keeps each paragraph on one line, so use it for an
     act that `enmiendas.json` quotes by lines. It leaves out the tables. Do not
     use `api/visor_html` for notices of 2007 to 2016: it loses the accents.
   - The page of the act on gob.pe. The transport ministry keeps the clipping of
     the gazette, and other ministries the signed act.
   - The page of the gazette that Congress keeps,
     `leyes.congreso.gob.pe/Documentos/Leyes/27304.pdf`. It is an image and
     needs OCR.

   The daily text of SPIJ, `spij.minjus.gob.pe/Normas/textos/`, is not a
   publication. SPIJ types it, and it repeats the mistakes of the captures. The
   check rejects it as the source of any record.

   An amended law without a compilation needs its own publication and that of
   each act that gave it text. Register them all, and list them in `contraste`
   with the publication of the law first:

   ```json
   "contraste": {
     "publicaciones": ["elperuano-decreto-legislativo-1094", "tc-exp-00022-2011", "elperuano-ley-32735"]
   }
   ```

   Once they are registered, this finds them, writes `contraste` and prints the
   differences still to decide. With none left it sets the state `verificado`.
   Run it again after each correction or decision:

   ```sh
   python herramientas/verificar-norma.py pe-ley-refineria-talara-ley-30130
   ```

   If one is missing, the tool names it and writes nothing. The law has no
   `contraste` and stays `en revisión`. The comparison also covers a text that
   another act changed before it ruled, which no version of the law shows.

   When a wide search does not find the publication of one act, name the act in
   `contraste.sin_publicacion` of `ficha.json` and say where you searched. The
   tool then compares every other text, and `ver` warns that the texts of that
   act come from SPIJ alone. The act must have given the law a text and must not
   be archived; the reader rejects the entry otherwise.

   Another printing can hold words that the first one lacks: the decree that a
   consolidated text orders, or an older official edition. Archive it and add
   its name to `contraste.otras_publicaciones`. The tool rebuilds
   `publicaciones` on each run and keeps this list.

   Look for the fe de erratas of each act, usually in the sixteen days after it.
   The capture marks what it corrected with "RECTIFICADO POR FE DE ERRATAS".
   Register the notice with the day it came out, and `verificar-norma.py` adds
   it to the list:

   ```sh
   python herramientas/reunir-publicaciones.py --acto fe-de-erratas-decreto-legislativo-1132 2012-12-11
   ```

   The archive keeps the corrected words, and the decision on the first printing
   cites the notice. A notice can also change a start date.

4. Run `python -m leyes construir`, then `python -m leyes cobertura`. The count
   of articles must match the official text.
5. Work through the review entries.
6. Work through the comparison, as below.
   [How the archive works](architecture.md) says when a law takes the state
   `verificado`.

Some captures need one more key in `ficha.json`:

- `edicion: true`: the law enters the archive as a consolidated edition, so its
  first text already holds articles that an earlier act added. The check then
  accepts an article with a letter that no act in the archive adds.
- `notas_al_pie: true`: the capture prints its amendments as numbered notes at
  the end of the text.
- `incorporaciones`: the capture prints an added heading and leaves its
  annotation somewhere else. The key gives the line of the heading, the line of
  the annotation and the act.
- `procedencias: true`: a consolidated text prints under each article the old
  provision it comes from, as in "(Art. 20, inc. a), Dec. Leg. Nº 708)". The
  reader drops those lines and keeps the mark of an amendment that follows one.
- `titulos_con_punto`: the capture prints the title of an article on the line
  above it and ends it with a period. `salvo` lists the lines that look like a
  title and are the end of the previous article.
- `titulos_en_su_linea`: the capture prints the title of an article on the line
  of its number and ends it with a period. The reader finds these titles without
  help when three of every four articles of the law have one. Then a short line
  that ends in a period and has text after it is a title too. The key corrects
  that rule. With `salvo`, every such line is a title except the ones listed.
  With `solo`, only the ones listed are, and an empty list means none.
- `numeros_repetidos`: two articles, two dispositions or two titles of the law
  carry the same number. The key lists the heading line of the second one, and
  its unit takes the suffix `-repetido`.
- `cuadros`: the article prints a table, and the capture gives one line per
  cell, or it lists requirements for several cases and some of them repeat. The
  key lists the heading line of each such unit. The checks for a repeated
  paragraph and a repeated numeral skip it.
- `citados`: the article quotes an article, a title or a disposition of another
  law, and the quoted heading has the same form as the headings of this law. The
  key lists the line of each quoted heading, which stays as text of the article
  that quotes it. `articulos` is the number of the last article of the law
  itself. `check` rejects a higher number in the first text of the law, because
  it is a quoted article or `articulos` is wrong.
- `articulos_omitidos`: the publication skips these numbers, or the capture
  lacks those articles. The key lists numbers and ranges such as `64..115`.
  `check` rejects any other gap. A gap may hide an article whose heading is
  misspelled, so look for it in the article before.
- `insertos`: SPIJ omits the text of repealed articles, and a printing in
  `fuentes/` has them. Each entry takes from the printing `id` the lines from
  `inicio` up to `fin`, which stays out, and puts them before the line
  `antes_de` of the capture. `ocurrencia` says which one, when that line
  repeats. The corrections of the law do not reach these lines, and no second
  copy checks them, so proofread them against the page images.
- `disposiciones_omitidas`: the publication skips these dispositions. The key
  gives the numbers of each section, as in `{"complementarias-finales": [11]}`.
  `check` rejects any other gap or step back in the ordinals of a section. The
  disposition that breaks the order is quoted from another law and belongs in
  `citados`, or the heading of the missing one is misspelled.
- `sin_punto_final`: the publication leaves out the period at the end of a
  paragraph, so the reader takes it for the title of the next article. The key
  lists each such line, which stays as text. `check` rejects an article or a
  disposition that has a title and no text, because its only paragraph was read
  as the title.
- `rotulos`: an article prints its own title, and the line above it has no final
  period. The reader stops, because that line may be the last cell of a table or
  a paragraph of the article before. When it is text, declare it in
  `sin_punto_final`. When it names a section, or SPIJ added it, declare it here
  and it stays out of the articles. The reader already knows a line that says
  "Capítulo", "Título" or "Sección", or that is all in capitals.
- `ocurrencia_fin`: in an entry of `capturas`, the closing line in `fin` appears
  more than once, and the number says which one ends the law.
- `anexos`: in an entry of `capturas`, the annexes printed after the closing
  line, in order. Each has the name of its unit in `unidad` and its heading line
  in `inicio`. An annex ends where the next one starts, or at the line in `fin`.
  `sangria` joins to a definition the lines indented by that many spaces, for a
  glossary printed in two columns. When later acts amend the lists of an annex
  one by one, declare one unit for each list.
- `glosario`: in an entry of `capturas`, an article is a glossary printed in two
  columns. The key gives the first line of the article in `inicio`, the line
  that follows it in `fin` and the column of the definitions in `sangria`.
- Text under a heading such as "Disposiciones Finales" with no ordinal forms one
  unit, named after the heading. Text that no unit takes is a pending item,
  "texto fuera de toda unidad", and the command `revision` lists it.
- The same capture may appear in several entries of `capturas`, in the order in
  which the parts are read. Use it when the capture prints the text of a
  replaced section away from its place.

After the closing formula, look for annexes that `fin` cut off or that the
reader joined to the last disposition. Archive an annex when it is text. Leave
out blank forms and tables that the capture broke, and say so in `aviso`.

The unit of an "Artículo adicional" is `adicional`, and `articulos` leaves it
out. The unit of an "Artículo único" is `unico`. A law whose only article is
that one has `articulos: 0`. When a later act prints that text as article 1 to
add more articles, `unico` ends on that day and `1` starts.

## Amendments announced without their text

Store the publication of the act in `fuentes/elperuano/` or `fuentes/congreso/`,
add its file to `catalogo/actos/` and write one entry per article in the
`enmiendas.json` of the law, in the order in which the acts take effect:

| Field             | Use                                                                                                                                                    |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `unidad`, `acto`  | The article of the archive and the act that changes it                                                                                                 |
| `tramos`          | The passages to copy, as line ranges (`lineas`) of the publication                                                                                     |
| `entero`          | The passages replace the whole article                                                                                                                 |
| `tras`, `nivel`   | The unit is new and goes after `tras`. `nivel` makes it a chapter or other heading                                                                     |
| `derogar`         | The act repeals the article. `linea` is the line that proves it                                                                                        |
| `suprimir`        | A ruling removes `expresiones` from `parrafo`, or all of it, and may leave `aviso` on it                                                               |
| `restituir`       | A ruling voids the act named in the value. The text that act replaced returns when the ruling takes effect. It also serves for an act whose term ended |
| `por_reglamentar` | The change waits for another act. The value says which one, and `linea` is the line that proves it                                                     |
| `renumerar`       | The number the act cites and the number the archive uses                                                                                               |
| `nota`            | The line of the annotation that announces the change, when it is not in the article                                                                    |
| `sin_nota`        | The act is later than the capture, so no annotation exists. Its date comes from `catalogo/actos/`                                                      |
| `nota_parcial`    | The capture notes the act in the article, or in the line of `nota`, and leaves out this part of the change                                             |

A passage of `tramos` goes to the end of the article unless `desde` and `hasta`
give the first words of the paragraph it replaces and of the one that follows.
`sumilla` marks the title of the article, `unir` joins the lines that a PDF
split, and `numerales` adds the numbers that the act does not print. When a
correction notice reprints the passage, `rectificado` names the archived source
of the notice, and `lineas` counts the lines of that source.

The build stops when the date of the annotation and the date of the publication
disagree, or when a passage matches more than one paragraph.

## Tables that the capture only links

SPIJ replaces some annexed tables with a link to a PDF and lists the acts that
changed them under it. `tablas.json` of the law rebuilds each table from the
official printings, row by row.

1. Extract the table of each printing. Use `herramientas/extraer-cuadros.py`
   when the PDF draws the lines of the table, and
   `herramientas/extraer-tablas.py` when it does not. Both write one row per
   line, with the cells between bars. Compare the result with the page, because
   a cell can be lost, then register it as a publication named `ACT-tablas`.
2. In `tablas`, give each table its `unidad`, the `rotulo` the printing uses and
   the `encabezado` readers see. `enlace` and `fin` are the first and last lines
   of its block in the capture. `fuente` is the first printing of the table.
   Leave it out when a later act creates the table.
3. In `cambios`, add one entry per act, in the order in which they take effect.
   For each table, `filas` names the rows the act prints and `retirar` those it
   repeals.

| Field      | Use                                                                     |
| ---------- | ----------------------------------------------------------------------- |
| `notas`    | The lines of the capture that annotate the change                       |
| `sin_nota` | Why the capture has no annotation. Give this or `notas`, never both     |
| `filas`    | Rows to copy. `[destination, origin]` when the act prints another key   |
| `retirar`  | Rows the act repeals                                                    |
| `prueba`   | Lines of the publication that repeal them, when the annotation does not |
| `puntos`   | Rows whose only change is the cell of points                            |
| `rige`     | The day these rows start, when the act delays some of its changes       |

`avisos` lists the annotations that change no row, such as a suspension, with
the reason in `motivo`.

A row is named by article and number (`174/8`). The other keys are `nombre`,
`rubro 2`, `guion 4`, `nota 5` and `nota 21 párrafo 3`. With
`"filas_por": "codigos"`, as in the traffic regulation, a row is named by its
code (`M.20`), and the other keys are `nombre`, `rotulo`, `columnas` and
`grupo M`. A row without a code continues the one before it.

Use the same file when SPIJ prints a table with its cells out of order and no
act has changed it. With `"filas_por": "renglones"`, each line under the heading
of the annex is a row, `enlace` and `fin` are both the last line of the annex in
the capture, and `cambios` is empty.

The build stops when an annotation has no change, when a change names an
annotation of another act, or when an act prints a row that no change copies.
After a new capture, update `enlace`, `fin`, `notas` and the lines in
`correcciones`.

If the reference edition draws the lines of its tables, extract them with
`extraer-cuadros.py`, register them as a publication and name it in `cuadros` of
`contraste`. If it prints the table in columns without lines, give `columna` in
`contraste`: a regular expression for the cell in the middle. The comparison
then reads each row as one line.

## Decide a difference with the reference edition

`revision/<law>-contraste.tsv` lists each difference. A row marked `por decidir`
has no reason yet. Find the publication of the act that last changed the text,
and read it:

- **The archive is wrong and the publication proves it.** Correct it. A fault in
  the SPIJ capture goes in `correcciones.json`. A change that the reader applied
  wrongly gets a resolution or a fix in the reader. The row then disappears.
- **The archive is right, or no publication settles it.** Add a decision to
  `contraste.json` with `unidad`, `empieza`, `clase` and `detalle`. `empieza`
  holds the first words of the paragraph. One decision covers a paragraph that
  the article repeats word for word. When `empieza` holds a whole paragraph, it
  wins over longer paragraphs that start the same way.

For a row whose unit is `referencia`, the edition prints a passage that no
current paragraph contains. It can be text that the archive lost, so look for it
first. Its decision uses `referencia` as `unidad` and copies the first words as
the row prints them.

| `clase`                    | Meaning                                                   | Needs `fuentes` |
| -------------------------- | --------------------------------------------------------- | --------------- |
| `ajeno a la ley`           | A note or heading of the edition, not of the law          | No              |
| `errata de la publicación` | The gazette printed the mistake, and the archive keeps it | Yes             |
| `errata de la referencia`  | The mistake is in the reference edition                   | No              |
| `errata sin publicación`   | A clear mistake, and the original publication is missing  | No              |
| `extracción`               | The PDF text is out of order, and the law is the same     | No              |
| `variante`                 | Two wordings or layouts of the same rule                  | No              |
| `otra versión`             | The edition prints text from before or after the date     | Yes             |
| `fondo`                    | The rule itself differs, and a source decides             | Yes             |

[`leyes/formulas.py`](../leyes/formulas.py) decides the promulgation formula and
its signatures, so they need no entry. It also decides the preamble, even when
the columns of the gazette split it. A formula with other text in it still needs
one. So does a piece of a table: a rule loose enough to accept mixed columns
would also accept a paragraph that lost a word such as "no".

The comparison ignores how a number is printed: `No. 5` is `Nº 5`, and `28o.` is
`28º`. Older issues use both forms.

The check rejects a decision whose difference no longer exists, or that repeats
what the rule decides. It also rejects the state `verificado` while a row is
`por decidir`. After a change to the reader or to the rule, this prints and
removes the decisions of a law that are no longer needed:

```sh
python herramientas/podar-decisiones.py pe-ley-residuos-solidos-dleg-1278
```
