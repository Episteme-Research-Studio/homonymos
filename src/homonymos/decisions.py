"""The reviewer's decisions, kept as an append-only CSV log.

A log is never rewritten: a changed mind is a new line, and the last line on a pair
counts. That keeps the history of every judgement, with who made it, when and why.
"""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path

from .errors import InputError
from .records import PathLike

__all__ = ["DECISIONS", "DECISION_FIELDS", "Decision", "DecisionLog", "read_decisions"]

#: Columns of a decisions log.
DECISION_FIELDS: tuple[str, ...] = ("a", "b", "decision", "note", "by", "when")
#: The decisions a reviewer can make.
DECISIONS: tuple[str, ...] = ("same", "different", "unsure")
_REQUIRED = ("a", "b", "decision")


@dataclass(frozen=True)
class Decision:
    """One judgement on a pair of records.

    Attributes:
        a: Id of one record.
        b: Id of the other.
        decision: ``same``, ``different`` or ``unsure``.
        note: Why, in the reviewer's words.
        by: Who decided.
        when: When, as an ISO 8601 timestamp.
    """

    a: str
    b: str
    decision: str
    note: str = ""
    by: str = ""
    when: str = ""

    def __post_init__(self) -> None:
        """Refuse a decision that is not one of :data:`DECISIONS`."""
        if self.decision not in DECISIONS:
            raise InputError(f"decision must be one of {', '.join(DECISIONS)}, not {self.decision!r}")

    @property
    def pair(self) -> tuple[str, str]:
        """The two ids in sorted order, so that (a, b) and (b, a) are one pair."""
        a, b = sorted((self.a, self.b))
        return a, b


def read_decisions(path: PathLike) -> list[Decision]:
    """Read a decisions log; a missing file is an empty log.

    Raises:
        InputError: If a required column is missing or a row holds an unknown decision.
    """
    p = Path(path)
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        if header and not set(_REQUIRED) <= set(header):
            raise InputError(
                f"{p}: a decisions log needs the columns {', '.join(_REQUIRED)}; found {', '.join(header)}"
            )
        out = []
        for n, row in enumerate(reader, 1):
            try:
                out.append(Decision(**{f: (row.get(f) or "").strip() for f in DECISION_FIELDS}))
            except InputError as e:
                raise InputError(f"{p}: row {n}: {e}") from None
        return out


class DecisionLog:
    """An append-only decisions log on disk."""

    def __init__(self, path: PathLike) -> None:
        """Open (or prepare to create) the log at ``path``."""
        self.path = Path(path)

    def read(self) -> list[Decision]:
        """Return every decision in the log, in order."""
        return read_decisions(self.path)

    def append(self, decision: Decision) -> None:
        """Add one decision, writing the header if the log is new, and flush it to disk."""
        new = not self.path.exists() or self.path.stat().st_size == 0
        with self.path.open("a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=DECISION_FIELDS, lineterminator="\n")
            if new:
                w.writeheader()
            w.writerow(asdict(decision))
