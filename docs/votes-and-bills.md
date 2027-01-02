# Link a law to its bill and its votes

The amending laws of the archive have their bills and votes in
[`catalog/bill-files/`](../catalog/bill-files). The reforms of the Constitution
have theirs in `votes/`. `python -m laws coverage` counts the laws that still
lack a bill, a tally or a list of names.

## Find the bill of a law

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
3. If the source gives no count, write the reason in `without_tally`.
4. If the sheet contradicts the label of the portal, say so in `without_tally`
   and record the case in
   [`catalog/discrepancies.json`](../catalog/discrepancies.json).

The portal prints on each step the state of the bill, not the result of the
step. A letter or a rejected reconsideration also says "APROBADO". Only `detail`
tells them apart, so the check takes as an approval of 2021 or later only a vote
whose `detail` does not say that it failed.

A later import of the same bill keeps these readings.

## Count many approvals at once

`python -m laws coverage` shows how many approvals wait for a count. These steps
settle them for every law:

1. Download the vote sheets that the dockets date on the day of each approval.
   The server fails at times, so repeat the command until it asks for nothing
   more:

   ```sh
   python -m tools.gather_sheets captures
   ```

   Add `--portal captures/dockets` for the bills of 2021 and later, whose sheets
   are in the dockets you captured.

2. Read the sheets with OCR, as in
   [the names of a vote](#add-the-names-of-a-vote-on-a-law).

3. Let the tool take the tallies that are certain:

   ```sh
   python -m tools.read_tallies captures/readings --candidates captures/candidates.json
   ```

   It writes a tally only when the total that the sheet prints equals its names
   one by one, and the sheet has the date of the step and a bill of the law. It
   lists the other approvals with the reason. A sheet read at two resolutions
   gives more certain names: pass both folders.

4. Read the others by eye. Write one line for each in a TSV file, with the count
   or the reason for having none, and save it with
   `python -m tools.record_counts FILE`. The header of
   [`tools/record_counts.py`](../tools/record_counts.py) gives the columns. A
   step that failed, such as a rejected reconsideration, gets a reason and not a
   count.

## A law of 1995 to 2021

For a law of these years, capture its docket from the historical archive:

```sh
python -m tools.capture_historical_docket captures/records ley-30924
```

[`bills/laws-1995-2021.csv`](../bills/laws-1995-2021.csv) holds the bill that
Congress published as each law, and the command finds the docket there. It takes
several laws at once. If the file has no docket for the law, or has several,
pass the page with `--docket URL`. The command needs `poppler-utils`. It saves
the vote sheets as images, the debates as text and a draft `ley-30924.json`. The
follow-up sheet of the bill gives the draft its year, its suffix, the bills
joined to it and one step for each dated approval. If the server fails, repeat
the command: it downloads only what is missing.

`--draft-only` saves the draft alone, without sheets or debates. Use it to link
many laws to their bills first and read their votes later.

Complete the draft by eye. Each of its laws has the format of a file in
[`catalog/bill-files/`](../catalog/bill-files):

- A bill number that ends in `??` has no proposer in the register or in the
  follow-up sheet. Read it on the first page of the bill, not in the minutes or
  the debate, which sometimes cite it wrongly.
- A docket can join bills of an earlier Congress. The draft gives each one the
  period whose register has its number and its date. Check the year of a bill
  that is older than the law's own period.
- Give each vote its tally in `tally`, with the vote sheet and its page as
  `source`. `tally` is the result printed on the sheet. It leaves out the votes
  stated aloud afterwards. An approval without `tally` or `without_tally` stays
  in the table of `python -m laws coverage` as a vote to find.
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

## A law of 1993 to 1995

Search the Diario de los Debates by the words of the law. This address lists the
sessions that contain them:

```text
https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/SesionesPleno?SearchView&SearchMax=0&Count=2000&Query=<words>
```

The search does not cover the text of the sessions of January-May 1993. Search
for the date instead, such as `mayo+1993`, download each session and read it
with `pdftotext -layout`.

The debate names the bill. Write its number as `00364/1993-CCD`. The Diario
online has no working session between June 1993 and January 1994.

## A law without a known bill

When no source identifies the bill, omit `bill` and record `gap.detail` with the
search result and `gap.sources` with the official sources checked. Such a law
can still have steps, and each one needs its own `source`.
`python -m laws bill-file ley-<number>` prints the gap, its sources and the
steps.

## Add the names of a vote on a law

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

Votes since 2001 can have their names in the minutes or in the Diario instead.
The index of the Diario omits the sessions since August 2017, but the dockets
link many of them. The docket of any other bill debated that day serves. Extract
the text with `pdftotext` to `TEXTS/<document>.txt` and run
`python -m tools.read_minutes TEXTS --write`. For a roll call that the columns
of the Diario break, extract again with `pdftotext -raw`. The file of a list is
named after the date and the page, so when one page has two votes, cite for each
the page that prints its own roll call. Two votes of one session can have the
same tally. The command therefore writes a list only when its title names a bill
of the law. It prints the other lists that add up with their position. Read the
page, and pass the right one with `--accept KEY@START`.

If the source prints no names, or its names do not add up to its own total, save
the reason with `python -m tools.record_counts FILE`. It goes in `without_list`.
The check fails when a tally since 2001 has neither a list nor a reason.

[`catalog/legislators.json`](../catalog/legislators.json) holds the members of
each period. For a new period, add its first day to `TERMS` in
`laws/legislators.py`. Then
`python -m tools.gather_legislators captures/readings` proposes the list from
the sheets already read. Compare it with the official one.

## Add a vote on a reform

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
