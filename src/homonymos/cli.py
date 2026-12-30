"""homonymos command line.

  homonymos candidates attestations.csv -o candidates.csv
  homonymos review attestations.csv candidates.csv decisions.csv
  homonymos resolve attestations.csv decisions.csv -o persons.csv
  homonymos serve persons.csv            # OpenRefine reconciliation service
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import getpass
import json
import sys

from . import __version__
from .core import (DECISION_FIELDS, Settings, candidates, read_decisions, read_records,
                   resolve)


def _settings(a) -> Settings:
    return Settings(rules=a.rules, lifespan=a.lifespan, generation=a.generation)


def _columns(a) -> dict:
    return json.loads(a.columns) if a.columns else {}


def _write(path, rows, fields):
    fh = open(path, "w", newline="", encoding="utf-8") if path != "-" else sys.stdout
    w = csv.DictWriter(fh, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
    if fh is not sys.stdout:
        fh.close()


def cmd_candidates(a):
    recs = read_records(a.attestations, _columns(a))
    rows = candidates(recs, _settings(a), a.min_score)
    _write(a.output, rows, ["a", "b", "score", "band", "reasons"])
    n = {b: sum(1 for r in rows if r["band"] == b) for b in ("likely", "possible")}
    print(f"{len(recs)} attestations, {len(rows)} candidate pairs "
          f"({n['likely']} likely, {n['possible']} possible)", file=sys.stderr)


def cmd_review(a):
    recs = {r.id: r for r in read_records(a.attestations, _columns(a))}
    with open(a.candidates, newline="", encoding="utf-8") as fh:
        cands = list(csv.DictReader(fh))
    done = {tuple(sorted((d["a"], d["b"]))) for d in read_decisions(a.decisions)}
    todo = [c for c in cands if tuple(sorted((c["a"], c["b"]))) not in done]
    print(f"{len(todo)} pairs to decide ({len(cands) - len(todo)} already decided). "
          "Answer s = same, d = different, u = unsure, q = quit.\n")
    new = not read_decisions(a.decisions)
    with open(a.decisions, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=DECISION_FIELDS)
        if new:
            w.writeheader()
        for c in todo:
            ra, rb = recs[c["a"]], recs[c["b"]]
            for r in (ra, rb):
                when = "" if r.date_from is None else f"{r.date_from}..{r.date_to}"
                print(f"  {r.id:>8}  {r.name}  son of {r.patronym or '?'}  · {r.place or '?'}"
                      f"  · {when or '?'}  · {r.role or ''}  · {r.source or ''}")
            print(f"  score {c['score']} ({c['band']}): {c['reasons']}")
            ans = ""
            while ans not in ("s", "d", "u", "q"):
                ans = input("  same / different / unsure / quit? ").strip().lower()[:1]
            if ans == "q":
                break
            note = input("  note (why; enter to skip): ").strip()
            w.writerow(dict(a=c["a"], b=c["b"],
                            decision={"s": "same", "d": "different", "u": "unsure"}[ans],
                            note=note, by=a.by or getpass.getuser(),
                            when=dt.datetime.now().isoformat(timespec="seconds")))
            fh.flush()
            print()


def cmd_resolve(a):
    recs = read_records(a.attestations, _columns(a))
    assignments, conflicts = resolve(recs, read_decisions(a.decisions))
    _write(a.output, assignments, ["id", "person"])
    if conflicts:
        _write(a.conflicts, conflicts, ["a", "b", "person", "note"])
    persons = len({x["person"] for x in assignments})
    print(f"{len(recs)} attestations, {persons} persons, {len(conflicts)} conflicts"
          + (f" (see {a.conflicts})" if conflicts else ""), file=sys.stderr)


def cmd_serve(a):
    from .reconcile import serve
    serve(read_records(a.reference, _columns(a)), _settings(a), a.host, a.port)


def main(argv=None):
    p = argparse.ArgumentParser(prog="homonymos", description="Are these attestations the same person?")
    p.add_argument("--version", action="version", version=f"homonymos {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--rules", choices=["classical", "plain"], default="classical",
                        help="classical joins Greek and Latin spellings; plain only folds case and accents")
        sp.add_argument("--lifespan", type=int, default=80, help="a date gap above this rules out one life")
        sp.add_argument("--generation", type=int, default=30, help="a date gap up to this counts neither way")
        sp.add_argument("--columns", help='JSON map from Homonymos fields to your columns, e.g. \'{"patronym": "father"}\'')

    c = sub.add_parser("candidates", help="propose pairs that may be one person")
    c.add_argument("attestations"); c.add_argument("-o", "--output", default="-")
    c.add_argument("--min-score", type=int, default=None); common(c); c.set_defaults(f=cmd_candidates)

    r = sub.add_parser("review", help="decide candidate pairs in the terminal")
    r.add_argument("attestations"); r.add_argument("candidates"); r.add_argument("decisions")
    r.add_argument("--by", help="your name or initials, for the log"); common(r); r.set_defaults(f=cmd_review)

    s = sub.add_parser("resolve", help="build persons from the decisions")
    s.add_argument("attestations"); s.add_argument("decisions"); s.add_argument("-o", "--output", default="-")
    s.add_argument("--conflicts", default="conflicts.csv"); common(s); s.set_defaults(f=cmd_resolve)

    v = sub.add_parser("serve", help="run a reconciliation service for OpenRefine")
    v.add_argument("reference", help="CSV of known persons or attestations to reconcile against")
    v.add_argument("--host", default="127.0.0.1"); v.add_argument("--port", type=int, default=8000)
    common(v); v.set_defaults(f=cmd_serve)

    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
