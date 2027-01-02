# How the archive works

The archive keeps a copy of each official source and derives the rest from it.
Dated text is never edited by hand.

```text
sources/ ──► reader ──► units with dated paragraphs ──► texts/, versions/
                 ▲                    │
   catalog/acts/                    ├──► review/  (what needs a person)
   catalog/laws/<law>/             └──► Git history (python -m laws export-history)

votes/ + catalog/reform-procedures.json + bills/ ──► reforms, votes and bills
```

`python -m laws check` rebuilds the derived files in memory and compares them
with the committed ones. A derived file that does not follow from its source
fails the check.

## Sources

Every archived text in [`sources/`](../sources) has a `.json` file of the same
name beside it, with its publisher, URL, capture date and SHA-256 hash. The
field `official` says whether a State body publishes the copy. A law whose
official printing is not open can be compared with a private one: then `show`
says so above every article. A line of evidence is written `H682678:2466`, which
is the source and the line number in its file.

The dated text comes from SPIJ, the legal database of the Ministry of Justice.
SPIJ prints the original wording of an article and then each change, with the
law and its publication date. That makes one capture enough to rebuild every
earlier version.

The Constitution is then compared with three independent copies: the text of
each amending law, the two printed editions of Congress, and a transcription of
the 1993 original. The codes are compared with compilations from El Peruano. The
two TUO editions of Ley 27444 are compared with editions published by MINJUSDH.

Differences between sources are recorded in
[`catalog/discrepancies.json`](../catalog/discrepancies.json) with the decision
taken. The check fails when a new difference appears and when a recorded one no
longer exists.

## The folder of a law

Each law has a folder in [`catalog/laws/`](../catalog/laws) with all that people
decided about it. Only `record.json` is required. The check rejects a file with
any other name, because the program would not read it.

| File                  | Content                                                           |
| --------------------- | ----------------------------------------------------------------- |
| `record.json`         | Title, state, first day in force and the captures it is read from |
| `corrections.json`    | Lines that a capture copied wrongly                               |
| `decisions.json`      | Decisions on annotations that the reader cannot apply             |
| `amendments.json`     | Changes announced without their text, or later than the capture   |
| `tables.json`         | Annexed tables that the capture only links, and their changes     |
| `comparison.json`     | The reason for each difference with the official publication      |
| `suspensions.json`    | Periods in which an article did not apply                         |
| `residual-force.json` | Repealed articles that still apply in some districts              |
| `calendar.json`       | The day the law started in each judicial district                 |

## Units and intervals

A law is a list of units: articles, dispositions, annexes, headings and
sections. A unit is a list of paragraphs. Each paragraph has the date it took
effect, the act that wrote it, the date it stopped, the act that ended it and
its source line. A version of an article is the set of paragraphs in force on a
day.

The interval belongs to the paragraph because Peruvian laws often change one
paragraph or one numeral. The evidence for each part of an article then stays
with that part.

A repealed article keeps its earlier versions. From the repeal on, queries show
the repeal and searches skip the text.

SPIJ writes each cell of a table of terms on its own line: the term, a lone `:`
or `=`, and the definition. The reader joins each row into one paragraph. It
knows the cells by the blank lines between them.

SPIJ adds a heading to most articles of the Constitution. The published text has
none, so the archive leaves those headings out.

## Commencement

A law takes effect the day after publication unless it says otherwise (article
109 of the Constitution). From July 28, 1980 to December 30, 1993 the ordinary
term was sixteen days: article 195 of the
[1979 Constitution](https://www.leyes.congreso.gob.pe/Documentos/constituciones_ordenado/CONSTIT_1979/Cons1979_TEXTO_CORREGIDO.pdf)
set "el décimo sexto día ulterior a su publicación". The archive applies it to
laws, legislative decrees and decree-laws of those years. By that rule the Penal
Code, published on April 8, 1991 without a clause of its own, begins on
April 24. Decrees and resolutions take effect the next day. A ruling of the
Constitutional Court that strikes down a law takes effect the day after
publication (article 204).

An act with another date has a `commencement` entry in its file in
[`catalog/acts/`](../catalog/acts). It holds the date, the clause that defers
it, the source of the date and the rule used to reach it. A query for a day
between publication and commencement shows the text still in force and prints a
notice.

One act can have several dates. `units` limits a date to the articles that its
clause names, and `separate_starts` holds the clauses that give other articles
another date. A date for a named article prevails over the one that SPIJ prints.
In `separate_starts`, `paragraph` limits the date to the one paragraph that
starts with those words, and `repealed` gives the day on which one paragraph
lost its force.

A law can also suspend an article for a time. The text does not change, so the
versions do not show it. `suspensions.json`, in the folder of the law, records
the law that suspended it, the act that ended the suspension and both dates. A
query for a day in that period shows the suspended text and prints a notice.

The same file records a temporary article that expired before a later law
extended it. `"expiry": true` marks that period, and the notice says that the
article had no force. A temporary text that no law extended has neither `end`
nor `ending`.

When an act starts by district, `territory` names the places where the date
applies and `rest` says what happens elsewhere. Queries print both.

For the codes, the reader applies the commencement clause that SPIJ quotes when
it gives a date or a number of days. When it gives neither, the archive counts
from the day after publication and queues the change for review.

## Annotations that need review

The reader applies an annotation only when it can tell which paragraphs change.
Otherwise it adds an entry to `review/<law>.tsv` with the unit, the state, the
line, the reason and the text of the annotation. `python -m laws review` counts
the entries by state, and `show` prints them for the article you read:

| State                 | Meaning                                                                 |
| --------------------- | ----------------------------------------------------------------------- |
| `to-review`           | Nobody has decided what the annotation changes                          |
| `undated`             | The change is known, but no source gives the day it took effect         |
| `awaiting-regulation` | The change waits for a regulation or decree that has not been published |
| `no-effect`           | The change never altered the dated text, and the reason is in the entry |

When two acts rewrite the same text, the one published later prevails, even if
the earlier one was due to take effect after it. The reader then drops the
earlier wording and marks its annotation `no-effect`. If the order of the acts
is not clear, the annotation stays `to-review`.

Two sources announce amendments without printing their text: the 2019 TUO of Law
27444 and the TUO of the Código de Ejecución Penal. For each, `amendments.json`
points to the published paragraphs and identifies the text they replace.
[`laws/amendments.py`](../laws/amendments.py) checks the publication date
against the annotation, then applies the text under the TUO's article numbers.
The same file carries acts published after the capture (`without_note`), which
take their date from `catalog/acts/`. The fields are in
[Write a change that the capture lacks](amendments.md#amendments-announced-without-their-text).

A ruling can order how a text must be read without changing it. The archive
shows that reading as a notice on the article, from the day the ruling binds
until the paragraph it refers to is replaced.

The 2026 TUO has its own instrument. It starts on May 1, 2026, with the
numbering in D.S. 006-2026-JUS. The published text stays in the source capture.
The archive applies the May 13 errata to the affected numeral labels as
corrections to that edition. Its article history starts with the decree that
approved the edition.

The Constitution admits no entry `to-review`. A law with one has the state
`in-review`, never `verified`. The other three states do not block a law: they
describe the sources, not pending work.

When a ruling strikes down some words of an article, a decision names them. The
archive closes the paragraph and opens one without those words. It does not
repair the grammar of what is left.

## Comparison with a reference edition

[`laws/comparison.py`](../laws/comparison.py) compares each law with an official
consolidated edition, on the date of that edition. A law that no act has amended
is compared with its own publication instead. An amended law without a
compilation is compared with its publication and those of the acts that gave it
text, in all its versions. A law with none of these has no comparison, so it
cannot take the state `verified`. The archive takes its text from SPIJ, so
nothing that SPIJ typed can prove it. That includes the daily gazettes on its
site, and the check rejects them as a source. When a publication is a scan,
`method` in its `.json` file says how it was read. The comparison works in both
directions:

- Each paragraph compared must appear in the edition or in one of the
  publications. With several publications, this does not prove which act gave a
  paragraph, or from which day.
- Each passage of the edition, or of the law's own publication, must appear in a
  paragraph compared. This finds text that the archive lost or ended too early.
  The other acts are left out, because they also amend other laws.

[`laws/printing.py`](../laws/printing.py) reads the edition. It ignores spaces,
accents and punctuation, because a PDF joins and splits words. It reports a
passage of the edition only from eight words up. Shorter ones are nearly all
headings and loose numbers, so a lost phrase of seven words or less would not
appear.

`review/<law>-comparison.tsv` lists the differences with their class and reason.
The reasons are in `comparison.json`, in the folder of the law. A rule gives the
reason for the promulgation formula and its signatures.
[Decide a difference](comparison.md) explains how.

A law takes the state `verified` when it meets three conditions. The check stops
when a law with that state fails one of the first two:

- It has no annotation `to-review`.
- Each of these differences has a reason, in both directions.
- Its dates follow the commencement that the sources give.

An annotation `undated` or `awaiting-regulation` does not block it: the gap is
in the sources, and queries print it. The state covers the current text, and
every version when the comparison is with the publications. The earlier versions
of a law compared with an edition rest on SPIJ and on the acts it cites. A
mistake that SPIJ and the reference share does not show either.

## Results of each law

[`laws/results.py`](../laws/results.py) reads and compares the laws in several
processes, one law at a time. It keeps each result in `.cache/`, which Git
ignores: the counts, the acts, the derived files and the first rule the law
breaks. `build`, `check`, `coverage` and `bill-file` all use it.

A result is valid while the hash of what the law reads stays the same. The hash
covers the program, all the acts, the folder of the law, and every capture,
publication, compilation or other law that its folder names. A change in one law
therefore recalculates that law. A change in the program or in an act
recalculates all of them, and so does CI, which starts without `.cache/`.

A new kind of input must enter `files_read`, or its changes go unseen.

## Reforms, votes and bills

- [`catalog/reforms.json`](../catalog/reforms.json) is the index of 36 reforms
  in the May 2026 edition.
- [`catalog/reform-procedures.json`](../catalog/reform-procedures.json) links
  each reform to its bills, its votes and its referendum.
- `votes/<law>-<date>.json` describes one vote: the session, the stage, the text
  voted, the result, every published count and its source. The CSV with the same
  name holds the vote of each member.
- `bills/<number>.json` holds the file of a constitutional reform that did not
  become law.
- [`catalog/bill-files/`](../catalog/bill-files) links each law that changed a
  code to the bill and the dated steps in the Congress portal.

A vote without a list of names says so in `gap`. A list that does not add up to
the announced count explains it in `difference`. A member who states a vote
after the electronic count appears in `statements`, apart from the list. The
query by member shows both and names the origin of each. The check counts one
vote for each member: the stated vote replaces the electronic one. If the list
lacks members, `prevails` marks the published count that decides the result. The
list and the query by member do not change, so no vote is given to a name that
the source does not print.

The check compares each result with the votes the Constitution requires for a
reform: more than two thirds of the legal number of members in each of two
rounds, or more than half before a referendum (article 206). The legal number
was 80 until July 1995, 120 until July 2011 and 130 until July 2026. Before
December 1992 it is the 180 of the Chamber of Deputies, the larger chamber.
Since July 2026 each vote names its chamber in `chamber`, and both chambers must
meet the threshold: 130 deputies (`D`) and 60 senators (`S`).

A commit never carries a member of Congress as its author. The history uses the
identity of the project, and the message links to the list of votes.

## Bill registers

[`catalog/bills.json`](../catalog/bills.json) describes the registers downloaded
from the Congress portal. Each row keeps the state that Congress prints. The
catalogue maps each state to a class, such as `archived`, `withdrawn` or
`rejected`. A state without a class fails the check.

The periods 1995 to 2016 come from the historical archive, which has one view
per Congress. The period 2021 and later come from the current portal. A bill
belongs to the period that numbered it: the last one that starts on or before
the year of the bill.

The registers decide the bill numbers of
[`catalog/bill-files/`](../catalog/bill-files). The check looks up every bill of
every law. It fails when the register has no such bill, or prints another year
or another proposer. The archive prints many old numbers without a suffix. For
those, the check compares the year with the date of presentation. Twelve bills
of 2006 contradict their register or are absent from it. `read_bills` names the
PDF of each one, where the number was read.

[`bills/laws-1995-2021.csv`](../bills/laws-1995-2021.csv) holds the bill that
Congress published as each law of 1995-2021. `laws/links.py` reads it, and the
check fails when the record of a law leaves that bill out. The page of a docket
can have another number than its bill, so the file keeps both.

## Bills and votes of the amending laws

[`catalog/bill-files/`](../catalog/bill-files) links each law that amends a code
to its bill. Most of the amending laws have a file there, and
`python -m laws coverage` counts those without one. A file whose bill is unknown
has a `gap` in its place. It can still have steps, each with its own source.
Bills of the Democratic Constituent Congress of 1993-1995 end in `-CCD` and have
no register, so the check cannot look them up. The `state` of a step decides
whether it is an approval. The words of `detail` do not, because committee
reports also say "por unanimidad".

A law of the two chambers that started in July 2026 has two dockets. `bill` is
the bill of the chamber that approved it first, and `review` is its number in
the chamber that reviewed it. Each step names its chamber in `chamber`: `D` or
`S`. That field decides the legal number, 130 or 60, and the member list of the
vote: `2026-2031-D` or `2026-2031-S`.

An approval holds its tally as numbers in `tally`. The check accepts a tally
only on an approval. The votes in favor must exceed those against, the sum must
fit in the legal number, and each number must appear in `detail`. A source that
prints no votes against or no abstentions leaves that count out: an absent count
is not a zero. An approval whose source gives no count says why in
`without_tally`. One with neither field is a vote that nobody has read yet.
`python -m laws coverage` counts the three cases by period.

`tally` is the printed electronic result. It leaves out the votes stated aloud
afterwards. When those votes decided the approval, as in the 35 to 35 of the
first vote of Law 32434, `final_tally` holds the result of the minutes that
counts them, and that result must approve. The check rejects it anywhere else.

[`votes/laws/`](../votes/laws/) holds the vote of each member, one CSV per vote
sheet. [`laws/vote_sheets.py`](../laws/vote_sheets.py) finds the list of a step
from its date and source. The check requires every name to belong to a member of
that period in [`catalog/legislators.json`](../catalog/legislators.json), and
every list to add up to its tally. A tally since 2001 without a list gives the
reason in `without_list`.

```sh
python -m laws bills "reforma constitucional" --period 2021 --state "Al Archivo"
```

The registers of 1980, 1985 and 1990 are indexes of the files that the Archive
of Congress keeps. A bill missing from them may still have existed, so the check
does not use them to confirm a number. Each chamber numbers its own bills: `-S`
is the Senate and `-D` the Chamber of Deputies. The index of the Deputies for
1990 also lists bills of the Senate, and bills of ministries that restart the
numbering, so a number can have more than one row. The index of the Deputies for
1980 lists the bills that came from the Senate by the number of the letter that
sent them, such as `64/81-CD-SEN`. `SN` marks a bill without a number.

## National inventory

[`catalog/inventory.csv`](../catalog/inventory.csv) is the list of laws that El
Peruano keeps up to date. A law of the archive points to its row, and every
other row is pending. A law that the list leaves out has no row, and must be in
the index below.

[`catalog/spij-index.csv`](../catalog/spij-index.csv) is a second, wider list:
every norm of the public subject index of SPIJ, one row each, with its number,
its title and its subjects. Its identifier is the one of the SPIJ captures.
`laws/index.py` compares its laws, decree laws and legislative decrees with the
archive. A law has a text when an archived norm, or its row in the inventory,
names it, so a consolidated text covers the law it orders. Laws and decree laws
share one numbering. Legislative decrees have their own.

[`catalog/index-discards.csv`](../catalog/index-discards.csv) names the entries
that were read and are not archived, each with its reason. An entry is
`repealed`, or `wrong-link` when SPIJ links it to another document. The rest of
the laws without a text are `act-only`, when the archive has them only as an act
that changed another law, or `absent`.

## Git history

`python -m laws export-history DIRECTORY` writes the Constitution as a new Git
repository, one file per unit. It refuses a directory with files in it and any
path inside this repository. It never touches a branch here.

Acts that take effect on the same day share a commit only when they change the
same unit. The commit date is the day of commencement in Lima. The message
carries the evidence:

| Trailer        | Content                             |
| -------------- | ----------------------------------- |
| `Act`          | The act in `catalog/acts/`          |
| `Publication`  | Its publication date                |
| `Source`       | The official publication            |
| `Start`        | The day the text took effect        |
| `Start-source` | The source of a deferred date       |
| `Bill`         | The bill and its Congress           |
| `Vote`         | Each vote with its stage and result |
| `Roll-call`    | The list of names and its source    |
| `Referendum`   | The date, the count and the source  |
| `Evidence`     | The source lines of the change      |
| `Capture`      | The source with its SHA-256 hash    |

The author, the dates and the content come from the archive, so two exports of
the same archive have the same hashes.

## Printed editions and compilations

The files in [`editions/`](../editions/) are transcriptions of the editions that
Congress published. `--edition` reads one of them and `--date` reads the dated
text. The May 2026 edition also prints earlier wordings in its notes, so a
comparison between editions shows changes in the notes too.

The [compilations](../editions/original) are plain text copies of editions of El
Peruano, with their cut-off date. On pages with several columns the extraction
can change the reading order.

```sh
python -m laws compilation pe-codigo-civil-dl-295 --search propiedad
```
