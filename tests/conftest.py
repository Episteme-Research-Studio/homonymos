"""Shared fixtures for the Homonymos test suite."""

from __future__ import annotations

import itertools
import os
from pathlib import Path
from typing import Any

import pytest
from hypothesis import settings

from homonymos import Record, read_records

settings.register_profile("ci", derandomize=True, deadline=None, print_blob=True)
settings.register_profile("dev", deadline=None)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "dev"))


DATA_DIR = Path(__file__).parent / "data"
GOLD = DATA_DIR / "attestations.csv"


@pytest.fixture(scope="session")
def gold_path() -> Path:
    return GOLD


@pytest.fixture(scope="session")
def gold() -> list[Record]:
    return read_records(GOLD)


@pytest.fixture(scope="session")
def gold_truth(gold: list[Record]) -> set[tuple[str, str]]:
    """Pairs that are the same person according to the set's `true_person` column."""
    by: dict[str, list[str]] = {}
    for r in gold:
        by.setdefault(r.extra["true_person"], []).append(r.id)
    return {(a, b) for ids in by.values() for a, b in itertools.combinations(sorted(ids), 2)}


def rec(id: str = "x", name: str = "Dionysios", **kw: Any) -> Record:
    """A record with sensible defaults, for unit tests."""
    return Record(id=id, name=name, **kw)
