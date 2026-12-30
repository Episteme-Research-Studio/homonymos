---
name: homonymos
description: Decide which attestations of a name belong to the same person, in prosopography, epigraphy, papyrology, archives or genealogy, with a stated reason for every match and a log of every decision. Use when someone asks whether names in a table, inscription list, register or catalogue refer to one person or several, asks to find duplicate people, or to build a list of persons from attestations.
---

# Homonymos: are these attestations the same person?

Homonymos proposes which records of a name may belong to one person, scores each
pair with a short list of stated reasons, and leaves the decision to a person.
Persons are built only from recorded decisions, and contradictions are reported.

The package is in this skill's folder (`homonymos/`). Run it with
`PYTHONPATH=<this skill's folder> python3 -m homonymos.cli ...`, or use
`pip install homonymos` where it is installed.

## The rules you follow

1. **Never merge people on your own judgement.** You propose; the person decides.
   You may say which way you lean and why, but the decision recorded in the log is
   theirs, with their name or initials in `by`.
2. **Never change or invent attestations.** Work on a copy of their file. If a
   field must be cleaned (a year written "c. 250 BC"), say what you changed.
3. **Show the reasons, not only the score.** Every pair goes to the person with its
   reasons line, exactly as Homonymos writes it.
4. **Respect the two hard rules of the method.** A pair is "likely" only when the
   name and the father's name both agree; two entries in one source are usually
   two people. Do not argue a pair into "likely" around these rules.
5. **Report conflicts.** If decisions join two records marked "different", say so
   and ask which decision to revisit. Do not resolve it yourself.

## Steps

1. **Look at the table.** Find the columns for the name, the father's name (or
   other qualifier, such as a demotic or surname), place, earliest and latest
   year (integers, BC negative), role and source. Ask about any you cannot map.
   Choose `--rules classical` for Greek and Latin names (the default) and
   `--rules plain` for modern names, where Latin endings must not be merged.
2. **Propose pairs.**
   `python3 -m homonymos.cli candidates FILE --columns '{"patronym": "father"}' -o candidates.csv`
   It prints how many pairs it found, and how many are likely or possible.
3. **Review with the person.** Go through the pairs, likely ones first, a few at
   a time. For each, show both records side by side and the reasons line, and ask:
   same, different, or unsure, and why. Append each answer to `decisions.csv` with
   the columns `a,b,decision,note,by,when`. For a long list, suggest they use
   `python3 -m homonymos.cli review FILE candidates.csv decisions.csv --by INITIALS`
   in a terminal instead, which writes the same log.
4. **Build persons.**
   `python3 -m homonymos.cli resolve FILE decisions.csv -o persons.csv`
   This writes a person identifier for every attestation and `conflicts.csv` if any
   decision contradicts another.
5. **Report.** Give the counts (attestations, persons, conflicts), list the
   conflicts, and hand over `persons.csv`, `decisions.csv` and `candidates.csv`.
   Say plainly that the persons rest on their decisions, which are in the log.

## Settings worth mentioning

- `--lifespan 80`: a date gap above this rules a pair out as one life.
- `--generation 30`: a gap up to this counts neither for nor against.
- Change either only when the person has a reason (a long-lived office holder,
  a region with dates known only by century), and record why in the notes.

## What Homonymos does not do

It does not know family trees, kinship terms other than the father's name, or
the frequency of a name in a region (a common name agreeing counts as much as a
rare one). It compares names within blocks that share the first three letters of
their key, so a pair whose spellings differ at the start (Hekataios, Ekataios)
is not proposed: mention this when the material has such spellings.
