# Contributing

Thank you for looking. Homonymos is small on purpose: every rule can be read in a few
lines and explained in a sentence, and the Python and R versions must give the same
answers. Changes are welcome on those terms.

## Reporting a problem

Open an issue with the smallest table that shows it (a few rows of CSV), the command
you ran, and what you expected. If the data cannot be shared, invent rows with the same
shape.

## Changing the method

A change to how names are keyed, to the evidence or its points, or to the bands is a
change to the method. Please open an issue first and say what problem it solves, on
what material. It must then be made in both `src/homonymos/` and `r/homonymos/`, with
tests in both, and `tests/crosscheck/crosscheck.py` must still report no differences.
State its effect on `benchmarks/pir/` in the pull request.

## Before a pull request

```sh
uv venv && uv pip install -e . --group dev
ruff check . && ruff format --check . && mypy
pytest --cov
python tools/build_skill.py            # copies the package into the skill
R CMD INSTALL r/homonymos && python tests/crosscheck/crosscheck.py
```

New behaviour comes with its test, written first. Record user-facing changes under
*Unreleased* in `CHANGELOG.md`.

## Releasing (maintainers)

1. Set the version in `src/homonymos/__init__.py`, `r/homonymos/DESCRIPTION`,
   `skills/homonymos/SKILL.md` (metadata) and `CITATION.cff`, and date the section in
   `CHANGELOG.md`.
2. Commit, tag `vX.Y.Z`, push the tag. The release workflow checks that the versions
   agree, publishes to PyPI and creates the GitHub release; Zenodo then mints the DOI.
