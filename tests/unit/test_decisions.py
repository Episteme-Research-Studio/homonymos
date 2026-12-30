"""Decisions: the reviewer's log."""

from __future__ import annotations

from pathlib import Path

import pytest

from homonymos.decisions import DECISION_FIELDS, DECISIONS, Decision, DecisionLog, read_decisions
from homonymos.errors import InputError


def test_constants() -> None:
    assert DECISION_FIELDS == ("a", "b", "decision", "note", "by", "when")
    assert DECISIONS == ("same", "different", "unsure")


def test_unknown_decision_is_refused() -> None:
    with pytest.raises(InputError, match="'maybe'"):
        Decision("a", "b", "maybe")


def test_pair_is_order_free() -> None:
    assert Decision("b", "a", "same").pair == ("a", "b")


def test_missing_file_is_an_empty_log(tmp_path: Path) -> None:
    assert read_decisions(tmp_path / "none.csv") == []


def test_bad_row_names_its_line(tmp_path: Path) -> None:
    p = tmp_path / "d.csv"
    p.write_text("a,b,decision\nx,y,same\nx,z,yes\n", encoding="utf-8")
    with pytest.raises(InputError, match="row 2"):
        read_decisions(p)


def test_missing_columns(tmp_path: Path) -> None:
    p = tmp_path / "d.csv"
    p.write_text("left,right\nx,y\n", encoding="utf-8")
    with pytest.raises(InputError, match="a, b, decision"):
        read_decisions(p)


def test_log_round_trip(tmp_path: Path) -> None:
    p = tmp_path / "d.csv"
    log = DecisionLog(p)
    log.append(Decision("a", "b", "same", note="same stone, two copies", by="DH", when="2026-12-30T20:00:00"))
    log.append(Decision("a", "c", "different"))
    DecisionLog(p).append(Decision("b", "c", "unsure"))  # reopening does not repeat the header
    assert p.read_text(encoding="utf-8").count("decision") == 1
    got = read_decisions(p)
    assert [d.decision for d in got] == ["same", "different", "unsure"]
    assert got[0].note == "same stone, two copies"
    assert {d.pair for d in log.read()} == {("a", "b"), ("a", "c"), ("b", "c")}
