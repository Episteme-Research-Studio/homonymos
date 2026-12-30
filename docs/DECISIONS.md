# Decision log

Decisions that shape the method and the code. Format: decision, reasons, revisit trigger.
Numbering is kept stable.

## ADR-001: Persons are built from decisions, never from scores
A score proposes; only a logged `same` decision joins two records. Homonymy is common, and
an identification is a scholarly judgement that must have an author and a reason. Never
revisit.

## ADR-002: A short fixed list of evidence, each with a sentence
Every point can be explained in words and checked by hand; the reasons line is part of the
output. A learned or probabilistic model would score better on some data and explain
nothing. Revisit only as an optional, clearly separate mode.

## ADR-003: *Likely* needs the same name and the same father's name
Two pieces of evidence that homonymy cannot fake on its own. A filiation does not count, as
it gives only the father's praenomen. Revisit if a corpus shows a safe alternative.

## ADR-004: Python and R give identical results
Many historians and archaeologists work in R. The two are checked against each other on
every change, so a result does not depend on the language. Jaro–Winkler is rounded to six
places to make floating point agree.

## ADR-005: No run-time dependencies in Python; only `stringi` in R
The tool must install anywhere, including air-gapped archives and a bundled agent skill.

## ADR-006: Python 3.10 and later
3.9 reached end of life in October 2025 and current type checkers no longer support it.

## ADR-007: Errors in data stop the run and name the row
A silently dropped year changes a score. `InputError` messages name file, row and column.

## ADR-008: Roman names are read into their parts (0.2)
Praenomen, filiation, freedman's mark and tribe are read off the name; the name proper is
compared part by part. On the Roman test set this took recall from 1 to 9 of 9 true pairs.

## ADR-009: A single shared name part scores +1, not more (0.2)
Measured on the PIR: +3 would find 31 more of the editors' identifications but multiply the
reviewer's list by 4.3 (about one find per thousand extra pairs). `--min-score 2` offers the
wide net to those who want it. Revisit with a corpus where single names are rarer.

## ADR-010: Names sharing only some parts are not scored (0.2)
*Asinius Rufus* and *Pomponius Rufus* have different nomina, so different families, unless
the reviewer knows of an adoption, which no name shows. Revisit if adoption data is added.
