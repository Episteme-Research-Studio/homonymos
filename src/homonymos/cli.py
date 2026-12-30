"""The ``homonymos`` command.

    homonymos candidates attestations.csv -o candidates.csv
    homonymos review attestations.csv candidates.csv decisions.csv --by DH
    homonymos resolve attestations.csv decisions.csv -o persons.csv
    homonymos serve reference.csv                  # OpenRefine reconciliation service

Exit status: 0 on success, 2 for a problem with the input or options (reported in one
line, without a traceback).
"""

from __future__ import annotations

import argparse
import csv
import getpass
import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, TextIO

from . import __version__
from .decisions import DecisionLog, read_decisions
from .errors import InputError
from .pairs import CANDIDATE_FIELDS, candidates
from .reconcile import serve
from .records import PathLike, read_records
from .resolve import resolve
from .review import review
from .settings import Settings

__all__ = ["main"]


def _settings(a: argparse.Namespace) -> Settings:
    try:
        return Settings(rules=a.rules, lifespan=a.lifespan, generation=a.generation)
    except ValueError as e:
        raise InputError(str(e)) from None


def _columns(a: argparse.Namespace) -> dict[str, str]:
    if not a.columns:
        return {}
    try:
        cols = json.loads(a.columns)
    except json.JSONDecodeError:
        raise InputError('--columns must be JSON, e.g. \'{"patronym": "father"}\'') from None
    if not isinstance(cols, dict):
        raise InputError("--columns must be a JSON object")
    return {str(k): str(v) for k, v in cols.items()}


def _write(path: PathLike, rows: Iterable[Mapping[str, Any]], fields: Sequence[str]) -> None:
    def put(fh: TextIO) -> None:
        w = csv.DictWriter(fh, fieldnames=list(fields), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    if str(path) == "-":
        put(sys.stdout)
    else:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            put(fh)


def _err(msg: str) -> None:
    print(msg, file=sys.stderr)


def cmd_candidates(a: argparse.Namespace) -> None:
    """Write the candidate pairs."""
    s = _settings(a)
    recs = read_records(a.attestations, _columns(a))
    found = candidates(recs, s, a.min_score)
    _write(a.output, (c.as_row() for c in found), CANDIDATE_FIELDS)
    likely = sum(c.band.value == "likely" for c in found)
    _err(
        f"{len(recs)} attestations, {len(found)} candidate pairs "
        f"({likely} likely, {sum(c.band.value == 'possible' for c in found)} possible)"
    )


def cmd_review(a: argparse.Namespace) -> None:
    """Run a review session in the terminal."""
    recs = {r.id: r for r in read_records(a.attestations, _columns(a))}
    try:
        with open(a.candidates, newline="", encoding="utf-8-sig") as fh:
            cands = list(csv.DictReader(fh))
    except FileNotFoundError:
        raise InputError(f"{a.candidates}: file not found") from None
    unknown = sorted({c[k] for c in cands for k in ("a", "b")} - set(recs))
    if unknown:
        raise InputError(
            f"{a.candidates} names ids that are not in {a.attestations}: {', '.join(unknown[:5])}"
        )

    def ask(prompt: str) -> str:
        print(prompt, end="", flush=True)
        line = sys.stdin.readline()
        if not line:
            raise EOFError
        return line

    review(recs, cands, DecisionLog(a.decisions), ask=ask, say=print, by=a.by or getpass.getuser())


def cmd_resolve(a: argparse.Namespace) -> None:
    """Write each record's person, and any conflicts."""
    recs = read_records(a.attestations, _columns(a))
    res = resolve(recs, read_decisions(a.decisions))
    _write(a.output, ({"id": x.id, "person": x.person} for x in res.assignments), ("id", "person"))
    if res.conflicts:
        _write(
            a.conflicts,
            ({"a": c.a, "b": c.b, "person": c.person, "note": c.note} for c in res.conflicts),
            ("a", "b", "person", "note"),
        )
    _err(
        f"{len(recs)} attestations, {res.persons} persons, {len(res.conflicts)} conflicts"
        + (f" (see {a.conflicts})" if res.conflicts else "")
    )
    if res.ignored:
        _err(f"{len(res.ignored)} decisions name ids not in {a.attestations} and were ignored")


def cmd_serve(a: argparse.Namespace) -> None:  # pragma: no cover - runs until interrupted
    """Run the OpenRefine reconciliation service."""
    s = _settings(a)
    serve(read_records(a.reference, _columns(a)), s, a.host, a.port)


def parser() -> argparse.ArgumentParser:
    """Return the command-line parser."""
    p = argparse.ArgumentParser(prog="homonymos", description="Are these attestations the same person?")
    p.add_argument("--version", action="version", version=f"homonymos {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument(
            "--rules",
            choices=["classical", "plain"],
            default="classical",
            help="classical joins Greek and Latin spellings; plain only folds case and accents",
        )
        sp.add_argument("--lifespan", type=int, default=80, help="a date gap above this rules out one life")
        sp.add_argument("--generation", type=int, default=30, help="a date gap up to this counts neither way")
        sp.add_argument(
            "--columns",
            help='JSON map from Homonymos fields to your columns, e.g. \'{"patronym": "father"}\'',
        )

    c = sub.add_parser("candidates", help="propose pairs that may be one person")
    c.add_argument("attestations")
    c.add_argument("-o", "--output", default="-", help="output CSV (default: standard output)")
    c.add_argument(
        "--min-score", type=int, default=None, help="lowest score to keep (default: the possible band)"
    )
    common(c)
    c.set_defaults(func=cmd_candidates)

    r = sub.add_parser("review", help="decide candidate pairs in the terminal")
    r.add_argument("attestations")
    r.add_argument("candidates")
    r.add_argument("decisions", help="decisions log; created if missing, appended to otherwise")
    r.add_argument("--by", help="your name or initials, for the log")
    common(r)
    r.set_defaults(func=cmd_review)

    s = sub.add_parser("resolve", help="build persons from the decisions")
    s.add_argument("attestations")
    s.add_argument("decisions")
    s.add_argument("-o", "--output", default="-", help="output CSV (default: standard output)")
    s.add_argument("--conflicts", default="conflicts.csv", help="where to write conflicts, if any")
    common(s)
    s.set_defaults(func=cmd_resolve)

    v = sub.add_parser("serve", help="run a reconciliation service for OpenRefine")
    v.add_argument("reference", help="CSV of known persons or attestations to reconcile against")
    v.add_argument("--host", default="127.0.0.1", help="address to listen on (default: this machine only)")
    v.add_argument("--port", type=int, default=8000)
    common(v)
    v.set_defaults(func=cmd_serve)
    return p


def _utf8(stream: TextIO) -> None:
    """Write UTF-8 whatever the console's code page, so Greek names never crash a Windows terminal."""
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None and (stream.encoding or "").lower().replace("-", "") != "utf8":
        reconfigure(encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line; return the exit status."""
    for stream in (sys.stdout, sys.stderr):
        _utf8(stream)
    args = parser().parse_args(argv)
    try:
        args.func(args)
    except InputError as e:
        _err(f"homonymos: error: {e}")
        return 2
    except KeyboardInterrupt:  # pragma: no cover
        return 130
    return 0
