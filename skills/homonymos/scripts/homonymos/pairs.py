"""Blocking and candidate pairs: which records are compared, and which pairs go to the reviewer."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

from .nameparts import parse_name
from .names import name_key
from .records import Record
from .scoring import Band, Score, band, score_pair
from .settings import DEFAULT, Settings

__all__ = ["CANDIDATE_FIELDS", "Candidate", "blocks", "candidates", "core_key", "part_blocks"]

#: Columns of a candidates table.
CANDIDATE_FIELDS: tuple[str, ...] = ("a", "b", "score", "band", "reasons")


@dataclass(frozen=True)
class Candidate:
    """A pair of records worth deciding, with its score and band."""

    a: str
    b: str
    score: Score
    band: Band

    def as_row(self) -> dict[str, str | int]:
        """Return the pair as a row of a candidates table."""
        return {
            "a": self.a,
            "b": self.b,
            "score": self.score.points,
            "band": self.band.value,
            "reasons": self.score.reasons,
        }


def blocks(records: Sequence[Record], settings: Settings = DEFAULT) -> dict[str, list[Record]]:
    """Group records by the first letters of their name's key; records without a name are left out.

    Only records in the same block are compared, which keeps large tables tractable. The
    cost is that two spellings that differ in their first letters are never compared.

    Args:
        records: The records.
        settings: Method settings (``rules`` and ``block``).

    Returns:
        Blocks keyed by key prefix, each in input order.
    """
    out: dict[str, list[Record]] = {}
    for r in records:
        k = core_key(r.name, settings.rules)
        if k:
            out.setdefault(k[: settings.block], []).append(r)
    return out


def core_key(name: str, rules: str) -> str:
    """The key of the name proper: without praenomen, filiation and tribe."""
    return name_key(parse_name(name, rules).core, rules)


def part_blocks(records: Sequence[Record], settings: Settings = DEFAULT) -> dict[str, list[Record]]:
    """Group records with names of two or more parts by each part's key.

    A one-part name joins the group of its key too, so that it meets the longer names
    that contain it. Returns only groups that hold a name of two or more parts.
    """
    out: dict[str, list[Record]] = {}
    multi: set[str] = set()
    for r in records:
        n = parse_name(r.name, settings.rules)
        keys = {k for k in (name_key(p, settings.rules) for p in n.parts) if k}
        if len(keys) >= 2:
            multi |= keys
        for k in keys:
            out.setdefault(k, []).append(r)
    return {k: v for k, v in out.items() if k in multi and len(v) > 1}


def candidates(
    records: Sequence[Record], settings: Settings = DEFAULT, minimum: int | None = None
) -> list[Candidate]:
    """Propose the pairs worth deciding.

    Two records are compared if they share a block, or, under the classical rules, if
    their names share a part (so that *Pacatianus* meets *Claudius Sollemnius
    Pacatianus*). Each pair is compared once.

    Args:
        records: The records.
        settings: Method settings.
        minimum: Lowest score to keep; by default the *possible* threshold.

    Returns:
        Pairs scoring at least ``minimum``, highest score first, then by ids. Within a
        pair, ``a`` is the record that comes first in the input.
    """
    floor = settings.possible if minimum is None else minimum
    position = {id(r): i for i, r in enumerate(records)}
    groups = list(blocks(records, settings).values())
    if settings.rules == "classical":
        groups += list(part_blocks(records, settings).values())
    seen: set[tuple[int, int]] = set()
    out: list[Candidate] = []
    for group in groups:
        for a, b in combinations(group, 2):
            pair = (position[id(a)], position[id(b)])
            if pair in seen:
                continue
            seen.add(pair)
            s = score_pair(a, b, settings)
            if s is not None and s.points >= floor:
                out.append(Candidate(a.id, b.id, s, band(s, settings)))
    out.sort(key=lambda c: (-c.score.points, c.a, c.b))
    return out
