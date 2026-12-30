"""Building persons from decisions.

Persons are built from ``same`` decisions alone: if a is b and b is c, then a is c.
A ``different`` decision does not split anything; if a chain of ``same`` decisions joins
two records that someone marked ``different``, the pair is reported as a conflict for
the reviewer to settle. Scores never make persons; only decisions do.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from .decisions import Decision
from .records import Record

__all__ = ["Assignment", "Conflict", "Resolution", "UnionFind", "resolve"]


class UnionFind:
    """Disjoint sets of ids; the smallest id of a set is its root, so results are stable."""

    def __init__(self, ids: Iterable[str]) -> None:
        """Start with every id in a set of its own."""
        self._parent = {i: i for i in ids}

    def find(self, x: str) -> str:
        """Return the root of the set holding ``x``."""
        p = self._parent
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    def union(self, a: str, b: str) -> None:
        """Join the sets holding ``a`` and ``b``."""
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            if rb < ra:
                ra, rb = rb, ra
            self._parent[rb] = ra

    def groups(self) -> dict[str, list[str]]:
        """Return each set as root -> members, members in insertion order."""
        out: dict[str, list[str]] = {}
        for i in self._parent:
            out.setdefault(self.find(i), []).append(i)
        return out


@dataclass(frozen=True)
class Assignment:
    """A record and the person it belongs to."""

    id: str
    person: str


@dataclass(frozen=True)
class Conflict:
    """A pair marked ``different`` that ``same`` decisions have put in one person."""

    a: str
    b: str
    person: str
    note: str = "marked different, but joined through other 'same' decisions"


@dataclass(frozen=True)
class Resolution:
    """The result of :func:`resolve`."""

    assignments: list[Assignment]
    conflicts: list[Conflict] = field(default_factory=list)
    ignored: list[Decision] = field(default_factory=list)

    @property
    def persons(self) -> int:
        """How many persons the records make."""
        return len({a.person for a in self.assignments})


def resolve(records: Sequence[Record], decisions: Iterable[Decision]) -> Resolution:
    """Build persons from decisions.

    Args:
        records: The records, in the order persons are to be numbered.
        decisions: The decisions log; the last decision on a pair counts.

    Returns:
        Each record's person (``P00001`` ... in order of first appearance), the
        conflicts, and the decisions ignored because they name an unknown id.
    """
    ids = [r.id for r in records]
    known = set(ids)
    last: dict[tuple[str, str], Decision] = {}
    ignored: list[Decision] = []
    for d in decisions:
        if d.a in known and d.b in known:
            last[d.pair] = d
        else:
            ignored.append(d)
    uf = UnionFind(ids)
    for (a, b), d in last.items():
        if d.decision == "same":
            uf.union(a, b)
    number: dict[str, str] = {}
    for i in ids:
        number.setdefault(uf.find(i), f"P{len(number) + 1:05d}")
    assignments = [Assignment(i, number[uf.find(i)]) for i in ids]
    conflicts = [
        Conflict(a, b, number[uf.find(a)])
        for (a, b), d in last.items()
        if d.decision == "different" and uf.find(a) == uf.find(b)
    ]
    return Resolution(assignments, conflicts, ignored)
