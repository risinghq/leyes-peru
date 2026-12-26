# Leyes del Perú

A versioned archive of Peruvian legislation. You can read a law as it stood on
any day, compare two dates, and follow each change to the law, the bill, the
votes and the official source behind it.

```sh
git clone https://github.com/risinghq/leyes-peru.git
cd leyes-peru
python -m leyes ver 90 --fecha 2026-04-11
```

The archive needs Python 3.12 and no other package.

## Coverage

The 1993 Constitution is verified from its first day in force. It includes the
36 reforms that Congress indexes, the bills behind them and their votes.

Ten codes and the TUO of Ley 27444 are verified: their current text was compared
with an official edition, and each difference has a recorded reason. A query
says when no source gives the date of a change. For the Criminal Procedure Code
and the code on the criminal responsibility of adolescents, it also says whether
the code already applied in a judicial district.

Every law of Congress that changed these texts since 2001 leads to its bill.
Most votes on the laws that changed the Civil, Penal and Criminal Procedure
Codes and the TUO since then have the vote of each member. The votes on the
other seven codes are still to be read.

```sh
python -m leyes cobertura
```

This command measures the archive by law, period and chamber, with the
denominator of each figure. The [delivery plan](docs/plan.md) lists what is
missing.

## Queries

| Question                                     | Command                                                     |
| -------------------------------------------- | ----------------------------------------------------------- |
| What did an article say on a date?           | `python -m leyes ver 21 --fecha 2021-11-26`                 |
| What changed between two dates?              | `python -m leyes diferencia 89 2024-12-11 2024-12-12`       |
| Which laws changed an article?               | `python -m leyes historial 206`                             |
| Which articles contain a phrase?             | `python -m leyes buscar "Senado" --fecha 2026-04-12`        |
| What did a code say on a date?               | `python -m leyes ver 108-B --norma pe-codigo-penal-dl-635`  |
| What are the bill and the votes of a reform? | `python -m leyes reforma ley-31988`                         |
| How did each member vote?                    | `python -m leyes votacion 32189-2024-11-20`                 |
| How did one member vote?                     | `python -m leyes votaciones --congresista "Limachi Quispe"` |
| Which constitutional reforms failed?         | `python -m leyes proyecto`                                  |
| Which bills were archived?                   | `python -m leyes proyectos --disposicion archivado`         |
| Where do the sources disagree?               | `python -m leyes discrepancias`                             |
| What does a printed edition say?             | `python -m leyes ver 1 --edicion 2026-05`                   |
| How do two printed editions differ?          | `python -m leyes comparar 102-A 2023-12-31 2026-05`         |

The printed editions are the [December 2023](ediciones/2023-12-31.md) and the
[May 2026](ediciones/2026-05.md) editions of the Constitution.

## Git history of the Constitution

```sh
python -m leyes historia ../constitucion
git -C ../constitucion blame constitucion/articulos/89.md
```

The first command writes a separate repository with one commit for each group of
laws that took effect together. Each commit names the law, its publication, the
bill, the votes and the lines of the official text. The same archive always
gives the same commit hashes.

The [manual](docs/readme.md) explains how the archive works and how to add to
it.
