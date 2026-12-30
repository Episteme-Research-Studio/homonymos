# Homonymos 0.1.0 on the Prosopographia Imperii Romani

Run on 30 December 2026 with `run_pir.py`, against the PIR export of 7 May 2021 in
[telota/PIR](https://github.com/telota/PIR) (commit `8bb4dab`, data/pir_export_2021-05-07.csv).
The data are not redistributed here because their licence is not stated.

## Why the PIR

The PIR is a prosopography of the Roman imperial elite whose editors have already
decided who is who: each entry is one person. So every pair of entries is, in their
judgement, two people, and where they doubt it they say so in the notes (*idem est
ac*, *fortasse idem*, *vix idem*). That gives a test against expert judgement rather
than against a set we made ourselves.

## What went in

10,975 entries, of which 10,819 have a readable name. The export is thin on the
evidence Homonymos uses: 6 entries give a father's praenomen, 89 an origin, 1,104 a
consular year. Rank (senator, equestrian ...) was used as the role.

## Results

| Measure | Result |
| --- | --- |
| Pairs proposed to a reviewer | 8,146 (0 likely, 8,146 possible), out of 58.5 million pairs of entries |
| **Over-merging**: pairs called *likely* that the editors keep apart | **0** |
| **Recall**: the editors' own identifications (*idem*, *fortasse idem*) proposed | 7 of 182 (4%) |
| Identifications the editors reject (*vix idem*) proposed | 1 of 32 |

Why the other 175 identifications were not proposed:

| Cause | Pairs | Example |
| --- | --- | --- |
| The names share no part at all; the identification rests on career or other evidence | 91 | Aelius Bassus / Aradius Rufinus Optatus Aelianus |
| The names share a part, but differ in their first letters, so they are never compared | 53 | Claudius Sollemnius Pacatianus / Pacatianus |
| Compared, but one name is a longer form of the other, so they are neither the same nor similar | 27 | Baebius Hispanus / Baebius Hispanus Pompeius Marcellus Antonius Silo Paulinus |
| Compared and scored, but below the *possible* threshold | 4 | Caecilius Celer / Caecilius Celer Rectus |

## What this shows

1. **Homonymos does not over-merge.** It made no *likely* claim the editors would
   reject. That is partly by design: *likely* needs the same father's name, which the
   PIR export almost never gives. The safeguard holds; it is not exercised much here.
2. **On Roman polyonymous names, version 0.1.0 is the wrong tool.** It compares a name
   as one string. It was built for attestations of the Greek kind, a single name with
   a patronym, where that works. A Roman senator known by a short form and a long form
   of his name (80 of the missed pairs) needs a rule that compares the *parts* of
   names. That is a change to the method and is planned for a later version, to be
   measured on this same benchmark.
3. **About half of the editors' identifications can never be found from names.** They
   rest on careers, offices and dates, which is the editors' own work and the reason
   Homonymos leaves every decision to a person.
4. **With names alone, the reviewer's list is long.** 8,146 possible pairs among people
   the editors keep apart: in the PIR, a shared name without other evidence is common
   and means little. Homonymos says so by never calling such pairs more than
   *possible*.

## Found along the way

The export has seven references used for two entries each (PIR E 0133, PIR P 0392,
PIR S 0060 and four more). Read as a table, Homonymos refuses such a file and names
both rows, rather than guessing which entry an id means; the benchmark builds its
records in memory and keeps both. Finding the 8,146 candidate pairs among 10,819
persons took 3.5 seconds.

## Limits of this benchmark

The editors' identifications were found automatically, by reading the word *idem*
and the entry referred to after it. Some of the 182 are not identifications at all
(a note can say *idem* of something else), so the recall figure is approximate.
The conversion of PIR names (praenomina, filiation and editorial signs removed, the
*plenius* or *rectius* form preferred) is in `run_pir.py` and can be checked line by
line.
