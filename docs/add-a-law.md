# Add a law

Capture the law, write its record, archive its official printings and decide
what the program cannot. A law is finished when its state is `verified`.

## Capture the text

Capture it from SPIJ and store it in the archive. The name of the file is its
SPIJ identifier:

```sh
python -m tools.capture_spij H767998 captures/H767998.txt
python -m tools.register_source capture captures/H767998.txt --title "Ley Orgánica de Municipalidades"
```

When SPIJ does not carry the law, archive it as El Peruano published it, and
give the acts that change it an `amendments.json`, as in
[Write a change that the capture lacks](amendments.md). The number in the
address is the one of the page of the law:

```sh
curl -s https://busquedas.elperuano.pe/api/visor_html/2039240-2 -o captures/ley-31419.html
python -m tools.register_source publication captures/ley-31419.html --title "Ley 31419" \
  --url https://busquedas.elperuano.pe/dispositivo/NL/2039240-2 --date 2022-02-15
```

## Write the record

Write its `record.json` with the tool below. The two numbers are the first line
of the text in the capture and the line that follows its last one:

```sh
python -m tools.register_law pe-ley-control-tabaco-ley-32159 H1388988 22 258 \
  --title "Ley del Control del Consumo de Productos de Tabaco, Nicotina o Sucedáneos de Ambos"
```

The tool counts the articles and takes the ordinary first day in force. Pass
`--start` when the law or its regulation sets another day. If the law has a row
in `catalog/inventory.csv`, name it in `inventory_row`. A law without that row
must be in the subject index of SPIJ.

If the law puts some articles in force on another day, list them in `own_starts`
with that day, the clause and its source. A range such as `143..311` names every
article between the two numbers. When the clause delays one paragraph and not
the whole article, add `paragraph` with the first words of that paragraph. A
part may also start before the rest of the law.

Read the final provisions for an end date too. Add the period to
`suspensions.json` with `expiry`. When the clause names an event whose day is
not known, explain it in `notice`.

## Check the dates

The comparison with the printing cannot show a wrong start or a missed end,
because the text matches either way. This tool prints the clauses of a law that
its `record.json` does not answer:

```sh
python -m tools.review_dates pe-ley-control-tabaco-ley-32159
```

Each line is a lead, not an error. Some rule a contract or another law, and
others repeat a `start` that is already right. The tool misses a clause that
does not use a verb such as "entra en vigencia" or "rige".

A line marked `mismatch` says that the law changes another one on a day when
none of its own parts starts. One of the two dates is wrong. Correct the `start`
of the law, or record the start of its changes in `catalog/acts/`.

A line marked `ignored clause` says that an amending act orders its own start
for the day after its publication, but its changes start on another day. This
happens with acts of 1980 to 1993: without a clause, those started on the 16th
day. Copy the clause to the `commencement` of the act in `catalog/acts/`. The
tool reads only acts whose printing is archived, and it misses a clause that the
scan garbled.

A law may wait for its regulation. Search El Peruano for that act by its number:
`numeroDispositivo` holds it. If the regulation is not published yet, suspend
every unit from the first day with `"indefinite": true`, and add the regulation
to the table of [Gaps in the sources](gaps.md).

## Archive the printings

If El Peruano has a compilation, extract the pages of the law from the PDF with
`tools/extract_compilation.py`, into a file with the key of the law as its name.
Use `--no-footer` when its pages have no footer. Then run
`python -m tools.register_source edition`, which writes its data beside it in
[`editions/original/`](../editions/original), and name it in `comparison`. Add
to `running_heads` a regular expression for each thing the edition prints around
the law, such as page headers and the approving decree.

Without a compilation, a law that no act has amended is compared with its own
publication, on the first day in force. Register the text of the publication and
name it in `comparison`:

```sh
python -m tools.register_source publication captures/ley-27304.txt --title "Ley 27304" \
  --url https://leyes.congreso.gob.pe/Documentos/Leyes/27304.pdf --date 2000-07-12 \
  --publisher elperuano-en-congreso --method "Lectura óptica de la imagen del PDF"
```

`--publisher` says who printed the text: `elperuano`, `elperuano-en-congreso`
for a page of the gazette that Congress keeps, `elperuano-en-faolex`,
`elperuano-en-justia` or `elperuano-en-lpderecho` for one that those sites
serve, `congreso-en-justia` for the copy of Congress on Justia, `mtc` for the
updated text of the transport ministry, `minem` for the annotated edition of the
mining ministry, `produce` for a page of the production ministry, `congreso` for
a copy that Congress typed, or `tc` for a ruling of the Constitutional Court.
`sweet-maxwell` is a private edition: it serves to compare and cannot support an
amendment. `--method` says how a scan was read. Read on the image each passage
where the scan and the capture differ, and correct the reading, never the
capture, unless the image proves the capture wrong. If a program restored
misread words by comparing them with SPIJ, say so in `--method`.

## Where the printings are

These places have the text of a publication, the best first:

- The edition of the day in El Peruano. Its search page keeps the PDF of each
  edition from May 1997 on, with real text. Editions from January 1996 to April
  1997 are page images, so read them with OCR. The tool finds the edition, cuts
  each act that the law still needs and registers it:

  ```sh
  python -m tools.gather_publications pe-ley-refineria-talara-ley-30130
  ```

  It refuses a cut that lacks the words the act gave to the law. It reads `law`,
  `decreto-ley`, `decreto-legislativo`, `decreto-de-urgencia`, `decreto-supremo`
  and `resolucion-sbs`. A few days have no edition, such as 2014-04-24. The tool
  then tries the bulletin of Congress. An act printed in a special supplement is
  missing from the edition, so the tool also reads the PDF of each notice of the
  day that names it.

  SPIJ dates a few acts wrongly. When no edition of the day has the act, the
  tool looks for its number a year before and after, and says the day it came
  out. Correct the date in `corrections.json`. The search only knows the number
  of a notice since the end of 2006. For an older act, look for it in the
  summary of each edition: SPIJ dates D. U. 001-2002 on February 5, 2002, and it
  was printed on January 5.

- The page of the notice in El Peruano, `busquedas.elperuano.pe/dispositivo/NL/`
  and its number, links a PDF with real text. For a supplement, `SE` replaces
  `NL`, and for an extraordinary edition, `EX`. Its text keeps each paragraph on
  one line, so use it for an act that `amendments.json` quotes by lines. It
  leaves out the tables. Do not use `api/visor_html` for notices of 2007 to
  2016: it loses the accents.
- The page of the act on gob.pe. The transport ministry keeps the clipping of
  the gazette, and other ministries the signed act.
- The page of the gazette that Congress keeps,
  `leyes.congreso.gob.pe/Documentos/Leyes/27304.pdf`. It is an image and needs
  OCR.
- The copies on other sites, when Congress does not answer.
  `docs.peru.justia.com/federales/leyes/` has the PDFs of Congress, and
  `faolex.fao.org/docs/pdf/` has scans of the gazette on land, water, food and
  the environment. LP Derecho, `img.lpderecho.pe/wp-content/uploads/`, has scans
  of the gazette for a few laws of the nineties. Open the PDF before you trust
  it: some of its files, and most of those on Justia for 1993 to 1995, are the
  copy that Congress typed. That copy can lose words, so the gazette comes
  first.

When no place has the printing, add a row to
[Missing documents](missing-documents.md).

The daily text of SPIJ, `spij.minjus.gob.pe/Normas/textos/`, is not a
publication. SPIJ types it, and it repeats the mistakes of the captures. The
check rejects it as the source of any record.

## Verify an amended law

An amended law without a compilation needs its own publication and that of each
act that gave it text. Register them all, and list them in `comparison` with the
publication of the law first:

```json
"comparison": {
  "publications": ["elperuano-decreto-legislativo-1094", "tc-exp-00022-2011", "elperuano-ley-32735"]
}
```

Once they are registered, this finds them, writes `comparison` and prints the
differences still to decide. With none left it sets the state `verified`. Run it
again after each correction or decision:

```sh
python -m tools.verify_law pe-ley-refineria-talara-ley-30130
```

If one is missing, the tool names it and writes nothing. The law has no
`comparison` and stays `in-review`. The comparison also covers a text that
another act changed before it ruled, which no version of the law shows.

When a wide search does not find the publication of one act, name the act in
`comparison.without_publication` of `record.json` and say where you searched.
The tool then compares every other text, and `show` warns that the texts of that
act come from SPIJ alone. The act must have given the law a text and must not be
archived; the reader rejects the entry otherwise.

Another printing can hold words that the first one lacks: the decree that a
consolidated text orders, or an older official edition. Archive it and add its
name to `comparison.other_publications`. The tool rebuilds `publications` on
each run and keeps this list.

Look for the fe de erratas of each act, usually in the sixteen days after it.
The capture marks what it corrected with "RECTIFICADO POR FE DE ERRATAS".
Register the notice with the day it came out, and `tools/verify_law.py` adds it
to the list:

```sh
python -m tools.gather_publications --act fe-de-erratas-decreto-legislativo-1132 2012-12-11
```

The archive keeps the corrected words, and the decision on the first printing
cites the notice. A notice can also change a start date.

## Build and review

1. Run `python -m laws build`, then `python -m laws coverage`. The count of
   articles must match the official text. If the reader stops or misses a part,
   the capture may need [another key in the record](law-record.md).
2. [Resolve the review entries](review-entries.md).
3. [Decide the differences](comparison.md) with the official text.

[How the archive works](architecture.md#comparison-with-a-reference-edition)
says when a law takes the state `verified`.
