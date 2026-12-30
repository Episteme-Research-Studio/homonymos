"""The settings of the method, with their defaults and limits."""

from __future__ import annotations

from dataclasses import dataclass

from .names import RULES

__all__ = ["DEFAULT", "Settings"]


@dataclass(frozen=True)
class Settings:
    """How names are compared and how scores are banded.

    Attributes:
        rules: ``"classical"`` (join Greek and Latin spellings) or ``"plain"``.
        similar: Jaro-Winkler similarity at or above which two keys count as similar.
        generation: A date gap up to this many years counts neither for nor against.
        lifespan: A date gap above this many years rules out one life.
        likely: Score at or above which a pair is *likely* one person (if it also has the
            same name and the same father's name).
        possible: Score at or above which a pair is worth a look.
        block: Letters of the name key that two records must share to be compared at all.
    """

    rules: str = "classical"
    similar: float = 0.92
    generation: int = 30
    lifespan: int = 80
    likely: int = 8
    possible: int = 4
    block: int = 3

    def __post_init__(self) -> None:
        """Refuse settings that would make the method meaningless."""
        if self.rules not in RULES:
            raise ValueError(f"rules must be one of {', '.join(RULES)}, not {self.rules!r}")
        if not 0 < self.similar <= 1:
            raise ValueError(f"similar must be above 0 and at most 1, not {self.similar}")
        if self.generation < 0:
            raise ValueError(f"generation must be 0 or more years, not {self.generation}")
        if self.lifespan < self.generation:
            raise ValueError(
                f"lifespan ({self.lifespan}) must not be shorter than generation ({self.generation})"
            )
        if self.possible > self.likely:
            raise ValueError(f"possible ({self.possible}) must not be above likely ({self.likely})")
        if self.block < 1:
            raise ValueError(f"block must be at least 1 letter, not {self.block}")


#: The settings used when none are given.
DEFAULT = Settings()
