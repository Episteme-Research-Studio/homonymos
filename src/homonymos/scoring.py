"""Scoring a pair of records.

Each pair is scored by a fixed list of evidence items. Every item has a kind, a number
of points and a sentence that says why, so a score can always be explained in words:

========================================  ======
Evidence                                  Points
========================================  ======
same name as written / two spellings      +4 / +3
one name within the other (2+ parts)      +3
similar names                             +1
one name part shared, nothing else        +1
same praenomen / different praenomen      +1 / -4
same father's name / similar / different  +4 / +1 / -6
same filiation / different filiation      +1 / -6
freeborn (C. f.) and freed (C. l.)        -6
same place / different place              +2 / -1
dates overlap / within one generation     +2 / 0
dates a generation apart / beyond a life  -4 / -8
same role                                 +1
same source                               -6
========================================  ======

Names that are neither the same nor similar, nor one within the other, are not scored
at all. Names are compared without their praenomen, filiation and tribe (see
:mod:`homonymos.nameparts`); the praenomen and the filiation are then evidence of their
own. The filiation counts only where a father's name is not given on both sides.
"""

from __future__ import annotations

from enum import Enum
from typing import NamedTuple

from .nameparts import NameParts, parse_name
from .names import name_key, plain
from .records import Record
from .settings import DEFAULT, Settings
from .similarity import jaro_winkler

__all__ = ["Band", "Evidence", "Kind", "Score", "band", "score_pair"]


class Kind(Enum):
    """The kinds of evidence, one per row of the table above."""

    SAME_NAME = "same name"
    NAME_SPELLINGS = "same name in two spellings"
    NAME_CONTAINED = "one name within the other"
    SIMILAR_NAME = "similar names"
    NAME_PART = "one name part shared"
    SAME_PRAENOMEN = "same praenomen"
    DIFFERENT_PRAENOMEN = "different praenomina"
    SAME_FATHER = "same father's name"
    SIMILAR_FATHER = "similar father's names"
    DIFFERENT_FATHER = "different father's names"
    SAME_FILIATION = "same filiation"
    DIFFERENT_FILIATION = "different filiation"
    DIFFERENT_STATUS = "one freeborn, one freed"
    SAME_PLACE = "same place"
    DIFFERENT_PLACE = "different places"
    DATES_OVERLAP = "dates overlap"
    DATES_WITHIN_LIFE = "dates within one life"
    DATES_GENERATION = "dates a generation or more apart"
    DATES_TOO_FAR = "dates too far apart for one life"
    SAME_ROLE = "same role"
    SAME_SOURCE = "same source"


class Band(str, Enum):
    """What a score means for the reviewer."""

    LIKELY = "likely"
    POSSIBLE = "possible"
    UNLIKELY = "unlikely"


class Evidence(NamedTuple):
    """One item of evidence: its points, its kind, and the sentence that explains it."""

    points: int
    kind: Kind
    text: str

    def __str__(self) -> str:
        """Return the item as written in reasons, e.g. ``+4 same father's name (Hermias)``."""
        return f"{self.points:+d} {self.text}"


class Score(NamedTuple):
    """The score of a pair: total points and the evidence behind them."""

    points: int
    evidence: tuple[Evidence, ...]

    @property
    def reasons(self) -> str:
        """The evidence as one line, e.g. ``+4 same name (Kallias); -6 different father's names (...)``."""
        return "; ".join(str(e) for e in self.evidence)

    def has(self, kind: Kind) -> bool:
        """Return whether the score includes evidence of this kind."""
        return any(e.kind is kind for e in self.evidence)


def _part_keys(n: NameParts, rules: str) -> frozenset[str]:
    return frozenset(k for k in (name_key(p, rules) for p in n.parts) if k)


def _names(a: Record, b: Record, s: Settings) -> Evidence | None:  # noqa: PLR0911 - one return per row of the table
    na, nb = parse_name(a.name, s.rules), parse_name(b.name, s.rules)
    ka, kb = name_key(na.core, s.rules), name_key(nb.core, s.rules)
    if ka and ka == kb:
        if plain(na.core) == plain(nb.core):
            return Evidence(4, Kind.SAME_NAME, f"same name ({na.core})")
        return Evidence(3, Kind.NAME_SPELLINGS, f"same name in two spellings ({na.core} / {nb.core})")
    if not (ka and kb):
        return None
    pa, pb = _part_keys(na, s.rules), _part_keys(nb, s.rules)
    short, long_ = (pa, pb) if len(pa) <= len(pb) else (pb, pa)
    contained = short <= long_ and len(short) < len(long_)
    if contained and len(short) >= 2:
        return Evidence(3, Kind.NAME_CONTAINED, f"one name within the other ({na.core} / {nb.core})")
    if jaro_winkler(ka, kb) >= s.similar:
        return Evidence(1, Kind.SIMILAR_NAME, f"similar names ({na.core} / {nb.core})")
    if contained:
        shared = next(p for p in (na.parts if len(pa) <= len(pb) else nb.parts) if name_key(p, s.rules))
        return Evidence(1, Kind.NAME_PART, f"one name part shared ({shared}), nothing else of the name")
    return None


def _praenomen(a: Record, b: Record, s: Settings) -> Evidence | None:
    pa, pb = parse_name(a.name, s.rules).praenomen, parse_name(b.name, s.rules).praenomen
    if not (pa and pb):
        return None
    if pa == pb:
        return Evidence(1, Kind.SAME_PRAENOMEN, f"same praenomen ({pa}.)")
    return Evidence(
        -4,
        Kind.DIFFERENT_PRAENOMEN,
        f"different praenomina ({pa}. / {pb}.): often brothers, or father and son",
    )


def _filiation(a: Record, b: Record, s: Settings) -> Evidence | None:
    if a.patronym and b.patronym:
        return None  # the father's names themselves are compared
    fa, fb = parse_name(a.name, s.rules).father, parse_name(b.name, s.rules).father
    if not (fa and fb):
        return None
    if fa == fb:
        return Evidence(1, Kind.SAME_FILIATION, f"same filiation ({fa}. f.)")
    return Evidence(-6, Kind.DIFFERENT_FILIATION, f"different filiation ({fa}. f. / {fb}. f.)")


def _status(a: Record, b: Record, s: Settings) -> Evidence | None:
    na, nb = parse_name(a.name, s.rules), parse_name(b.name, s.rules)
    if (na.freed and nb.father) or (nb.freed and na.father):
        return Evidence(
            -6, Kind.DIFFERENT_STATUS, "one freeborn (with a filiation), one freed (with a patron)"
        )
    return None


def _father(a: Record, b: Record, s: Settings) -> Evidence | None:
    if not (a.patronym and b.patronym):
        return None
    pa, pb = name_key(a.patronym, s.rules), name_key(b.patronym, s.rules)
    if pa == pb:
        return Evidence(4, Kind.SAME_FATHER, f"same father's name ({a.patronym})")
    if jaro_winkler(pa, pb) >= s.similar:
        return Evidence(1, Kind.SIMILAR_FATHER, f"similar father's names ({a.patronym} / {b.patronym})")
    return Evidence(-6, Kind.DIFFERENT_FATHER, f"different father's names ({a.patronym} / {b.patronym})")


def _place(a: Record, b: Record, s: Settings) -> Evidence | None:
    if not (a.place and b.place):
        return None
    if name_key(a.place, s.rules) == name_key(b.place, s.rules):
        return Evidence(2, Kind.SAME_PLACE, f"same place ({a.place})")
    return Evidence(-1, Kind.DIFFERENT_PLACE, f"different places ({a.place} / {b.place})")


def _dates(a: Record, b: Record, s: Settings) -> Evidence | None:
    if a.date_from is None or b.date_from is None or a.date_to is None or b.date_to is None:
        return None
    gap = max(a.date_from, b.date_from) - min(a.date_to, b.date_to)
    if gap <= 0:
        return Evidence(2, Kind.DATES_OVERLAP, "dates overlap")
    if gap <= s.generation:
        return Evidence(0, Kind.DATES_WITHIN_LIFE, f"dates {gap} years apart, within one life")
    if gap > s.lifespan:
        return Evidence(-8, Kind.DATES_TOO_FAR, f"dates {gap} years apart, too far for one life")
    return Evidence(-4, Kind.DATES_GENERATION, f"dates {gap} years apart, a generation or more")


def _role(a: Record, b: Record, s: Settings) -> Evidence | None:
    if a.role and b.role and name_key(a.role, "plain") == name_key(b.role, "plain"):
        return Evidence(1, Kind.SAME_ROLE, f"same role ({a.role})")
    return None


def _source(a: Record, b: Record, s: Settings) -> Evidence | None:
    if a.source and b.source and a.source.strip().lower() == b.source.strip().lower():
        return Evidence(
            -6,
            Kind.SAME_SOURCE,
            f"both in the same source ({a.source}): two entries in one text are usually two people",
        )
    return None


_RULES = (_praenomen, _father, _filiation, _status, _place, _dates, _role, _source)


def score_pair(a: Record, b: Record, settings: Settings = DEFAULT) -> Score | None:
    """Score two records as possibly one person.

    Args:
        a: First record.
        b: Second record.
        settings: Method settings.

    Returns:
        The score with its evidence, or ``None`` if the names are neither the same nor
        similar (such pairs are not considered at all).
    """
    first = _names(a, b, settings)
    if first is None:
        return None
    evidence = [first]
    points = first.points
    for rule in _RULES:
        e = rule(a, b, settings)
        if e is not None:
            evidence.append(e)
            points += e.points
    return Score(points, tuple(evidence))


def band(score: Score, settings: Settings = DEFAULT) -> Band:
    """Say what a score means.

    *Likely* needs the score and two pieces of evidence that homonymy cannot fake on its
    own: the same name (not merely a similar one) and the same father's name. Without
    them a pair is at most *possible*, however high its score.

    Args:
        score: A pair's score.
        settings: Method settings (the thresholds).

    Returns:
        The band.
    """
    if score.points >= settings.likely:
        if (score.has(Kind.SAME_NAME) or score.has(Kind.NAME_SPELLINGS)) and score.has(Kind.SAME_FATHER):
            return Band.LIKELY
        return Band.POSSIBLE
    return Band.POSSIBLE if score.points >= settings.possible else Band.UNLIKELY
