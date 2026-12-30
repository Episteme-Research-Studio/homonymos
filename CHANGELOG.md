# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/). Python, R and the agent skill share one
version number.

## [Unreleased]

## [0.1.0] - 2026-12-31

First public release.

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

[Unreleased]: https://github.com/Episteme-Research-Studio/homonymos/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Episteme-Research-Studio/homonymos/releases/tag/v0.1.0
