# Resolve a review entry

Read the entry in `review/<law>.tsv` and find the amending law. Only an entry in
the state `to-review` needs a decision. These are the outcomes:

- **The annotation needs a decision.** Add a decision to `decisions.json` in the
  folder of the law, as in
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

  When an article carries the same annotation twice, write one decision for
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
