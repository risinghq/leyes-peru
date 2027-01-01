# The record of a law

`catalog/laws/<law>/record.json` says what the law is and where its text starts
and ends. This is the record of a law that no act has amended:

```json
{
  "title": "Ley del Control del Consumo de Productos de Tabaco, Nicotina o Sucedáneos de Ambos",
  "state": "verified",
  "start": "2024-11-13",
  "comparison": {
    "source": "congreso-ley-32159",
    "date": "2024-11-13"
  },
  "articles": 17,
  "captures": [
    {
      "id": "H1388988",
      "first_line": "TÍTULO PRELIMINAR",
      "occurrence": 1,
      "end_line": "Comuníquese a la señora Presidenta de la República para su"
    }
  ]
}
```

`tools/register_law.py` writes it, as in [Add a law](add-a-law.md).

## Common keys

| Key                       | Use                                                                          |
| ------------------------- | ---------------------------------------------------------------------------- |
| `title`, `state`, `start` | The title of the law, its state and its first day in force                   |
| `articles`                | The number of articles that the official text has                            |
| `captures`                | The captures to read. Each part goes from `first_line` up to `end_line`      |
| `comparison`              | The official text it is compared with                                        |
| `inventory_row`           | Its row in `catalog/inventory.csv`                                           |
| `own_starts`              | The units that start on another day, with the clause and its source          |
| `notice`                  | What a reader of any article must know. It is in Spanish                     |
| `end`                     | The day the text stops, the act that ends it and the source                  |
| `cutoff`                  | The last day the source covers. Queries after it say so                      |
| `base_act`                | The act that gives the first text, when the key of the law does not name it  |
| `sections`                | The heading lines of a law divided by titles that carry no number or ordinal |

`comparison` names the official text in one of three ways: `source`, the
publication of a law that no act has amended; `publications`, a list of files in
`sources/` for an amended law; or `compilation`, an edition in
`editions/original/`. With the first and the last, `date` is the day on which
the two texts are compared. `running_heads` holds the expressions that remove
what an edition prints around the law.

## Keys for unusual captures

Add one of these only when the capture needs it:

- `is_edition: true`: the law enters the archive as a consolidated edition, so
  its first text already holds articles that an earlier act added. The check
  then accepts an article with a letter that no act in the archive adds.
- `footnotes: true`: the capture prints its amendments as numbered notes at the
  end of the text.
- `additions`: the capture prints an added heading and leaves its annotation
  somewhere else. The key gives the line of the heading, the line of the
  annotation and the act.
- `origins: true`: a consolidated text prints under each article the old
  provision it comes from, as in "(Art. 20, inc. a), Dec. Leg. Nº 708)" or
  "(Texto según el artículo 20 del Decreto Legislativo Nº 861)". The reader
  drops those lines and keeps the mark of an amendment that follows one.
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

## Annexes and single articles

After the closing formula, look for annexes that `end_line` cut off or that the
reader joined to the last disposition. Archive an annex when it is text. Leave
out blank forms and tables that the capture broke, and say so in `notice`.

The unit of an "Artículo adicional" is `adicional`, and `articles` leaves it
out. The unit of an "Artículo único" is `unico`. A law whose only article is
that one has `articles: 0`. When a later act prints that text as article 1 to
add more articles, `unico` ends on that day and `1` starts.
