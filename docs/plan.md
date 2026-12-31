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

On December 31, 2026 the archive has 686 texts: 673 `verificado` and 13
`en revisión`. Every law in the list of El Peruano is archived and verified.

## 1. Finish the thirteen laws in review

Nine are still being compared. For Leyes 26983, 26997, 27005, 27015, 27028 and
27040, of 1998, the scanned booklet has words that were misread, and each
difference is decided on the page. Leyes 29022, 29542 and 30254 need a text from
a day whose booklet is missing: Ley 30228 of July 12, 2014, which amends Ley
29022, and the first text of the other two. The page images of Congress have the
three.

The other four wait for an official printing that was not found open to read.
The emergency decrees were searched in El Peruano, the archive of Congress,
gob.pe and the web. [Adding and updating sources](ingestion.md) has the steps to
verify a law once its publications are at hand.

| Law                               | Waits for                                                           |
| --------------------------------- | ------------------------------------------------------------------- |
| Código de Comercio                | The official printing of 1902. [The notes](laws.md) say where it is |
| Ley 27506, on the canon           | D. U. 001-2002. Only a copy taken from SPIJ was found               |
| Ley 26790, on health insurance    | D. U. 008-2000                                                      |
| Ley 26912, on the Mivivienda fund | D. U. 091-2000, 020-2001, 072-2001 and 008-2002                     |

## 2. Grow the archive

The index of SPIJ has 1,569 laws, decree laws and legislative decrees that the
archive lacks. Of these, 858 only create or change a district or a province. The
other 711 are the backlog. `python -m leyes indice --estado ausente` prints
them.

1. Archive the laws whose capture reads without a mistake, the longest first.
   Leave out a budget or a credit law that has expired.
2. Archive those that need a decision while they are read.
3. Capture again the 16 pages of SPIJ that did not load.
4. Find the right document of the five laws that SPIJ links to another one.
5. Decide the six held out: Leyes 24710, 28864 and 32106, and D. Leg. 931, 1565
   and 1677.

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
| Regulation of organization of the INPE              | D. Leg. 1747, articles 8 to 21                        |
| Decree that approves the transfer to the ONP        | Ley 32123, article 13                                 |
| Decree named by article 132 of D. Leg. 1053         | Customs, articles 132, 140 and 150                    |
| Regulation of organization of the Ceplan            | D. Leg. 1088, articles 6, 7 and 12                    |
| Regulations of D. Leg. 1222                         | Ley 30063, on fishery health                          |
| Calendars of D. Leg. 1322                           | Electronic surveillance, by judicial district         |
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
