# Testing

| Layer | Where | What it establishes |
| --- | --- | --- |
| Unit | `tests/unit/` | Each module on its own: every row of the evidence table, its limits (30 and 80 years inclusive), name reading, errors with row numbers |
| Property | `tests/property/` | Over thousands of generated records, Greek and Roman: scoring is symmetric; points sum to the evidence; *likely* always rests on the same name proper and the same father's name; candidates are unique pairs; resolution keeps every final `same` and numbers persons without gaps, whatever the order of decisions |
| Integration | `tests/integration/` | The CLI end to end (all four commands, errors, a Windows code page), the service over real HTTP, the skill as an agent runs it, the two gold sets |
| Gold sets | `tests/data/attestations.csv`, `tests/data/roman.csv` | 32 Greek and 17 Roman invented attestations with known persons and planted traps |
| Crosscheck | `tests/crosscheck/crosscheck.py` | Python and R agree on every pair, score, band, reason, person and conflict, on both gold sets and 2,000 synthetic attestations |
| OpenRefine | `tests/openrefine/run_openrefine.py` | A real OpenRefine reconciles against the service and makes the right automatic matches |
| R | `r/homonymos/tests/testthat/` and `R CMD check --as-cran` | The R package on its own, documented, on Linux, macOS and Windows |
| Benchmark | `benchmarks/pir/` | Behaviour against the editors' judgement in a published prosopography |

CI runs everything but the benchmark on every push (`.github/workflows/ci.yml`): Python 3.10
to 3.14 on Linux, 3.13 on macOS and Windows, `R CMD check` on all three, the crosscheck and
OpenRefine. Property tests run with a fixed seed in CI (`HYPOTHESIS_PROFILE=ci`) so a build
never fails by chance. Coverage below 95% fails the build.
