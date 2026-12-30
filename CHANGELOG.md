# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/). Python, R and the agent skill share one
version number.

## [Unreleased]

## [0.2.0] - 2026-12-31

First public release. Roman names. On the Roman test set, 0.2 proposes all 9 true pairs (0.1: 1) and keeps
every trap below the review threshold (0.1 let two through). On the *Prosopographia
Imperii Romani* it proposes 14 of the editors' 182 identifications (0.1: 8) for 7% more
pairs to review, and still makes no *likely* claim the editors would reject.

### Added

- Roman names are read into praenomen (abbreviated or written out, in Latin or Greek),
  filiation, freedman's mark, tribe and name proper, with common nomen abbreviations
  written out (`homonymos.nameparts`, R `hm_name_parts()`).
- New evidence: one name within the other (+3), one name part shared (+1), same or
  different praenomen (+1 / −4), same or different filiation (+1 / −6), freeborn and
  freed (−6).
- Records whose names share a part are compared even when their names begin
  differently, in `candidates` and in the OpenRefine service.
- A Roman test set (`tests/data/roman.csv`, 17 attestations of 10 persons).

### Changed

- Names are compared without praenomen, filiation and tribe; the reasons name the name
  proper ("same name (Iulius Rufus)").
- Latin endings are brought to their Greek forms word by word, so *Iulius Rufus* and
  *Ἰούλιος Ῥοῦφος* share one key. Single-word names key as before.

## [0.1.0] - 2026-12-30

Tagged, not published separately; its features are all in 0.2.0, and the benchmark
compares the two.

### Added

- The method: name keys that join Greek and Latin spellings, blocking, a fixed list of
  scored evidence with a reason for each point, the *likely* / *possible* bands, and
  persons built from logged decisions with conflicts reported.
- Python package and `homonymos` command (`candidates`, `review`, `resolve`, `serve`),
  with no dependencies beyond the standard library.
- OpenRefine reconciliation service (Reconciliation Service API 0.2), tested in
  OpenRefine 3.10.1.
- R package with the same rules, checked against Python on every change.
- Agent skill following the Agent Skills specification, for Claude, Codex, GitHub
  Copilot and Gemini CLI.
- Benchmark against the *Prosopographia Imperii Romani*.

[Unreleased]: https://github.com/Episteme-Research-Studio/homonymos/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/Episteme-Research-Studio/homonymos/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Episteme-Research-Studio/homonymos/releases/tag/v0.1.0
