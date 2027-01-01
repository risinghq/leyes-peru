# Leyes del Perú

A versioned archive of Peruvian legislation. You can read a law as it stood on
any day, compare two dates, and follow each change to the law, the bill, the
votes and the official source behind it.

```sh
git clone https://github.com/risinghq/leyes-peru.git
cd leyes-peru
python -m laws show 90 --date 2026-04-11
```

The archive needs Python 3.12 and no other package.

## Coverage

- The 1993 Constitution from its first day in force, with the 36 reforms that
  Congress indexes, their bills and their votes.
- The codes, the organic laws, and the main laws, decree-laws, legislative
  decrees and regulations. Every law in the national list of El Peruano is here.
- A comparison of each text with a printing: the gazette, an official
  compilation or a copy of Congress. Each difference has a recorded reason. The
  Código de Comercio is compared with a private edition, and `show` says so.
- The bill and the votes of most of the laws of Congress that amended these
  texts, with the vote of each member when a source prints it.
- The registers of bills of Congress from 1980 to 1992 and since 1995.

```sh
python -m laws coverage
python -m laws index --state absent
```

The first command measures the archive by law, period and chamber, with the
denominator of each figure. The second prints the laws in the index of SPIJ that
the archive lacks. [Gaps in the sources](docs/gaps.md) lists what no source
gives.

## Queries

| Question                                     | Command                                                  |
| -------------------------------------------- | -------------------------------------------------------- |
| What did an article say on a date?           | `python -m laws show 21 --date 2021-11-26`               |
| What changed between two dates?              | `python -m laws diff 89 2024-12-11 2024-12-12`           |
| Which laws changed an article?               | `python -m laws history 206`                             |
| Which articles contain a phrase?             | `python -m laws search "Senado" --date 2026-04-12`       |
| What did a code say on a date?               | `python -m laws show 108-B --law pe-codigo-penal-dl-635` |
| What are the bill and the votes of a reform? | `python -m laws reform ley-31988`                        |
| How did each member vote?                    | `python -m laws vote 32189-2024-11-20`                   |
| How did one member vote?                     | `python -m laws votes --legislator "Limachi Quispe"`     |
| Which constitutional reforms failed?         | `python -m laws bill`                                    |
| Which bills were archived?                   | `python -m laws bills --outcome archived`                |
| Where do the sources disagree?               | `python -m laws discrepancies`                           |
| What does a printed edition say?             | `python -m laws show 1 --edition 2026-05`                |
| How do two printed editions differ?          | `python -m laws compare 102-A 2023-12-31 2026-05`        |

The printed editions are the [December 2023](editions/2023-12-31.md) and the
[May 2026](editions/2026-05.md) editions of the Constitution.

## Git history of the Constitution

```sh
python -m laws export-history ../constitucion
git -C ../constitucion blame constitution/articles/89.md
```

The first command writes a separate repository with one commit for each group of
laws that took effect together. Each commit names the law, its publication, the
bill, the votes and the lines of the official text. The same archive always
gives the same commit hashes.

The [manual](docs/readme.md) explains how the archive works and how to add to
it.
