# What the archive holds

Which laws are in the archive, which stay out, and where a text comes from when
SPIJ does not have it.

## The list of El Peruano

`python -m laws coverage` measures the archive against the list of El Peruano in
[`catalog/inventory.csv`](../../catalog/inventory.csv), with 157 rows. One row,
the reader's guide, is not a law and stays out of the count. The archive holds
the other 156.

## The subject index of SPIJ

The list does not contain every law in force. It was compared with the subject
index of SPIJ, which [`catalog/spij-index.csv`](../../catalog/spij-index.csv)
keeps. `python -m laws index` prints the state of each one, and `--state absent`
prints those the archive lacks. `--state act-only` prints those it has only as
an act that changed another law, without their own text. None is left in that
state.

The absent entries all appear under territorial demarcation. The title of each
one was read, and those without a title were opened. Each one concerns a single
place: it creates, annexes, renames or redraws its districts or provinces, so it
stays out. Three general rules were under that subject and are archived: Leyes
27795, 28920 and 29533. The index does not say which ones were repealed, so the
page of each was read:
[`catalog/index-discards.csv`](../../catalog/index-discards.csv) keeps those
that are, with the act that repealed them. A law repealed with exceptions is
there too, with a note. The Código de Comercio is in the index without a number,
so these counts leave it out.

These laws of the index stay out because they are repealed or wrongly linked:

| Law         | Reason                                                                                                                                |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Ley 28237   | Ley 31307 repealed it, published on July 23, 2021                                                                                     |
| Ley 9024    | D. Leg. 957 repealed it district by district. Old cases may still use it                                                              |
| D. Leg. 638 | The same rule as Ley 9024                                                                                                             |
| Ley 29426   | Ley 32114 repealed it, published on September 3, 2024, from 90 days later                                                             |
| Ley 28411   | D. Leg. 1440 repealed it from January 1, 2019, except final provisions 4, 7, 8, 10, 12 and 13 and transitory ones 2, 3, 4, 6, 7 and 9 |
| Ley 28677   | D. Leg. 1400 repealed it from March 3, 2025                                                                                           |
| Ley 26182   | The index links it to a list. It only restores article 11 of D. Leg. 688, which the archive applies                                   |
| Ley 26891   | Leyes 27082 and 29477 repealed it. The index prints it as Ley 26821 (H661021). The real Ley 26821 is H775246, and it is archived      |

The index has a second wrong number: H921099 is Ley 28778, not Ley 28779.

## Laws taken from another source

The archive took four laws from El Peruano, because SPIJ gives no open text of
them. It shows Leyes 28126 and 28175 only to its subscribers and links Leyes
28110 and 28920 to other documents. For these the comparison with the
publication only proves that the reader kept every word, since both sides are
the same text. The scan that Congress keeps was the second reading of the first
two.

It took 12 more from the scans of Congress, because SPIJ shows only an image of
them: Leyes 4428, 10395, 12633, 13770, 14084, 14104, 15641, 16447, 16699, 16700
and 26171, and D. L. 10959. The scans are under
`leyes.congreso.gob.pe/Documentos/Leyes/`, with five digits in the name, such as
`04428.pdf`. Each text was typed from the page image and compared word by word
with an OCR reading. Misprints stay as printed. The heading of the SPIJ page
gives the day of publication and the repeal, even when the text is an image. No
day was found for Ley 4428, so its start is counted from its promulgation. Ley
6278 and D. L. 17105 also show only an image, and they are repealed.

- **Norms that SPIJ does not return.** Their text comes from El Peruano's own
  page. Later acts are applied from their publications, since no annotation
  announces them.
- **Ley 27669.** Its fe de erratas was not found.
- **Corrections of 1998.** The booklet shows that SPIJ miscopied Leyes 26983,
  26997, 27005 and 27040. In article 13 of Ley 26983 the word is "supresión",
  not "suspensión". Article 13.2 of Ley 27005 denies both "compensación" and
  "devolución".
- **Scans.** Many publications are scans. A program read them, and every passage
  that differed from the archive was then read on the image. A mistake that the
  program and SPIJ share would not show.

## Laws out of force

Leyes 29477, 29563, 29629 and 29744 took 13,950 norms out of the legal order. No
archived law is in their lists. The gazette prints the numbers in columns, and
the archive writes them in that order, separated by commas. Every number was
compared with the gazette. SPIJ has 23 wrong ones, most of them a neighbor
printed twice, and each correction names both numbers.

Ley 24710, on extradition, stays in the archive with a notice. Book Seven of the
Código Procesal Penal rules the same matter since February 1, 2006, but D. Leg.
957 repeals only what opposes it and does not name the law.

- **Laws without a repeal.** Some laws approve a treaty or ruled for a limited
  time. No act repeals them, so the archive keeps them.

A letter of a ministry that calls a law tacitly repealed is an opinion. The
archive keeps the law in force, and `notice` cites the letter. For a decree law
that approves a treaty, the archive has the decree and not the treaty.

## Consolidated texts in place of the decrees they order

The archive holds the consolidated text that courts and ministries cite, not the
decree it orders.

| Consolidated text                       | Orders      | Compared with                                                            |
| --------------------------------------- | ----------- | ------------------------------------------------------------------------ |
| Telecommunications, D. S. 013-93-TCC    | D. Leg. 702 | A copy typed for Congress                                                |
| Mining, D. S. 014-92-EM                 | D. Leg. 109 | Two editions of the ministry and the decrees of 1981 and 1991 it gathers |
| Sales and excise taxes, D. S. 055-99-EF | D. Leg. 821 | The gazette of April 15, 1999, and the text that SUNAT publishes         |
| Securities market, D. S. 020-2023-EF    | D. Leg. 861 | The gazette of February 10, 2023                                         |

- **Old numbers.** Some laws cite the decree and not the consolidated text. Ley
  32387, for one, changes D. Leg. 821.
