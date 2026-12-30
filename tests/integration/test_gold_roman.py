"""The method on Roman names: 17 invented attestations of 10 persons, with their traps."""

from __future__ import annotations

import itertools
from pathlib import Path

import pytest

from homonymos import Band, candidates, read_records, score_pair
from homonymos.records import Record

ROMAN = Path(__file__).resolve().parents[1] / "data" / "roman.csv"


@pytest.fixture(scope="module")
def roman() -> list[Record]:
    return read_records(ROMAN)


@pytest.fixture(scope="module")
def truth(roman: list[Record]) -> set[tuple[str, str]]:
    by: dict[str, list[str]] = {}
    for r in roman:
        by.setdefault(r.extra["true_person"], []).append(r.id)
    return {(a, b) for ids in by.values() for a, b in itertools.combinations(sorted(ids), 2)}


def pair(c: object) -> tuple[str, str]:
    a, b = sorted((c.a, c.b))  # type: ignore[attr-defined]
    return a, b


def test_every_true_pair_is_put_to_the_reviewer(roman: list[Record], truth: set[tuple[str, str]]) -> None:
    flagged = {pair(c) for c in candidates(roman)}
    assert truth <= flagged, sorted(truth - flagged)


def test_nothing_is_likely_without_a_fathers_name(roman: list[Record]) -> None:
    # a filiation gives only the father's praenomen, which many fathers share
    assert not [c for c in candidates(roman) if c.band is Band.LIKELY]


def get(roman: list[Record], a: str, b: str) -> int:
    by = {r.id: r for r in roman}
    s = score_pair(by[a], by[b])
    assert s is not None
    return s.points


@pytest.mark.parametrize(
    ("a", "b", "why"),
    [
        ("r06", "r09", "different filiation"),
        ("r06", "r11", "freeborn against freed"),
        ("r07", "r10", "two entries in one list"),
    ],
)
def test_traps_are_kept_from_the_reviewer(roman: list[Record], a: str, b: str, why: str) -> None:
    assert get(roman, a, b) < 4, why


def test_father_and_son_show_their_dates(roman: list[Record]) -> None:
    by = {r.id: r for r in roman}
    s = score_pair(by["r01"], by["r04"])
    assert s is not None
    assert "37 years apart" in s.reasons


def test_brothers_show_their_praenomina(roman: list[Record]) -> None:
    by = {r.id: r for r in roman}
    s = score_pair(by["r01"], by["r05"])
    assert s is not None
    assert "different praenomina (Q. / L.)" in s.reasons


def test_greek_script_meets_latin(roman: list[Record]) -> None:
    assert get(roman, "r06", "r08") >= 4
    assert get(roman, "r01", "r03") >= 4
