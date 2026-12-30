"""Attestations: the :class:`Record` type and reading records from a table.

Years are integers, BC negative (-238 is 238 BC). A record with one year gets it as
both its earliest and latest year. Anything Homonymos cannot read is reported with its
row and column rather than silently dropped, because a dropped year changes a score.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType

from .errors import InputError

__all__ = ["FIELDS", "PathLike", "Record", "parse_year", "read_records", "records_from_rows"]

#: The fields Homonymos reads. Only ``name`` is required.
FIELDS: tuple[str, ...] = ("id", "name", "patronym", "place", "date_from", "date_to", "role", "source")

PathLike = str | Path


@dataclass(frozen=True)
class Record:
    """One attestation of a person: a name in a source, with what the source says about them.

    Attributes:
        id: Unique identifier within the table.
        name: The name as written.
        patronym: The father's name, if given.
        place: Place of the attestation or the person's origin.
        date_from: Earliest year (BC negative).
        date_to: Latest year (BC negative).
        role: Office, title or occupation.
        source: The text the attestation comes from; two entries in one source are
            usually two people.
        extra: The table's other columns, kept as they were.
    """

    id: str
    name: str
    patronym: str = ""
    place: str = ""
    date_from: int | None = None
    date_to: int | None = None
    role: str = ""
    source: str = ""
    extra: Mapping[str, str] = field(default_factory=dict, compare=False, hash=False, repr=False)

    def __post_init__(self) -> None:
        """Fill a missing year from the other and refuse years in the wrong order."""
        if self.date_from is None and self.date_to is not None:
            object.__setattr__(self, "date_from", self.date_to)
        if self.date_to is None and self.date_from is not None:
            object.__setattr__(self, "date_to", self.date_from)
        if self.date_from is not None and self.date_to is not None and self.date_from > self.date_to:
            raise InputError(
                f"record {self.id!r}: date_from {self.date_from} is after date_to {self.date_to}"
            )
        object.__setattr__(self, "extra", MappingProxyType(dict(self.extra)))


def parse_year(value: object, *, row: int | None = None, column: str | None = None) -> int | None:
    """Read a year written as an integer (BC negative); blank means unknown.

    Args:
        value: The cell, as text or a number.
        row: Row number, for the error message.
        column: Column name, for the error message.

    Returns:
        The year, or ``None`` if the cell is blank.

    Raises:
        InputError: If the cell holds anything other than a number.
    """
    text = "" if value is None else str(value).strip()
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        where = " ".join(p for p in (f"row {row}" if row else "", f"column {column}" if column else "") if p)
        raise InputError(
            f"{where + ': ' if where else ''}cannot read {text!r} as a year "
            "(write years as integers, BC negative, e.g. -238)"
        ) from None


def _mapping(columns: Mapping[str, str] | None) -> dict[str, str]:
    unknown = sorted(set(columns or {}) - set(FIELDS))
    if unknown:
        raise InputError(
            f"unknown field {unknown[0]!r} in the column mapping; the fields are {', '.join(FIELDS)}"
        )
    return {f: f for f in FIELDS} | dict(columns or {})


def records_from_rows(
    rows: Iterable[Mapping[str, str | None]], columns: Mapping[str, str] | None = None
) -> list[Record]:
    """Make records from table rows.

    Args:
        rows: Rows as mappings from column name to cell, e.g. from :class:`csv.DictReader`.
        columns: Maps Homonymos fields to the table's own column names, e.g.
            ``{"patronym": "father"}``. Fields not mentioned use their own name.

    Returns:
        One record per row, in order. Rows without an id get ``r1``, ``r2`` ... by position.

    Raises:
        InputError: For an unknown field in ``columns``, a duplicate id, an unreadable
            year or years in the wrong order. The message names the row.
    """
    cols = _mapping(columns)
    used = set(cols.values())
    seen: dict[str, int] = {}
    out: list[Record] = []
    for n, row in enumerate(rows, 1):

        def cell(f: str, row: Mapping[str, str | None] = row) -> str:
            return (row.get(cols[f]) or "").strip()

        rid = cell("id") or f"r{n}"
        if rid in seen:
            raise InputError(f"duplicate id {rid!r} in row {n} (first in row {seen[rid]})")
        seen[rid] = n
        try:
            out.append(
                Record(
                    id=rid,
                    name=cell("name"),
                    patronym=cell("patronym"),
                    place=cell("place"),
                    date_from=parse_year(cell("date_from"), row=n, column=cols["date_from"]),
                    date_to=parse_year(cell("date_to"), row=n, column=cols["date_to"]),
                    role=cell("role"),
                    source=cell("source"),
                    extra={k: v or "" for k, v in row.items() if k not in used and k is not None},
                )
            )
        except InputError as e:
            msg = str(e)
            raise InputError(msg if msg.startswith("row ") else f"row {n}: {msg}") from None
    return out


def read_records(path: PathLike, columns: Mapping[str, str] | None = None) -> list[Record]:
    """Read attestations from a UTF-8 CSV file (a byte-order mark is allowed).

    Args:
        path: The CSV file.
        columns: Field-to-column mapping, as for :func:`records_from_rows`.

    Returns:
        The records, in file order.

    Raises:
        InputError: If the file is missing, empty, not UTF-8, has no name column, or
            has a bad row.
    """
    cols = _mapping(columns)
    p = Path(path)
    try:
        with p.open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            header = reader.fieldnames
            if not header:
                raise InputError(f"{p}: the file is empty")
            if cols["name"] not in header:
                raise InputError(
                    f"{p}: no column {cols['name']!r}; the columns are {', '.join(header)} "
                    "(use the column mapping to name yours)"
                )
            return records_from_rows(reader, columns)
    except FileNotFoundError:
        raise InputError(f"{p}: file not found") from None
    except UnicodeDecodeError as e:
        raise InputError(f"{p}: not UTF-8 text (byte {e.start}); save the file as UTF-8 CSV") from None
