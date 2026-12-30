"""Settings validation."""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from homonymos.settings import DEFAULT, Settings


def test_defaults() -> None:
    assert (
        Settings(rules="classical", similar=0.92, generation=30, lifespan=80, likely=8, possible=4, block=3)
        == DEFAULT
    )


def test_is_frozen() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        DEFAULT.likely = 1  # type: ignore[misc]


@pytest.mark.parametrize(
    ("kw", "msg"),
    [
        ({"rules": "byzantine"}, "rules"),
        ({"similar": 1.5}, "similar"),
        ({"similar": 0}, "similar"),
        ({"generation": -1}, "generation"),
        ({"generation": 90, "lifespan": 80}, "lifespan"),
        ({"possible": 9, "likely": 8}, "possible"),
        ({"block": 0}, "block"),
    ],
)
def test_invalid_values_are_refused(kw: dict[str, Any], msg: str) -> None:
    with pytest.raises(ValueError, match=msg):
        Settings(**kw)
