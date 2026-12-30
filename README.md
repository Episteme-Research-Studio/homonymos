# Homonymos

**Are these attestations the same person?**

Dionysios son of Hermias appears in four inscriptions from Rhodes. A miller is
entered in three parish registers under three spellings. Prosopographers,
archivists and genealogists decide every day whether such records are one person
or several, and the decisions usually vanish into a spreadsheet.

Homonymos proposes the pairs worth deciding, gives a stated reason for every
point of every score, keeps a log of what the reviewer decided and why, and
builds persons from those decisions alone, reporting any that contradict each
other. Greek and Latin spellings of one name are brought together
(Διονύσιος, Dionysios, Dionysius).

It comes in four forms that give the same answers:

| Form | For | Start with |
| --- | --- | --- |
| Python package and command line | any pipeline; CSV in, CSV out | `pip install homonymos` |
| OpenRefine reconciliation service | teams that clean tables in OpenRefine | `homonymos serve persons.csv` |
| R package | archaeologists and historians who work in R | `hm_candidates(hm_read("file.csv"))` |
| Claude skill | researchers who work with Claude | `skill/homonymos.skill` |

## The method

Each pair of records whose names share a block (the first three letters of the
name's key) is scored with a short, fixed list of evidence:

| Evidence | Points |
| --- | --- |
| same name, as written / in two spellings / merely similar | +4 / +3 / +1 |
| same father's name / similar / different | +4 / +1 / −6 |
| same place / different place | +2 / −1 |
| dates overlap / within a generation (30 years) / up to a lifetime (80) / beyond | +2 / 0 / −4 / −8 |
| same role | +1 |
| both in the same source | −6 |

A pair scoring 8 or more is **likely**, but only if the name and the father's
name both agree; without them it is at most **possible** (4 to 7). Homonymy is
common in the ancient world and in any village, and a name with a place and a
date is not enough. Two entries in one text are usually two people.

Every candidate comes with its reasons in words, for example:

```
a01,a02,13,likely,+4 same name (Dionysios); +4 same father's name (Hermias); +2 same place (Rhodes); +2 dates overlap; +1 same role (priest)
```

The scores propose; a person decides. Persons are built from recorded
decisions only (`same` joins two records; the last decision on a pair counts).
If a chain of `same` decisions joins two records that someone marked
`different`, the conflict is reported, never silently resolved.

## Python

```sh
pip install homonymos            # or: pip install .   from this folder
homonymos candidates attestations.csv -o candidates.csv
homonymos review attestations.csv candidates.csv decisions.csv --by DH
homonymos resolve attestations.csv decisions.csv -o persons.csv
```

The input is a CSV with any of the columns `id, name, patronym, place,
date_from, date_to, role, source` (years as integers, BC negative). Other column
names are mapped with `--columns '{"patronym": "father", "date_from": "year"}'`.
Use `--rules plain` for modern names, where Latin endings must not be merged.

## OpenRefine

1. Run `homonymos serve persons.csv` (a table of known persons or attestations
   to reconcile against). It listens on `http://127.0.0.1:8000/reconcile`, on
   this machine only.
2. In OpenRefine, on the name column: *Reconcile → Start reconciling → Add
   standard service*, and paste that address.
3. Send the father's name, place and years as properties (`patronym`, `place`,
   `date_from`, `date_to`, `role`, `source`). Each candidate's description gives
   its band and reasons; OpenRefine matches automatically only a single likely
   candidate.

## R

```r
# install.packages("stringi")   then, from this folder:
# R CMD INSTALL r/homonymos
library(homonymos)
recs <- hm_read("attestations.csv", columns = list(patronym = "father"))
cands <- hm_candidates(recs)
persons <- hm_resolve(recs, read.csv("decisions.csv", colClasses = "character"))
```

The R package follows the Python core rule for rule. `tests/crosscheck/run.sh`
runs both on the same tables and fails on any difference.

## Claude skill

`skill/homonymos.skill` packages the method as instructions for Claude, with the
Python package inside. Claude maps the columns, proposes pairs, takes the
person's decisions into the log one by one, builds persons and reports conflicts.
It never merges records on its own judgement.

## What it has been tested on, and what that does not establish

- **A constructed test set of 32 attestations** (`tests/data/attestations.csv`),
  invented for the purpose, with the right answers known: 19 persons, 18 true
  pairs, and the usual traps (Greek and Latin spellings, a different father, a
  namesake fifty years later, near-namesakes, two men of one name in one list).
  All 18 true pairs are proposed for review; 11 of the 13 pairs marked likely are
  true. The other two are built in on purpose: two men called Aristeides son of
  Philon, in one list, whom no evidence in the table can tell apart; the
  same-source rule keeps them apart from each other, and the conflict check
  catches a reviewer who joins both to a third record.
- **Python and R agree exactly** on the test set and on a synthetic table of
  2,000 attestations (123,802 scored pairs, every score, band and reason, and the
  persons and 340 conflicts built from 3,000 random decisions).
- **Scale:** 30,000 attestations with about 5,700 distinct names take about seven
  seconds in Python on one laptop core. The time grows with the size of the
  blocks, so tables dominated by a few very common names are slower.
- **The OpenRefine service** is tested against the requests OpenRefine sends
  (form-encoded and JSONP), not yet inside a running OpenRefine.

It has **not** been tested on a published prosopography, and its weights are a
stated starting point, not values fitted to data. It knows nothing of name
frequency (a rare name agreeing counts as much as a common one), of kinship
other than the father's name, or of spellings that differ in their first three
letters. Decisions remain the reviewer's.

## Licence and citation

MIT. Episteme Research Studio, s.r.o. Cite as: Hakszer, D. 2026. *Homonymos:
are these attestations the same person?* Version 0.1.0. Episteme Research Studio.
