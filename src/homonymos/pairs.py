"""Blocking and candidate pairs: which records are compared, and which pairs go to the reviewer."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

from .names import name_key
from .records import Record
from .scoring import Band, Score, band, score_pair
from .settings import DEFAULT, Settings

__all__ = ["CANDIDATE_FIELDS", "Candidate", "blocks", "candidates"]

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
    """Group records by the first letters of their name key; records without a name are left out.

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
        k = name_key(r.name, settings.rules)
        if k:
            out.setdefault(k[: settings.block], []).append(r)
    return out


def candidates(
    records: Sequence[Record], settings: Settings = DEFAULT, minimum: int | None = None
) -> list[Candidate]:
    """Propose the pairs worth deciding.

    Args:
        records: The records.
        settings: Method settings.
        minimum: Lowest score to keep; by default the *possible* threshold.

    Returns:
        Pairs within a block scoring at least ``minimum``, highest score first, then by
        ids. Within a pair, ``a`` is the record that comes first in the input.
    """
    floor = settings.possible if minimum is None else minimum
    out: list[Candidate] = []
    for key in sorted(group := blocks(records, settings)):
        for a, b in combinations(group[key], 2):
            s = score_pair(a, b, settings)
            if s is not None and s.points >= floor:
                out.append(Candidate(a.id, b.id, s, band(s, settings)))
    out.sort(key=lambda c: (-c.score.points, c.a, c.b))
    return out
