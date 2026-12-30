# Homonymos

Transparent record linkage for prosopography: proposes which attestations of a name may be
one person, with a stated reason for every point, and builds persons from a reviewer's
logged decisions alone. Python package and CLI, OpenRefine reconciliation service, R
package and agent skill, which must give the same answers. Owner: Episteme Research
Studio, s.r.o.

## Read first

- The method in full: `skills/homonymos/references/METHOD.md`
- Architecture: `docs/ARCHITECTURE.md`; decisions: `docs/DECISIONS.md`; testing: `docs/TESTING.md`
- Contributing and releasing: `CONTRIBUTING.md`; benchmark: `benchmarks/pir/RESULTS.md`

## Commands

- Set up: `uv venv && uv pip install -e . --group dev`
- Lint, format, types: `ruff check . && ruff format --check . && mypy`
- Tests: `pytest --cov` (fails below 95% coverage)
- Skill copy in step with `src/`: `python tools/build_skill.py` (write) or `--check`
- R: `R CMD INSTALL r/homonymos`, then `python tests/crosscheck/crosscheck.py` (Python and R must agree)
- R package check: `R CMD build r/homonymos && R CMD check --as-cran homonymos_*.tar.gz`
- Real OpenRefine: `python tests/openrefine/run_openrefine.py --refine <unpacked OpenRefine>`

## Layout

- `src/homonymos/` one module per stage: `names`, `nameparts`, `similarity`, `records`, `settings`,
  `scoring`, `pairs`, `decisions`, `review`, `resolve`, `reconcile`, `cli`
- `r/homonymos/R/` one file per stage, the same rules; roxygen documentation
- `skills/homonymos/` the agent skill; `scripts/homonymos/` is generated from `src/`, never edited
- `tests/unit`, `tests/integration`, `tests/property`, `tests/crosscheck`, `tests/openrefine`
- `benchmarks/pir/` the Prosopographia Imperii Romani benchmark (data not included)

## Conventions

- Python 3.10+, standard library only at run time; R 4.1+, `stringi` only.
- A change to the method (keys, evidence, points, bands, blocking) is made in Python and R
  together, with tests in both, and the crosscheck must report no differences. Record it in
  `docs/DECISIONS.md` and its effect on `benchmarks/pir/` in the changelog.
- Every evidence item carries a sentence that a scholar can read; reasons are part of the output contract.
- Scores never make persons; only logged decisions do. Never add automatic merging.
- Errors in user data raise `InputError` naming the row and column; never skip or guess silently.
- Tests first for new behaviour. Keep `ruff`, strict `mypy` and coverage clean.
