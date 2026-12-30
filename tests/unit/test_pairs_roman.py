"""Blocking by name part: a short form meets its long form even when they begin differently."""

from __future__ import annotations

from homonymos.pairs import candidates
from tests.conftest import rec


def test_pairs_meet_through_a_shared_part() -> None:
    recs = [rec("a", "Q. Baebius Hispanus", role="s"), rec("b", "Calvisius Baebius Hispanus Silo", role="s")]
    (c,) = candidates(recs)
    assert (c.a, c.b) == ("a", "b")


def test_each_pair_once_however_many_blocks_it_shares() -> None:
    recs = [rec("a", "C. Iulius Rufus Celer", role="s"), rec("b", "C. Iulius Rufus Celer", role="s")]
    assert len(candidates(recs, minimum=-100)) == 1
