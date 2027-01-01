# Adding and updating sources

Every change starts with a new copy of an official source. You compare it with
the archived copy, review what is ambiguous, and save it. The derived files are
rebuilt by command. Never edit `texts/`, `versions/` or the tables in `review/`
by hand.

## Requirements

`mise install` installs Python and the documentation formatter. The capture
tools also need [agent-browser](https://github.com/vercel-labs/agent-browser),
because SPIJ and the Congress portal draw their pages with JavaScript. Set
`LAWS_BROWSER` to use another command that accepts the same orders:

```sh
export LAWS_BROWSER="agent-browser"
```

The capture tools read the public pages. They do not sign in.

## Update a law

Take the capture identifier from `record.json` in
[the folder of the law](architecture.md#the-folder-of-a-law). The Penal Code has
two. The TUO of Ley 27444 comes from a PDF and has no capture tool.

```sh
mkdir -p captures
python -m tools.capture_spij H682695 captures/H682695.txt
python -m laws ingest H682695 captures/H682695.txt
```

`ingest` reads the new capture and lists each difference in one of two groups:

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
python -m laws ingest H682695 captures/H682695.txt --apply
```

If there are changes to review, `--apply` stops. Compare each one with the
source, then add `--reviewed`. The command stores the capture, its date and its
hash, and rebuilds the derived files. `--reviewed` alone is an error. A law in
the state `verified` accepts no annotation without a resolution. Then remove
`captures/` and run `mise run check`.

## Record an act of the Constitution

The Constitution accepts only acts with a file in
[`catalog/acts/`](../catalog/acts). Before you apply a capture with a new
reform:

1. Capture the reform law from SPIJ into `sources/spij/`. The `.json` file
   beside the text holds its URL, date and SHA-256 hash.
2. Write `catalog/acts/<act>.json` with the title, publication date, capture and
   class of the act.
3. If the law defers its commencement, add `commencement` with the date, the
   clause, the source of the date and the rule used. If no source gives the
   date, do not apply the capture yet.
4. Add the reform to [`catalog/reforms.json`](../catalog/reforms.json) and its
   bills and votes to
   [`catalog/reform-procedures.json`](../catalog/reform-procedures.json).

A deferred act of a code uses the same `commencement` entry. It clears the
review entry that says the commencement date cannot be calculated.

An act has one publication date in every text it modifies. `check` stops when
two annotations give the same act different dates. Read the date in the gazette
and correct the annotation that is wrong.

## Resolve a review entry

Read the entry in `review/<law>.tsv` and find the amending law. Only an entry in
the state `to-review` needs a decision. These are the outcomes:

- **The annotation needs a decision.** Add a resolution to `decisions.json` in
  the folder of the law, as in
  [that of the Penal Code](../catalog/laws/pe-codigo-penal-dl-635/decisions.json).
  It copies the annotation, gives the reason, links the source and names one
  `action`:

  | `action`              | Effect                                                                                       |
  | --------------------- | -------------------------------------------------------------------------------------------- |
  | `close`               | Ends the paragraph that starts with the words in `paragraph`                                 |
  | `replace`             | Ends the paragraphs that start with the words in `paragraphs` and puts the quoted text there |
  | `strike`              | Removes the words in `phrases` from `paragraph`, when a ruling struck only those words       |
  | `interpret`           | Keeps the text of `paragraph` and warns how a ruling orders it to be read                    |
  | `undated`             | Leaves the change out of the dated text, because no source gives its date                    |
  | `awaiting-regulation` | Leaves the change out until the act that starts it is published                              |
  | `no-effect`           | Leaves the change out, because it never altered a dated text                                 |

  When the replaced text is a table, its cells repeat and first words do not
  name one paragraph. Then `close` and `replace` take `start` in place of
  `paragraph` or `paragraphs`. It ends every live paragraph from the one that
  starts with those words up to the annotation.

  `no-effect` also settles a change that waited for a regulation that was never
  published.

  `close` with `paragraph` removes a paragraph that a later act repeals before
  it starts. The queue then marks the act that added it as `no-effect`.

  When an article carries the same annotation twice, write one resolution for
  each. They apply in the order of the capture.

  An annotation that only mentions a ruling accepts `close`, `strike`,
  `replace`, `interpret` and `no-effect`. There, `close` takes a list in
  `paragraphs`, and `replace` puts the text after the annotation in place of the
  article. An annotation that repeals a whole chapter or title accepts
  `no-effect` and `awaiting-regulation`, and `close` when the act repeals the
  heading and keeps the articles.

- **The date is known but SPIJ does not print it.** Add `commencement` to the
  act. If only some articles start on that day, list them in
  `commencement.units`. The others keep the ordinary date of the act. If the act
  gives a second date to other articles, add that clause to
  `commencement.separate_starts` with its own `units`. Add `law` to a clause
  that names articles of only one of the laws the act changes. If it defers a
  single paragraph, add its first words as `paragraph`. If it repeals a single
  paragraph on another day, add the first words of the repealed text as
  `repealed`. If the date applies only in some districts, name them in
  `territory` and explain the others in `rest`. With `units`, the notice appears
  only on those articles.
- **SPIJ omits a change that the gazette prints.** Add a correction to
  `corrections.json`. `line` names the line. Without it, give `capture`, and the
  correction applies to the line of that capture that starts with `begins`. Its
  `read_as` repeats the line, then adds the missing annotation and the new text
  after `\n`. Give the gazette as `source`. `read_as` takes the place of the
  words in `begins` and keeps the rest of the line. Add `"whole_line": true` to
  replace the whole line, or to remove it with an empty `read_as`.
- **SPIJ glues two words, splits one or loses a final mark.** Add a correction
  with `says`, the wrong words, in place of `begins`. The line must hold them
  exactly once, and `read_as` replaces only them. A `\n` in `read_as` splits the
  line, as when an annotation is glued to the text it closes. The comparison
  with the official publication ignores spaces and marks, so it does not show
  these faults. Search for them after each new capture:

  ```sh
  python -m tools.review_spacing pe-codigo-penal-dl-635 --save captures/misprints.json
  ```

  It proposes only what the publication prints otherwise. Read each proposal: a
  publication also splits words, and a title can match the words of a sentence.

- **SPIJ splits a table cell into several lines.** Add a correction with `end`,
  the last line of the cell. `read_as` takes the place of all the lines from
  `line` to `end`.
- **A later act repealed the act that made the change.** SPIJ says so in the
  same annotation, after "Posteriormente". Add a correction that splits the line
  in two: one annotation for the change and one for the repeal, each with its
  act and date. If several paragraphs share the annotation, give each its own
  pair.
- **A repealed article still applies in some judicial districts.** Add it to
  `residual-force.json` with the clause that keeps it and the law whose calendar
  replaces it.
- **A law suspended the article.** Add the period to `suspensions.json` with the
  clause that suspends it and the one that ends it. Read both laws, because
  SPIJ's annotations leave out some articles and overstate others. If the law
  suspends only part of an article, name the part in `parts`. If no law ends the
  suspension, leave out `end` and set `"indefinite": true`. Do the same for an
  article that waits for an act that was not found, from the day the law starts.
- **The reader does not know the form of the annotation.** Extend the grammar in
  `laws/grammar.py` or the reader in `laws/reader.py`, and check every version
  that the change moves.

Then rebuild and check:

```sh
python -m laws build
python -m laws check
```

If the official sources give no date, use `undated`. If they leave any other
doubt, leave the entry open.

## Add a vote

Create `votes/<law>-<date>.json` with the session, stage, text, result, counts
and sources. If a list of names exists, add a CSV with the same name and the
columns `name,vote`. The vote is `in_favor`, `against` or `abstain`.

- `roll_call.method` says how the list was read: text, oral roll call, OCR or
  visual reading. Compare OCR with the image before you save it.
- `roll_call.tally` is the count printed on the list.
- `roll_call.difference` explains a list that differs from the announced result.
- `prevails: true` on one entry of `tallies` says that this published count, and
  not the list, decides the result. Use it only when the list lacks members and
  `difference` says so. The count must give the final total of all three votes,
  with the stated votes included, and must be larger than the list. The names
  and their votes stay as printed: do not add a member the source does not name.
- `statements` holds the votes stated aloud after the electronic count. Each one
  replaces the vote of the listed member whose name contains its words. If more
  than one listed member matches, the check fails: write the full name. If the
  member meant is not on the list but shares a surname with one who is, the full
  name is also needed.
- `gap` says why there is no list. Before you write it, look at the vote sheet
  in the file of the bill: the Diario often omits names that the sheet prints.

The check compares each round with the legal number of members on its date. From
26 July 2026 write the chamber in `chamber`: `D` or `S`. When both chambers vote
on one day, end the name of each file with its letter, as in
`<law>-<date>-S.json`.

Then add the identifier to the reform in `catalog/reform-procedures.json` or to
the file of the failed bill in `bills/`.

## Update the bill registers

```sh
python -m tools.import_bill_registers 2026
```

The argument is the first year of a parliamentary period that the portal of
Congress still serves. If Congress prints a new state, the command or the check
fails until you give it a class in
[`catalog/bills.json`](../catalog/bills.json).

The older registers are closed and no command imports them. Those of 1980 to
1992 come from six PDF indexes of the Archive of Congress, and the periods with
a `historical_view` in the catalog come from its historical archive. A date that
the register of 1980 to 1992 prints wrong stays as printed in `printed_date`.

When a register contradicts the first page of a bill, add the number and the URL
of its PDF to `read_bills` in the period. The check then takes the number as
read.

## Link a law to its bill

Find the candidate bills, capture their data and import it:

```sh
python -m laws bills "código penal" --outcome published --period 2021
python -m tools.capture_dockets captures/dockets 1011 2280
python -m tools.import_dockets captures/dockets
```

Since July 2026 each chamber numbers its own bills. One chamber approves a bill
and the other reviews it under another number. Capture both dockets in the same
folder, each with its chamber: `D` for the Deputies, `S` for the Senate. The
importer joins them, and stops if the original bill is missing:

```sh
python -m tools.capture_dockets captures/dockets 535 --period 2026 --chamber D
python -m tools.capture_dockets captures/dockets 41 --period 2026 --chamber S
```

The capture saves, for each bill, the JSON data that the portal page loads. Each
step has its exact time there. The importer turns it into the date in Lima: an
evening vote read in UTC falls on the next day.

The importer links a bill only when its data says that it was published as a law
that changed one of the codes. It keeps the links it already had. For a law that
is already linked, the main bill stays the same: its steps change only when you
import that same bill, and another bill adds to the joined bills. For a new law,
the main bill is the one with the most steps, so import all its bills together.

The importer gives each approval the first document of its step as `source`.
That document is usually the vote sheet, an image that you read by eye:

1. Write the printed result in `tally`, and add the same numbers to `detail`.
2. If the step has several documents, set `source` to the sheet you read.
3. If the sheet contradicts the label of the portal, leave out `tally` and
   record the case in
   [`catalog/discrepancies.json`](../catalog/discrepancies.json).

A later import of the same bill keeps these readings.

For a law of 1995-2021, capture its docket from the historical archive:

```sh
python -m tools.capture_historical_docket captures/records ley-30924
```

[`bills/laws-1995-2021.csv`](../bills/laws-1995-2021.csv) holds the bill that
Congress published as each law, and the command finds the docket there. If the
file has no docket for the law, or has several, pass the page with
`--docket URL`. The command needs `poppler-utils`. It saves the vote sheets as
images, the debates as text and a draft `ley-30924.json`. The follow-up sheet of
the bill gives the draft its year, its suffix, the bills joined to it and one
step for each dated approval. If the server fails, repeat the command: it
downloads only what is missing.

Complete the draft by eye. Each of its laws has the format of a file in
[`catalog/bill-files/`](../catalog/bill-files):

- A bill number that ends in `??` has no proposer in the register or in the
  follow-up sheet. Read it on the first page of the bill, not in the minutes or
  the debate, which sometimes cite it wrongly.
- Give each vote its tally in `tally`, with the vote sheet and its page as
  `source`. `tally` is the result printed on the sheet. It leaves out the votes
  stated aloud afterwards. An approval without `tally` stays in the table of
  `python -m laws coverage` as a vote to find.
- If the printed result does not approve, read the minutes on the last page.
  When the votes stated aloud decided, put their total in `final_tally` and in
  `detail`.
- A rejected motion has no `tally`. Its count goes in `detail`.
- A sheet can cover several bills. Check that it names the bill of this law, and
  whether the Pleno or the Comisión Permanente voted.

Then add the folder to the catalog and read the result:

```sh
python -m tools.add_bill_files captures/records
python -m laws bill-file ley-30924
```

The command replaces the record of a law that already has one. It writes nothing
when a record breaks a rule of `python -m laws check`. One of those rules
requires each law to include the bill that Congress published as that law, as
its main bill or as a joined one.

The list of published bills, `bills/laws-1995-2021.csv`, is closed: the archive
it comes from ends in 2021.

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

When no source identifies the bill, omit `bill` and record `gap.detail` with the
search result and `gap.sources` with the official sources checked. Such a law
can still have steps, and each one needs its own `source`.
`python -m laws bill-file ley-<number>` prints the gap, its sources and the
steps.

## Add the names of a vote on a code law

The sheet that gives the tally in `tally` usually prints how each member voted.
Its list goes in `votes/laws/`, in a file named after the date and the `source`
of the step. Laws that cite the same sheet share the list.

1. Print the tallies that have no list, and download each URL as
   `captures/sheets/<document>.pdf`:

   ```sh
   python -m tools.recognize_sheets --pending
   ```

2. Read the sheets with OCR. This needs `poppler-utils` and `tesseract` with its
   Spanish data:

   ```sh
   python -m tools.recognize_sheets captures/sheets captures/readings
   ```

3. Write the lists that are certain:

   ```sh
   python -m tools.read_sheets captures/drafts captures/readings
   ```

   A list is written only when every name belongs to a member of that period and
   the votes add up to the tally. The other readings go to `captures/drafts`.
   Compare them with the image.

4. Write what you read by eye in a text file, and save it with
   `python -m tools.annotate_sheets FILE`. The command also refuses a list that
   does not add up.

If the sum is wrong, the tally in the catalog can be the error. Read the printed
result again before you doubt the list.

Votes of 2001 to 2007 can have their names in the minutes or in the Diario
instead. Extract the text with `pdftotext` to `TEXTS/<document>.txt` and run
`python -m tools.read_minutes TEXTS --write`.

If the source prints no names, write the reason in `without_list`, in the step.
The check fails when a tally since 2001 has neither a list nor a reason.

[`catalog/legislators.json`](../catalog/legislators.json) holds the members of
each period. For a new period, add its first day to `TERMS` in
`laws/legislators.py`. Then
`python -m tools.gather_legislators captures/readings` proposes the list from
the sheets already read. Compare it with the official one.

## Update the national inventory

```sh
python -m tools.import_inventory
```

The command prints the laws that El Peruano added or changed. It stops without
writing if the response omits a law already recorded. The server sometimes drops
the connection. If it does, wait a few seconds and run it again, or download the
response and pass it with `--capture FILE`.

## Update the subject index of SPIJ

```sh
python -m tools.capture_spij_index captures/spij-index
python -m laws index --state absent
```

The tool reads the 94 subjects of the index and rewrites
`catalog/spij-index.csv`. It saves one file per subject and does not read again
a subject whose file exists, so run it again if it stops, and use an empty
directory for a new copy. SPIJ does not answer every network: if the pages stay
blank, run the tool on another computer and copy the directory of captures.

When the page of an absent law says that it was repealed, or opens another
document, add a row to `catalog/index-discards.csv` with its identifier,
`repealed` or `wrong-link`, and a note that names the act or the document.

1. Capture it from SPIJ and store it in the archive. The name of the file is its
   SPIJ identifier:

   ```sh
   python -m tools.capture_spij H767998 captures/H767998.txt
   python -m tools.register_source capture captures/H767998.txt --title "Ley Orgánica de Municipalidades"
   ```

   When SPIJ does not carry the law, archive it as El Peruano published it, and
   give the acts that change it an `amendments.json`, as below. The number in
   the address is the one of the page of the law:

   ```sh
   curl -s https://busquedas.elperuano.pe/api/visor_html/2039240-2 -o captures/ley-31419.html
   python -m tools.register_source publication captures/ley-31419.html --title "Ley 31419" \
     --url https://busquedas.elperuano.pe/dispositivo/NL/2039240-2 --date 2022-02-15
   ```

2. Write its `record.json` with the tool below. The two numbers are the first
   line of the text in the capture and the line that follows its last one:

   ```sh
   python -m tools.register_law pe-ley-control-tabaco-ley-32159 H1388988 22 258 \
     --title "Ley del Control del Consumo de Productos de Tabaco, Nicotina o Sucedáneos de Ambos"
   ```

   The tool counts the articles and takes the ordinary first day in force. Pass
   `--start` when the law or its regulation sets another day. If the law has a
   row in `catalog/inventory.csv`, name it in `inventory_row`. A law without
   that row must be in the subject index of SPIJ.

   If the law puts some articles in force on another day, list them in
   `own_starts` with that day, the clause and its source. A range such as
   `143..311` names every article between the two numbers. When the clause
   delays one paragraph and not the whole article, add `paragraph` with the
   first words of that paragraph. A part may also start before the rest of the
   law.

   Read the final provisions for an end date too. Add the period to
   `suspensions.json` with `expiry`. When the clause names an event whose day is
   not known, explain it in `notice`.

   The comparison with the printing cannot show a wrong start or a missed end,
   because the text matches either way. This tool prints the clauses of a law
   that its `record.json` does not answer:

   ```sh
   python -m tools.review_dates pe-ley-control-tabaco-ley-32159
   ```

   Each line is a lead, not an error. Some rule a contract or another law, and
   others repeat a `start` that is already right. The tool misses a clause that
   does not use a verb such as "entra en vigencia" or "rige".

   A line marked `mismatch` says that the law changes another one on a day when
   none of its own parts starts. One of the two dates is wrong. Correct the
   `start` of the law, or record the start of its changes in `catalog/acts/`.

   A line marked `ignored clause` says that an amending act orders its own start
   for the day after its publication, but its changes start on another day. This
   happens with acts of 1980 to 1993: without a clause, those started on the
   16th day. Copy the clause to the `commencement` of the act in
   `catalog/acts/`. The tool reads only acts whose printing is archived, and it
   misses a clause that the scan garbled.

   A law may wait for its regulation. Search El Peruano for that act by its
   number: `numeroDispositivo` holds it. If the regulation is not published yet,
   suspend every unit from the first day with `"indefinite": true`, and add the
   regulation to the table of [the plan](plan.md).

3. If El Peruano has a compilation, extract the pages of the law from the PDF
   with `tools/extract_compilation.py`, into a file with the key of the law as
   its name. Use `--no-footer` when its pages have no footer. Then run
   `python -m tools.register_source edition`, which writes its data beside it in
   [`editions/original/`](../editions/original), and name it in `comparison`.
   Add to `running_heads` a regular expression for each thing the edition prints
   around the law, such as page headers and the approving decree.

   Without a compilation, a law that no act has amended is compared with its own
   publication, on the first day in force. Register the text of the publication
   and name it in `comparison`:

   ```sh
   python -m tools.register_source publication captures/ley-27304.txt --title "Ley 27304" \
     --url https://leyes.congreso.gob.pe/Documentos/Leyes/27304.pdf --date 2000-07-12 \
     --publisher elperuano-en-congreso --method "Lectura óptica de la imagen del PDF"
   ```

   `--publisher` says who printed the text: `elperuano`, `elperuano-en-congreso`
   for a page of the gazette that Congress keeps, `mtc` for the updated text of
   the transport ministry, `minem` for the annotated edition of the mining
   ministry, `produce` for a page of the production ministry, `congreso` for a
   copy that Congress typed, or `tc` for a ruling of the Constitutional Court.
   `--method` says how a scan was read. Read on the image each passage where the
   scan and the capture differ, and correct the reading, never the capture,
   unless the image proves the capture wrong. If a program restored misread
   words by comparing them with SPIJ, say so in `--method`.

   These places have the text of a publication, the best first:

   - The edition of the day in El Peruano. Its search page keeps the PDF of each
     edition from May 1997 on, with real text. Editions from January 1996 to
     April 1997 are page images, so read them with OCR. The tool finds the
     edition, cuts each act that the law still needs and registers it:

     ```sh
     python -m tools.gather_publications pe-ley-refineria-talara-ley-30130
     ```

     It refuses a cut that lacks the words the act gave to the law. It reads
     `law`, `decreto-ley`, `decreto-legislativo`, `decreto-de-urgencia`,
     `decreto-supremo` and `resolucion-sbs`. A few days have no edition, such as
     2014-04-24. The tool then tries the bulletin of Congress. An act printed in
     a special supplement is missing from the edition, so the tool also reads
     the PDF of each notice of the day that names it.

     SPIJ dates a few acts wrongly. When no edition of the day has the act, the
     tool looks for its number a year before and after, and says the day it came
     out. Correct the date in `corrections.json`. The search only knows the
     number of a notice since the end of 2006. For an older act, look for it in
     the summary of each edition: SPIJ dates D. U. 001-2002 on February 5, 2002,
     and it was printed on January 5.

   - The page of the notice in El Peruano,
     `busquedas.elperuano.pe/dispositivo/NL/` and its number, links a PDF with
     real text. For a supplement, `SE` replaces `NL`, and for an extraordinary
     edition, `EX`. Its text keeps each paragraph on one line, so use it for an
     act that `amendments.json` quotes by lines. It leaves out the tables. Do
     not use `api/visor_html` for notices of 2007 to 2016: it loses the accents.
   - The page of the act on gob.pe. The transport ministry keeps the clipping of
     the gazette, and other ministries the signed act.
   - The page of the gazette that Congress keeps,
     `leyes.congreso.gob.pe/Documentos/Leyes/27304.pdf`. It is an image and
     needs OCR.

   The daily text of SPIJ, `spij.minjus.gob.pe/Normas/textos/`, is not a
   publication. SPIJ types it, and it repeats the mistakes of the captures. The
   check rejects it as the source of any record.

   An amended law without a compilation needs its own publication and that of
   each act that gave it text. Register them all, and list them in `comparison`
   with the publication of the law first:

   ```json
   "comparison": {
     "publications": ["elperuano-decreto-legislativo-1094", "tc-exp-00022-2011", "elperuano-ley-32735"]
   }
   ```

   Once they are registered, this finds them, writes `comparison` and prints the
   differences still to decide. With none left it sets the state `verified`. Run
   it again after each correction or decision:

   ```sh
   python -m tools.verify_law pe-ley-refineria-talara-ley-30130
   ```

   If one is missing, the tool names it and writes nothing. The law has no
   `comparison` and stays `in-review`. The comparison also covers a text that
   another act changed before it ruled, which no version of the law shows.

   When a wide search does not find the publication of one act, name the act in
   `comparison.without_publication` of `record.json` and say where you searched.
   The tool then compares every other text, and `show` warns that the texts of
   that act come from SPIJ alone. The act must have given the law a text and
   must not be archived; the reader rejects the entry otherwise.

   Another printing can hold words that the first one lacks: the decree that a
   consolidated text orders, or an older official edition. Archive it and add
   its name to `comparison.other_publications`. The tool rebuilds `publications`
   on each run and keeps this list.

   Look for the fe de erratas of each act, usually in the sixteen days after it.
   The capture marks what it corrected with "RECTIFICADO POR FE DE ERRATAS".
   Register the notice with the day it came out, and `tools/verify_law.py` adds
   it to the list:

   ```sh
   python -m tools.gather_publications --act fe-de-erratas-decreto-legislativo-1132 2012-12-11
   ```

   The archive keeps the corrected words, and the decision on the first printing
   cites the notice. A notice can also change a start date.

4. Run `python -m laws build`, then `python -m laws coverage`. The count of
   articles must match the official text.
5. Work through the review entries.
6. Work through the comparison, as below.
   [How the archive works](architecture.md) says when a law takes the state
   `verified`.

Some captures need one more key in `record.json`:

- `is_edition: true`: the law enters the archive as a consolidated edition, so
  its first text already holds articles that an earlier act added. The check
  then accepts an article with a letter that no act in the archive adds.
- `footnotes: true`: the capture prints its amendments as numbered notes at the
  end of the text.
- `additions`: the capture prints an added heading and leaves its annotation
  somewhere else. The key gives the line of the heading, the line of the
  annotation and the act.
- `origins: true`: a consolidated text prints under each article the old
  provision it comes from, as in "(Art. 20, inc. a), Dec. Leg. Nº 708)". The
  reader drops those lines and keeps the mark of an amendment that follows one.
- `titles_with_stop`: the capture prints the title of an article on the line
  above it and ends it with a period. `except` lists the lines that look like a
  title and are the end of the previous article.
- `titles_on_their_line`: the capture prints the title of an article on the line
  of its number and ends it with a period. The reader finds these titles without
  help when three of every four articles of the law have one. Then a short line
  that ends in a period and has text after it is a title too. The key corrects
  that rule. With `except`, every such line is a title except the ones listed.
  With `only`, only the ones listed are, and an empty list means none.
- `repeated_numbers`: two articles, two dispositions or two titles of the law
  carry the same number. The key lists the heading line of the second one, and
  its unit takes the suffix `-repetido`.
- `printed_tables`: the article prints a table, and the capture gives one line
  per cell, or it lists requirements for several cases and some of them repeat.
  The key lists the heading line of each such unit. The checks for a repeated
  paragraph and a repeated numeral skip it.
- `quoted_articles`: the article quotes an article, a title or a disposition of
  another law, and the quoted heading has the same form as the headings of this
  law. The key lists the line of each quoted heading, which stays as text of the
  article that quotes it. `articles` is the number of the last article of the
  law itself. `check` rejects a higher number in the first text of the law,
  because it is a quoted article or `articles` is wrong.
- `omitted_articles`: the publication skips these numbers, or the capture lacks
  those articles. The key lists numbers and ranges such as `64..115`. `check`
  rejects any other gap. A gap may hide an article whose heading is misspelled,
  so look for it in the article before.
- `inserts`: SPIJ omits the text of repealed articles, and a printing in
  `sources/` has them. Each entry takes from the printing `id` the lines from
  `first_line` up to `end_line`, which stays out, and puts them before the line
  `before` of the capture. `occurrence` says which one, when that line repeats.
  The corrections of the law do not reach these lines, and no second copy checks
  them, so proofread them against the page images.
- `omitted_dispositions`: the publication skips these dispositions. The key
  gives the numbers of each section, as in `{"complementarias-finales": [11]}`.
  `check` rejects any other gap or step back in the ordinals of a section. The
  disposition that breaks the order is quoted from another law and belongs in
  `quoted_articles`, or the heading of the missing one is misspelled.
- `without_final_stop`: the publication leaves out the period at the end of a
  paragraph, so the reader takes it for the title of the next article. The key
  lists each such line, which stays as text. `check` rejects an article or a
  disposition that has a title and no text, because its only paragraph was read
  as the title.
- `labels`: an article prints its own title, and the line above it has no final
  period. The reader stops, because that line may be the last cell of a table or
  a paragraph of the article before. When it is text, declare it in
  `without_final_stop`. When it names a section, or SPIJ added it, declare it
  here and it stays out of the articles. The reader already knows a line that
  says "Capítulo", "Título" or "Sección", or that is all in capitals.
- `end_occurrence`: in an entry of `captures`, the closing line in `end_line`
  appears more than once, and the number says which one ends the law.
- `annexes`: in an entry of `captures`, the annexes printed after the closing
  line, in order. Each has the name of its unit in `unit` and its heading line
  in `first_line`. An annex ends where the next one starts, or at the line in
  `end_line`. `indent` joins to a definition the lines indented by that many
  spaces, for a glossary printed in two columns. When later acts amend the lists
  of an annex one by one, declare one unit for each list.
- `glossary`: in an entry of `captures`, an article is a glossary printed in two
  columns. The key gives the first line of the article in `first_line`, the line
  that follows it in `end_line` and the column of the definitions in `indent`.
- Text under a heading such as "Disposiciones Finales" with no ordinal forms one
  unit, named after the heading. Text that no unit takes is a pending item,
  "texto fuera de toda unidad", and the command `review` lists it.
- The same capture may appear in several entries of `captures`, in the order in
  which the parts are read. Use it when the capture prints the text of a
  replaced section away from its place.

After the closing formula, look for annexes that `end_line` cut off or that the
reader joined to the last disposition. Archive an annex when it is text. Leave
out blank forms and tables that the capture broke, and say so in `notice`.

The unit of an "Artículo adicional" is `adicional`, and `articles` leaves it
out. The unit of an "Artículo único" is `unico`. A law whose only article is
that one has `articles: 0`. When a later act prints that text as article 1 to
add more articles, `unico` ends on that day and `1` starts.

## Amendments announced without their text

Store the publication of the act in `sources/elperuano/` or `sources/congreso/`,
add its file to `catalog/acts/` and write one entry per article in the
`amendments.json` of the law, in the order in which the acts take effect:

| Field                 | Use                                                                                                                                                    |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `unit`, `act`         | The article of the archive and the act that changes it                                                                                                 |
| `passages`            | The passages to copy, as line ranges (`lines`) of the publication                                                                                      |
| `whole_unit`          | The passages replace the whole article                                                                                                                 |
| `after`, `division`   | The unit is new and goes after `after`. `division` makes it a chapter or other heading                                                                 |
| `repeal`              | The act repeals the article. `line` is the line that proves it                                                                                         |
| `strike`              | A ruling removes `phrases` from `paragraph`, or all of it, and may leave `notice` on it                                                                |
| `restore`             | A ruling voids the act named in the value. The text that act replaced returns when the ruling takes effect. It also serves for an act whose term ended |
| `awaiting_regulation` | The change waits for another act. The value says which one, and `line` is the line that proves it                                                      |
| `renumber`            | The number the act cites and the number the archive uses                                                                                               |
| `note`                | The line of the annotation that announces the change, when it is not in the article                                                                    |
| `without_note`        | The act is later than the capture, so no annotation exists. Its date comes from `catalog/acts/`                                                        |
| `partly_noted`        | The capture notes the act in the article, or in the line of `note`, and leaves out this part of the change                                             |

A passage of `passages` goes to the end of the article unless `start` and `end`
give the first words of the paragraph it replaces and of the one that follows.
`is_title` marks the title of the article, `join` joins the lines that a PDF
split, and `numbered_items` adds the numbers that the act does not print. When a
correction notice reprints the passage, `corrected` names the archived source of
the notice, and `lines` counts the lines of that source.

The build stops when the date of the annotation and the date of the publication
disagree, or when a passage matches more than one paragraph.

## Tables that the capture only links

SPIJ replaces some annexed tables with a link to a PDF and lists the acts that
changed them under it. `tables.json` of the law rebuilds each table from the
official printings, row by row.

1. Extract the table of each printing. Use `tools/extract_ruled_tables.py` when
   the PDF draws the lines of the table, and `tools/extract_penalty_tables.py`
   when it does not. Both write one row per line, with the cells between bars.
   Compare the result with the page, because a cell can be lost, then register
   it as a publication named `ACT-tablas`.
2. In `tables`, give each table its `unit`, the `rotulo` the printing uses and
   the `heading` readers see. `link_line` and `end_line` are the first and last
   lines of its block in the capture. `source` is the first printing of the
   table. Leave it out when a later act creates the table.
3. In `changes`, add one entry per act, in the order in which they take effect.
   For each table, `rows` names the rows the act prints and `remove` those it
   repeals.

| Field          | Use                                                                     |
| -------------- | ----------------------------------------------------------------------- |
| `notes`        | The lines of the capture that annotate the change                       |
| `without_note` | Why the capture has no annotation. Give this or `notes`, never both     |
| `rows`         | Rows to copy. `[destination, origin]` when the act prints another key   |
| `remove`       | Rows the act repeals                                                    |
| `proof`        | Lines of the publication that repeal them, when the annotation does not |
| `dotted_rows`  | Rows whose only change is the cell of points                            |
| `start`        | The day these rows start, when the act delays some of its changes       |

`notices` lists the annotations that change no row, such as a suspension, with
the reason in `reason`.

A row is named by article and number (`174/8`). The other keys are `nombre`,
`rubro 2`, `guion 4`, `nota 5` and `nota 21 párrafo 3`. With
`"rows_by": "codes"`, as in the traffic regulation, a row is named by its code
(`M.20`), and the other keys are `nombre`, `rotulo`, `columnas` and `grupo M`. A
row without a code continues the one before it.

Use the same file when SPIJ prints a table with its cells out of order and no
act has changed it. With `"rows_by": "lines"`, each line under the heading of
the annex is a row, `link_line` and `end_line` are both the last line of the
annex in the capture, and `changes` is empty.

The build stops when an annotation has no change, when a change names an
annotation of another act, or when an act prints a row that no change copies.
After a new capture, update `link_line`, `end_line`, `notes` and the lines in
`corrections`.

If the reference edition draws the lines of its tables, extract them with
`tools/extract_penalty_tables.py`, register them as a publication and name it in
`printed_tables` of `comparison`. If it prints the table in columns without
lines, give `column` in `comparison`: a regular expression for the cell in the
middle. The comparison then reads each row as one line.

## Decide a difference with the reference edition

`review/<law>-comparison.tsv` lists each difference. A row marked `undecided`
has no reason yet. Find the publication of the act that last changed the text,
and read it:

- **The archive is wrong and the publication proves it.** Correct it. A fault in
  the SPIJ capture goes in `corrections.json`. A change that the reader applied
  wrongly gets a resolution or a fix in the reader. The row then disappears.
- **The archive is right, or no publication settles it.** Add a decision to
  `comparison.json` with `unit`, `begins`, `kind` and `detail`. `begins` holds
  the first words of the paragraph. One decision covers a paragraph that the
  article repeats word for word. When `begins` holds a whole paragraph, it wins
  over longer paragraphs that start the same way.

For a row whose unit is `reference`, the edition prints a passage that no
current paragraph contains. It can be text that the archive lost, so look for it
first. Its decision uses `reference` as `unit` and copies the first words as the
row prints them.

| `kind`                | Meaning                                                   | Needs `sources` |
| --------------------- | --------------------------------------------------------- | --------------- |
| `not-of-the-law`      | A note or heading of the edition, not of the law          | No              |
| `publication-erratum` | The gazette printed the mistake, and the archive keeps it | Yes             |
| `reference-erratum`   | The mistake is in the reference edition                   | No              |
| `unpublished-erratum` | A clear mistake, and the original publication is missing  | No              |
| `extraction`          | The PDF text is out of order, and the law is the same     | No              |
| `variant`             | Two wordings or layouts of the same rule                  | No              |
| `other-version`       | The edition prints text from before or after the date     | Yes             |
| `substance`           | The rule itself differs, and a source decides             | Yes             |

[`laws/formulas.py`](../laws/formulas.py) decides the promulgation formula and
its signatures, so they need no entry. It also decides the preamble, even when
the columns of the gazette split it. A formula with other text in it still needs
one. So does a piece of a table: a rule loose enough to accept mixed columns
would also accept a paragraph that lost a word such as "no".

The comparison ignores how a number is printed: `No. 5` is `Nº 5`, and `28o.` is
`28º`. Older issues use both forms.

The check rejects a decision whose difference no longer exists, or that repeats
what the rule decides. It also rejects the state `verified` while a row is
`undecided`. After a change to the reader or to the rule, this prints and
removes the decisions of a law that are no longer needed:

```sh
python -m tools.prune_decisions pe-ley-residuos-solidos-dleg-1278
```
