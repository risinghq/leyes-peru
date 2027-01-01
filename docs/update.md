# Keep the archive current

Every change starts with a new copy of an official source. You compare it with
the archived copy, review what is ambiguous, and save it. The derived files are
rebuilt by command. Never edit `texts/`, `versions/` or the tables in `review/`
by hand.

Do this at least once a month:

1. Capture the Constitution and the codes again, and ingest what changed.
2. Import the current bill registers and the national inventory.
3. Capture the index of SPIJ, and [add the laws](add-a-law.md) it lists for the
   first time.
4. [Link each new amending law](votes-and-bills.md) to its bill and its votes.
5. Look for the publications that [some laws wait for](gaps.md).
6. Run `mise run check`.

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
the state `verified` accepts no annotation without a decision. Then remove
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
[What the archive holds](laws/scope.md) says which laws stay out.
