# Homonymos on the Prosopographia Imperii Romani

Run on 30 December 2026 with `run_pir.py`, against the PIR export of 7 May 2021 in
[telota/PIR](https://github.com/telota/PIR) (commit `8bb4dab`, data/pir_export_2021-05-07.csv).
The data are not redistributed here because their licence is not stated.

## Why the PIR

The PIR is a prosopography of the Roman imperial elite whose editors have already
decided who is who: each entry is one person. So every pair of entries is, in their
judgement, two people, and where they doubt it they say so in the notes (*idem est
ac*, *fortasse idem*, *vix idem*). That gives a test against expert judgement rather
than against a set we made ourselves. It is also the hardest Roman test there is: what
the editors left undecided are exactly the cases names do not settle.

## What went in

10,975 entries, of which 10,818 have a readable name. The export is thin on the
evidence Homonymos uses: 4 entries give a filiation, 89 an origin, 1,104 a consular
year. Rank (senator, equestrian ...) was used as the role. Version 0.2 is given the
names as the PIR writes them (praenomen, filiation and tribe included); version 0.1,
which could not read them, is given them with these removed.

## Results

| Measure | 0.1.0 | 0.2.0 |
| --- | --- | --- |
| Pairs proposed to a reviewer (of 58.5 million pairs of entries) | 8,341 | 8,903 |
| **Over-merging**: pairs called *likely* that the editors keep apart | **0** | **0** |
| **Recall**: the editors' identifications (*idem*, *fortasse idem*) proposed | 8 of 182 | 14 of 182 |
| Identifications the editors reject (*vix idem*) proposed | 1 of 31 | 4 of 31 |

Why the other 168 identifications are not proposed by 0.2:

| Cause | Pairs | Example |
| --- | --- | --- |
| The names share no part at all; the identification rests on career or other evidence | 96 | Aelius Bassus / Aradius Rufinus Optatus Aelianus |
| One shares a single name with the other and little else is known (+1 for the name, +1 for the same rank) | 48 | Paternus / C. Ovinius Paternus |
| The names share some parts but have different nomina | 14 | Asinius Rufus / Pomponius Rufus |
| Scored, but other evidence pulled them below the threshold | 10 | C. Petronius / P. Petronius Turpilianus (different praenomina) |

## Wider nets

A single shared cognomen is weak evidence among 10,000 senators and knights, and the
default threshold keeps such pairs from the reviewer. The threshold can be lowered, at
a cost that the PIR measures:

| `--min-score` | Pairs to review | Editors' identifications among them |
| --- | --- | --- |
| 4 (default) | 8,903 | 14 |
| 3 | 11,052 | 19 |
| 2 | 48,725 | 49 |

Raising the points for a single shared name to +3 instead would give 45 of 182 for
38,529 pairs: about one more identification per thousand more pairs. The default stays
at +1.

## What this shows

1. **Homonymos does not over-merge.** No *likely* claim the editors would reject, in
   either version. *Likely* needs the same father's name, which the PIR almost never
   gives, so the safeguard holds without being much exercised here.
2. **Reading Roman names helps where names can help.** From 8 to 14 identifications,
   for 7% more pairs. On attestations of the ordinary kind (a man under his full name,
   his long name and in Greek) the effect is far larger: on the Roman test set, 0.1
   found 1 of 9 true pairs and 0.2 finds all 9 (`tests/data/roman.csv`).
3. **Most of what the PIR's editors leave open cannot be settled from names.** About
   half rest on careers, offices and dates, which is the editors' own work and the
   reason Homonymos leaves every decision to a person.

## Found along the way

The export has seven references used for two entries each (PIR E 0133, PIR P 0392,
PIR S 0060 and four more). Read as a table, Homonymos refuses such a file and names
both rows, rather than guessing which entry an id means; the benchmark builds its
records in memory and keeps both. Finding the candidate pairs among 10,818 persons
takes about 4 seconds.

## Limits of this benchmark

The editors' identifications were found automatically, by reading the word *idem* and
the entry referred to after it. Some are not identifications at all (a note can say
*idem* of something else), so the recall figures are approximate, but the same for
both versions. The conversion of PIR names (markup and remarks removed, expansions such
as *Aur(elius)* kept, the *plenius* or *rectius* form preferred) is in `run_pir.py` and
can be checked line by line; `--as-0.1` gives the conversion 0.1 needed.
