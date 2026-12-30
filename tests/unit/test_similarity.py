"""Jaro-Winkler similarity."""

from __future__ import annotations

import pytest

from homonymos.similarity import jaro_winkler


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("martha", "marhta", 0.961111),  # Winkler (1990) reference values
        ("dwayne", "duane", 0.84),
        ("dixon", "dicksonx", 0.813333),
        ("abc", "abc", 1.0),
        ("abc", "xyz", 0.0),
        ("", "abc", 0.0),
        ("a", "a", 1.0),
    ],
)
def test_reference_values(a: str, b: str, expected: float) -> None:
    assert jaro_winkler(a, b) == pytest.approx(expected, abs=1e-6)


def test_result_is_rounded_to_six_places() -> None:
    value = jaro_winkler("dionysios", "dionysodoros")
    assert value == round(value, 6)
