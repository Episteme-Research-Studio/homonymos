"""The method against the gold set: 32 invented attestations whose true persons are known."""

from __future__ import annotations

from homonymos import Band, Decision, candidates, resolve
from homonymos.records import Record


def test_every_likely_pair_is_true_except_the_planted_trap(
    gold: list[Record], gold_truth: set[tuple[str, str]]
) -> None:
    found = candidates(gold, minimum=-100)
    likely = {tuple(sorted((c.a, c.b))) for c in found if c.band is Band.LIKELY}
    # a16 and a17 are two men named Aristeides son of Philon in one list. Against a14 and a15
    # they cannot be told apart, so both look likely; the same-source rule keeps a16/a17 apart,
    # and resolve() reports the conflict if a reviewer joins both to a14 (test below).
    assert likely - gold_truth == {("a14", "a17"), ("a15", "a17")}


def test_every_true_pair_is_put_to_the_reviewer(gold: list[Record], gold_truth: set[tuple[str, str]]) -> None:
    flagged = {tuple(sorted((c.a, c.b))) for c in candidates(gold)}
    assert gold_truth <= flagged, sorted(gold_truth - flagged)


def test_accepting_the_truth_rebuilds_the_persons(
    gold: list[Record], gold_truth: set[tuple[str, str]]
) -> None:
    res = resolve(gold, [Decision(a, b, "same") for a, b in sorted(gold_truth)])
    assert res.persons == len({r.extra["true_person"] for r in gold})
    assert not res.conflicts


def test_indistinguishable_namesakes_surface_as_conflict(gold: list[Record]) -> None:
    res = resolve(
        gold,
        [Decision("a14", "a16", "same"), Decision("a14", "a17", "same"), Decision("a16", "a17", "different")],
    )
    assert [(c.a, c.b) for c in res.conflicts] == [("a16", "a17")]
