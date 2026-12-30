# Homonymos

**Are these attestations the same person?**

Dionysios son of Hermias appears in four inscriptions from Rhodes. A miller is entered
in three parish registers under three spellings. Prosopographers, archivists and
genealogists decide every day whether such records are one person or several, and the
decisions usually vanish into a spreadsheet.

Homonymos proposes the pairs worth deciding, gives a stated reason for every point of
every score, keeps a log of what the reviewer decided and why, and builds persons from
those decisions alone, reporting any that contradict each other. Greek and Latin
spellings of one name are brought together (Διονύσιος, Dionysios, Dionysius).

It comes in four forms that give the same answers:

| Form | For | Start with |
| --- | --- | --- |
| Python package and command line | any pipeline; CSV in, CSV out | `pip install homonymos` |
| OpenRefine reconciliation service | teams that clean tables in OpenRefine | `homonymos serve reference.csv` |
| R package | archaeologists and historians who work in R | `hm_candidates(hm_read("file.csv"))` |
| Agent skill | researchers who work with Claude, ChatGPT/Codex, GitHub Copilot or Gemini | `skills/homonymos/` |

It needs nothing but the standard library (Python 3.10+) or `stringi` (R 4.1+), and it
never touches the network except to answer OpenRefine on your own machine.

## The method

Records are compared only within a block (the first three letters of the name's key).
Each pair is scored with a short, fixed list of evidence:

| Evidence | Points |
| --- | --- |
| same name, as written / in two spellings / merely similar | +4 / +3 / +1 |
| same father's name / similar / different | +4 / +1 / −6 |
| same place / different place | +2 / −1 |
| dates overlap / within a generation (30 years) / up to a lifetime (80) / beyond | +2 / 0 / −4 / −8 |
| same role | +1 |
| both in the same source | −6 |

A pair scoring 8 or more is **likely**, but only if the name and the father's name both
agree; without them it is at most **possible** (4 to 7). Homonymy is common in the
ancient world and in any village, and a name with a place and a date is not enough.
Two entries in one text are usually two people.

Every candidate comes with its reasons in words:

```
a01,a02,13,likely,+4 same name (Dionysios); +4 same father's name (Hermias); +2 same place (Rhodes); +2 dates overlap; +1 same role (priest)
```

The scores propose; a person decides. Persons are built from recorded decisions only
(`same` joins two records; the last decision on a pair counts). If a chain of `same`
decisions joins two records that someone marked `different`, the conflict is reported,
never silently resolved. The full rules, including how names are keyed, are in
[skills/homonymos/references/METHOD.md](skills/homonymos/references/METHOD.md).

## Python

```sh
pip install homonymos
homonymos candidates attestations.csv -o candidates.csv
homonymos review attestations.csv candidates.csv decisions.csv --by DH
homonymos resolve attestations.csv decisions.csv -o persons.csv
```

The input is a UTF-8 CSV with any of the columns `id, name, patronym, place, date_from,
date_to, role, source` (years as integers, BC negative). Other column names are mapped
with `--columns '{"patronym": "father", "date_from": "year"}'`. Use `--rules plain` for
modern names, where Latin endings must not be merged. A problem in the data (a year
written "c. 200 BC", a duplicate id, a file not in UTF-8) stops the command with one
line naming the row and column, and exit status 2.

From Python:

```python
from homonymos import read_records, candidates, Decision, resolve

recs = read_records("attestations.csv", columns={"patronym": "father"})
for c in candidates(recs):
    print(c.a, c.b, c.band.value, c.score.reasons)
persons = resolve(recs, [Decision("a01", "a02", "same", note="same dedication, two copies")])
```

## OpenRefine

1. Run `homonymos serve reference.csv` (a table of known persons or attestations to
   reconcile against). It listens on `http://127.0.0.1:8000/reconcile`, on this machine
   only.
2. In OpenRefine, on the name column: *Reconcile → Start reconciling → Add standard
   service*, and paste that address.
3. Send the father's name, place and years as properties (`patronym`, `place`,
   `date_from`, `date_to`, `role`, `source`). Each candidate's description gives its band
   and reasons. OpenRefine matches automatically only a single likely candidate; two
   likely namesakes are left for a person.

## R

```r
install.packages("homonymos", repos = c("https://episteme-research-studio.r-universe.dev",
                                        "https://cloud.r-project.org"))
library(homonymos)
recs <- hm_read("attestations.csv", columns = list(patronym = "father"))
cands <- hm_candidates(recs)
persons <- hm_resolve(recs, hm_read_decisions("decisions.csv"))
```

The R package follows the Python package rule for rule; every function is documented
(`?hm_candidates`).

## Agent skill

`skills/homonymos/` is an [Agent Skills](https://agentskills.io) skill with the Python
package inside. The agent maps your columns, proposes pairs, takes your decisions into
the log one by one, builds persons and reports conflicts. It never merges records on
its own judgement. Install it where your tool looks for skills:

| Tool | For one project | For all your projects |
| --- | --- | --- |
| Claude Code | `.claude/skills/homonymos/` | `~/.claude/skills/homonymos/` |
| Claude (claude.ai, desktop) | | upload `homonymos.skill`, attached to each release, in Claude's skills settings |
| OpenAI Codex | `.agents/skills/homonymos/` | `~/.codex/skills/homonymos/` |
| GitHub Copilot (CLI, cloud agent, VS Code) | `.github/skills/homonymos/` | `~/.copilot/skills/homonymos/` |
| Gemini CLI | `.gemini/skills/homonymos/` | `~/.gemini/skills/homonymos/` |

Or install straight from this repository:

```sh
gh skill install Episteme-Research-Studio/homonymos homonymos        # GitHub Copilot
gemini skills install https://github.com/Episteme-Research-Studio/homonymos --path skills/homonymos
```

## What it has been tested on, and what that does not establish

- **A constructed test set of 32 attestations** (`tests/data/attestations.csv`) with the
  right answers known: 19 persons, 18 true pairs, and the usual traps (Greek and Latin
  spellings, a different father, a namesake fifty years later, near-namesakes, two men
  of one name in one list). All 18 true pairs are proposed for review; 11 of the 13
  pairs marked likely are true. The other two are built in on purpose: two men called
  Aristeides son of Philon, in one list, whom nothing in the table can tell apart. The
  same-source rule keeps them apart from each other, and the conflict check catches a
  reviewer who joins both to a third record.
- **A real OpenRefine (3.10.1).** OpenRefine's own reconciliation, run against the
  service with the test set split into reference and queries
  (`tests/openrefine/run_openrefine.py`): 13 queries, 8 matched automatically and all 8
  right, the true person ranked first for all 13.
- **A published prosopography.** Against the *Prosopographia Imperii Romani* (10,819
  persons, `benchmarks/pir/`), Homonymos made no *likely* claim the editors would
  reject, but proposed only 7 of the 182 identifications the editors themselves
  suggest. Roman senators known by a short and a long form of their names are beyond
  version 0.1, which compares a name as one string; and about half the editors'
  identifications rest on careers, not names. See
  [benchmarks/pir/RESULTS.md](benchmarks/pir/RESULTS.md).
- **Python and R agree exactly** (`tests/crosscheck/crosscheck.py`) on the test set and
  on 2,000 synthetic attestations: 123,802 scored pairs, every score, band and reason,
  and the persons and 340 conflicts built from 3,000 random decisions.
- **Speed.** About 300,000 comparisons a second in Python on one core; the 10,819 PIR
  persons take 3.5 seconds. The cost grows with the square of the block size, so a
  table dominated by a few very common names is slower.

The weights are a stated starting point, not values fitted to data. Homonymos knows
nothing of name frequency (a rare name agreeing counts as much as a common one), of
kinship other than the father's name, of the parts of a Roman name, or of spellings
that differ in their first three letters. Decisions remain the reviewer's.

## Development

```sh
uv venv && uv pip install -e . --group dev
ruff check . && ruff format --check . && mypy        # lint, format, strict types
pytest --cov                                          # unit, integration, property tests
python tools/build_skill.py --check                   # skill in step with src/
R CMD INSTALL r/homonymos && python tests/crosscheck/crosscheck.py
R CMD check --as-cran r/homonymos_*.tar.gz            # after R CMD build r/homonymos
```

The Python package is split by stage of the method: `names`, `similarity`, `records`,
`settings`, `scoring`, `pairs`, `decisions`, `review`, `resolve`, `reconcile`, `cli`.
The R package has one file for each of the same stages. Every change runs the whole
suite on Python 3.10 to 3.14 and `R CMD check` on Linux, macOS and Windows. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## Licence and citation

MIT. © 2026 Episteme Research Studio, s.r.o. Please cite the version you used; the
details are in [CITATION.cff](CITATION.cff), and GitHub's *Cite this repository* gives
them in APA and BibTeX.

Made by [Denis Hakszer](https://orcid.org/0000-0002-3354-7315) at
[Episteme Research Studio](https://epistemeresearchstudio.com).
