# Delivery plan

The goal is a national archive in which every version of a law leads to an
official source, and every amendment by Congress leads to its bill and its
votes.

This page lists only open work. [Notes on the laws](laws.md) holds what is
settled, with its sources. These commands print the current figures:

```sh
python -m leyes cobertura
python -m leyes check
```

## State

On December 30, 2026 the archive has 425 texts: 355 `verificado` and 70
`en revisión`. Every law in the list of El Peruano is archived and verified.

## 1. Split the catalog

`catalogo/expedientes.json` holds the record of 1,116 acts in one file of 2.5
MB. Each new law makes it longer, and two people who add a law edit the same
file. Each record has its own key, so nothing needs them in one file.

1. Give each act its own file, `catalogo/expedientes/<act>.json`.
2. Do the same with `instrumentos.json`, `actos.json`, `fundacionales.json` and
   `fuentes/indice.json`.
3. Put all that is decided about one law in one folder. Today it is spread over
   `instrumentos`, `contrastes`, `revision`, `suspensiones`, `ultractividad`,
   `correcciones` and the `enmiendas-*` files, under three kinds of key.

Each step closes when the program loads the same records as before and no file
in `revision/` or `normas/` changes.

## 2. Build only what changed

`construir` and `check` read every law each time, on one core. That takes about
a minute with 425 laws, and grows with each one.

1. Calculate the comparison of a law once per run. Today it is done twice.
2. Build the laws in parallel.
3. Skip a law whose sources, decisions and program have not changed. CI keeps
   building all of them.

## 3. Finish the 70 laws in review

El Peruano has no compilation of these laws. Each needs its publication and that
of every act that gave it text. [Adding and updating sources](ingestion.md) has
the steps.

- **Digital publication, an act missing:** Leyes 29230, 29325 and 31145, and D.
  Leg. 1013, 1033, 1049, 1059, 1075 and 1129.
- **Scanned publication:** the others, most of them from before 2007. Each scan
  must be read by a program and then checked on the image.
- **Código de Comercio:** needs the official printing of 1902 and 17 amending
  acts. Five are missing: D. L. 18948 and Leyes 6190, 6500, 13253 and 23327.

Before the next batch, add two things that this work showed are missing:

- A rule that recognises the promulgation formula and the signatures. Today each
  law needs a decision written by hand for them.
- A unit for annexes. It would hold the definitions of D. Leg. 1278, annexes I
  and II of Ley 32392 and the others that the notes list as left out.

Record here each law whose publications cannot be found.

## 4. Correct what the reader gets wrong

- About 1,100 articles store their title as the first paragraph, because SPIJ
  prints a full stop after it. No text is lost.
- The vote files of a constitutional reform do not name a chamber. The first
  reform that passes through both needs that field.
- The tables of infractions and sanctions I, II and III are missing from the
  Código Tributario, and those of infractions from the traffic regulation.
- The last batch found glued words, split formulas and lost full stops in
  verified laws. Search all the texts for the same patterns.

## 5. Grow the archive

The index of SPIJ has 1,890 laws, decree laws and legislative decrees that the
archive lacks. Of these, 858 only create or change a district or a province. The
other 1,032 are the backlog. Do steps 1 and 2 first.

`python -m leyes indice --estado ausente` prints them. The index does not say
which are repealed, so confirm that before you archive one.

## Waiting for a publication

Look for these each month. The archive shows the earlier text until they appear.

| Waits for                                           | Affects                                               |
| --------------------------------------------------- | ----------------------------------------------------- |
| Decree that implements article 6 of D. Leg. 1757    | Criminal Procedure Code, articles 473, 477 and 480    |
| Regulation of Ley 32329                             | Penal Code, articles 271-A and 272-A                  |
| Regulation of Ley 32195                             | Penal Code, articles 296-A and 299                    |
| Decree named by D. Leg. 1533                        | Código Tributario, article 39                         |
| Adaptation of D. S. 015-2003-JUS                    | Código de Ejecución Penal, nine changes               |
| Regulation of Ley 32353                             | The consolidated text of micro and small enterprises  |
| Regulation of Ley 32421                             | Ley 26574, on nationality                             |
| Regulations of D. Leg. 1568 and 1595                | Urban development and the regularization of buildings |
| Amended regulation of D. Leg. 1687                  | Migration                                             |
| Regulation of Ley 32732                             | Public procurement                                    |
| Computer systems of Resolution 00272-2026-SUNARP/SN | Company registry, articles 35, 35-A and 122           |

## Gaps without a known source

Do not search for these again without a new lead. The notes and the catalog name
what was searched.

- Bills of 1992 to 1995: no register was found.
- The bill of 22 amending laws: eight of the first four laws, three of the
  organic laws, nine of the laws that only SPIJ lists, and Leyes 25002
  and 25224.
- The names of four constitutional votes of 1994 and 1995.
- The calendar of districts of Ley 29499, for articles 29-A and 52 of the Penal
  Code.

## Routine work

Run these after each change in the law, and at least once a month:

1. Capture the Constitution and the codes again and ingest the differences.
2. Update the bill registers of 2026 and the national inventory.
3. Link new amending laws to their bills, and add the names of their votes.
4. Run `mise run check`.

[Adding and updating sources](ingestion.md) has the commands.
