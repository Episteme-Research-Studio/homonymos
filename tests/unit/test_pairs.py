"""Blocking and candidate pairs."""

from __future__ import annotations

from homonymos.pairs import Candidate, blocks, candidates
from homonymos.scoring import Band
from homonymos.settings import Settings
from tests.conftest import rec


def test_blocks_group_by_key_prefix() -> None:
    recs = [rec("a", "Dionysios"), rec("b", "Διονύσιος"), rec("c", "Kallias"), rec("d", "")]
    b = blocks(recs, Settings())
    assert {k: [r.id for r in v] for k, v in b.items()} == {"dio": ["a", "b"], "kal": ["c"]}


def test_records_in_different_blocks_are_never_compared() -> None:
    # Hermias and Ermias are similar, but a different first letter puts them in different blocks
    assert candidates([rec("a", "Hermias"), rec("b", "Ermias")], minimum=-100) == []


def test_candidate_row() -> None:
    (c,) = candidates([rec("a", patronym="Hermias"), rec("b", patronym="Hermias")])
    assert isinstance(c, Candidate)
    assert c.band is Band.LIKELY
    assert c.as_row() == {
        "a": "a",
        "b": "b",
        "score": 8,
        "band": "likely",
        "reasons": "+4 same name (Dionysios); +4 same father's name (Hermias)",
    }


def test_minimum_filters() -> None:
    recs = [rec("a"), rec("b")]  # +4 only
    assert len(candidates(recs)) == 1
    assert candidates(recs, minimum=5) == []


def test_order_is_score_then_ids() -> None:
    recs = [rec("c"), rec("a", patronym="H"), rec("b", patronym="H")]
    got = [(c.a, c.b, c.score.points) for c in candidates(recs, minimum=-100)]
    assert got == [("a", "b", 8), ("c", "a", 4), ("c", "b", 4)]


def test_pair_ids_follow_input_order() -> None:
    (c,) = candidates([rec("z"), rec("a")])
    assert (c.a, c.b) == ("z", "a")
