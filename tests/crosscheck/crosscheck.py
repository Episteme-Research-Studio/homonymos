"""Compare the Python and R versions of Homonymos on the same data. Exit 1 on any difference.

Checks, on the gold set and on a synthetic table (default 2,000 records):
candidate pairs with their scores, bands and reasons; then persons and conflicts built
from 3,000 random decisions. Needs Rscript and the R package installed.

    python tests/crosscheck/crosscheck.py [N]
"""

from __future__ import annotations

import csv
import random
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from homonymos import Decision, candidates, read_records, resolve

HERE = Path(__file__).parent
GOLD = HERE.parent / "data" / "attestations.csv"
ROMAN = HERE.parent / "data" / "roman.csv"


def r(code: str) -> None:
    subprocess.run(
        ["Rscript", "-e", f"suppressMessages(library(homonymos)); {code}"],
        check=True,
        env={"LANG": "C.UTF-8", "PATH": "/usr/bin:/usr/local/bin:/opt/homebrew/bin"},
    )


def read(path: Path) -> list[tuple[str, ...]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return [tuple(row) for row in csv.reader(fh)]


def write(path: Path, rows: Sequence[Sequence[object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)


def compare(label: str, py: list[tuple[str, ...]], rr: list[tuple[str, ...]]) -> bool:
    diff = [(a, b) for a, b in zip(py, rr, strict=False) if a != b]
    ok = len(py) == len(rr) and not diff
    print(
        f"{label}: {len(py)} rows in Python, {len(rr)} in R, {len(diff)} differences"
        + ("" if ok else "  <-- FAIL")
    )
    for a, b in diff[:3]:
        print("   py:", a, "\n   R: ", b)
    return ok


def main(n: int) -> int:
    tmp = Path(tempfile.mkdtemp(prefix="hm-crosscheck-"))
    synth = tmp / "synthetic.csv"
    with synth.open("w", encoding="utf-8") as fh:
        subprocess.run([sys.executable, str(HERE / "make_synthetic.py"), str(n)], stdout=fh, check=True)
    ok = True
    for name, src in (("gold", GOLD), ("roman", ROMAN), ("synthetic", synth)):
        py = [
            (c.a, c.b, str(c.score.points), c.band.value, c.score.reasons)
            for c in candidates(read_records(src), minimum=-100)
        ]
        out = tmp / f"{name}-r.csv"
        r(
            f"x <- hm_candidates(hm_read('{src}'), minimum = -100); "
            f"write.table(x, '{out}', sep = ',', row.names = FALSE, col.names = FALSE, qmethod = 'double', "
            "fileEncoding = 'UTF-8')"
        )
        ok &= compare(f"candidates, {name}", [tuple(map(str, p)) for p in py], read(out))
        if name == "synthetic":
            rnd = random.Random(3)
            decs = [
                Decision(a, b, rnd.choice(["same", "same", "different", "unsure"]))
                for a, b, *_ in rnd.sample(py, min(3000, len(py)))
            ]
            dfile = tmp / "decisions.csv"
            write(dfile, [("a", "b", "decision")] + [(d.a, d.b, d.decision) for d in decs])
            res = resolve(read_records(src), decs)
            pp, pc = tmp / "persons-r.csv", tmp / "conflicts-r.csv"
            r(
                f"x <- hm_resolve(hm_read('{src}'), hm_read_decisions('{dfile}')); "
                f"write.table(x$persons, '{pp}', sep = ',', row.names = FALSE, col.names = FALSE, "
                "quote = FALSE); "
                f"write.table(x$conflicts[, 1:3], '{pc}', sep = ',', row.names = FALSE, col.names = FALSE, "
                "quote = FALSE)"
            )
            ok &= compare("persons", [(x.id, x.person) for x in res.assignments], read(pp))
            ok &= compare("conflicts", [(c.a, c.b, c.person) for c in res.conflicts], read(pc))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 2000))
