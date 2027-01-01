# Bills and votes

Which registers of bills exist, and which bills, counts and names no source
gives. `python -m laws coverage` prints the figures, and
`python -m laws bill-file ley-<number>` the facts and doubts of one law.

## Registers of bills

The eight periods since 1995 are complete, with 57,049 bills, and keep rejected,
archived and withdrawn bills. The periods 1980-1985, 1985-1990 and 1990-1992
have the 10,742 rows of the six indexes that the Archive of Congress publishes.
An index gives the number, date, author and subject of a bill, and not its
outcome. In 126 rows the printed date is missing, does not exist or falls
outside the period.

An index lists only the files the Archive keeps. These numbers are missing, up
to the last number of each chamber:

| Period    | Senate | Deputies |
| --------- | ------ | -------- |
| 1980-1985 | 1,459  | 480      |
| 1985-1990 | 1,624  | 656      |
| 1990-1992 | 280    | 191      |

The file of the Deputies for 1980-1985 has 170 pages, and each says "of 340".
Its name ends in `-1`, but the Archive links no second part.

The period 1992-1995 is open: the historical archive has no view of it and no
index was found. For 1993 to 1995 the Diario names the bill in each debate.

The six indexes:
[Senate, 1980-1985](https://www3.congreso.gob.pe/Docs/Archivo/files/proyectos_ley-senado_republica_1980-1985.pdf),
[Chamber of Deputies, 1980-1985](https://www3.congreso.gob.pe/Docs/Archivo/files/diputados-1980-1985-1.pdf),
[Senate, 1985-1990](https://www3.congreso.gob.pe/Docs/Archivo/files/proyectos_ley_senado_1985-1990.pdf),
[Chamber of Deputies, 1985-1990](https://www3.congreso.gob.pe/Docs/Archivo/files/c%C3%A1mara_de_diputados_1985-1990.pdf),
[Senate, 1990-1992](https://www3.congreso.gob.pe/Docs/Archivo/files/senado_90-92.pdf),
[Chamber of Deputies, 1990-1992](https://www3.congreso.gob.pe/Docs/Archivo/files/copia_de_diputados_90-92.pdf).

## Laws without a known bill

- **The Civil and Penal Codes and Ley 27444.** Eight laws have a recorded gap.
  For 25291, 25372, 25399 and 25404, the printed indexes of the Archive of
  Congress do not name the bill that became the law. For 26205, 26222 and 26223,
  the online Diario has no working session between June 1993 and January 1994.
  For 26447, the morning session of April 18, 1995 is missing. No online source
  found so far closes them. The next place to ask is the Archive of Congress.
- **Organic laws.** Three laws have a recorded gap: 23506, 25037 and 26270.
  `gap` in the catalog names the sources that were searched.
- **Ley 25224.** It has a recorded gap. The Senate index lists bill 3028 on the
  same article, but does not say that it became the law.
- **Ley 25002.** It has no confirmed bill. Its record lists three that may
  match.
- **Laws that amend the texts taken from the index of SPIJ.** Nine have a
  recorded gap: 6190, 6500, 7566, 13253, 16123, 16587, 23327, 25008 and 25411.
  The record of the Permanent Commission gives only the total for 27887, 28322,
  28329 and 28337.

## Votes without a count

- **Before 2007.** The Diario prints no count for the approvals whose `detail`
  says so. They stay without `tally`.
- **Organic laws.** For seven laws of 1995 to 1998 the record of the session
  prints no count, and `detail` says so: 26535, 26567, 26624, 26636, 26640,
  26819 and 26966.
- **Votes on Ley 27693 and Ley 31143.** Congress publishes only the attendance
  of the first vote on Ley 27693, of March 6, 2002. The address of the two votes
  on Ley 31143, of December 30, 2020, gives no sheet. The archive has no tally
  for these three.

## Votes without names, or read by eye

- **Ley 31932.** The first vote, 86 to 0, has no list of names: the file of
  Congress repeats the sheet of the second one.
- **Only a total.** The record of the Permanent Committee on Ley 28710, of
  February 2, 2006, and the record of the first vote on Ley 31699 give only the
  total.
- **Virtual sessions of 2020.** Their vote sheets are tables with tick marks,
  which the sheet reader does not parse. The three lists of Ley 31112 were read
  by eye, and each adds up to its printed tally.
- **Marked by hand.** The Permanent Commission marks some votes by hand on a
  printed table. Those lists were read by eye and add up to the totals on the
  sheet.
- **The second vote on Ley 28976.** The transcript says 12 abstentions and the
  sheet says 5. The archive uses the sheet.
- **A tie on the board.** The board of Ley 32434 shows 35 to 35. The law passed
  with the votes stated aloud, which `final_tally` holds.

## Year and suffix of a bill

Take the year and suffix of a bill from the register of its Congress, never from
an act or from the date of the vote. The year is the first one of the
parliamentary year, so a bill of March 2009 is a 2008 bill. Before 2006 the
register prints most numbers without a suffix. The follow-up page of the bill
then gives its proposer, its legislature and its date.
