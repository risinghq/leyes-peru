# Decide a difference with the official text

`review/<law>-comparison.tsv` lists each difference. A row marked `undecided`
has no reason yet. Find the publication of the act that last changed the text,
and read it:

- **The archive is wrong and the publication proves it.** Correct it. A fault in
  the SPIJ capture goes in `corrections.json`. A change that the reader applied
  wrongly gets a decision or a fix in the reader. The row then disappears.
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
