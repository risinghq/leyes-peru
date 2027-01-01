# Write a change that the capture lacks

Some changes reach the archive without their text in the capture: a consolidated
text that only announces them, an act later than the capture, or a table that
SPIJ gives as a link. The text then comes from the publication of the act.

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
