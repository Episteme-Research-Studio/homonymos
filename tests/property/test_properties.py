"""Properties that must hold for any input, checked on thousands of generated cases."""

from __future__ import annotations

import itertools
import random

from hypothesis import given, settings
from hypothesis import strategies as st

from homonymos.decisions import Decision
from homonymos.names import name_key, plain
from homonymos.pairs import candidates, core_key
from homonymos.records import Record
from homonymos.resolve import resolve
from homonymos.scoring import Band, band, score_pair
from homonymos.similarity import jaro_winkler

NAMES = [
    "Dionysios",
    "Διονύσιος",
    "Dionysius",
    "Hermias",
    "Ἑρμίας",
    "Hermeias",
    "Kallias",
    "Apollonios",
    "Apollonius",
    "Aristeides",
    "Aristides",
    "Philon",
    "Φίλων",
    "",
]
text = st.text(max_size=20)
ROMAN = [
    "C. Iulius C. f. Fab. Rufus",
    "C. Iul. Rufus",
    "Γάιος Ἰούλιος Ῥοῦφος",
    "C. Iulius M. f. Rufus",
    "C. Iulius C. l. Rufus",
    "L. Iulius Rufus",
    "Q. Baebius Hispanus",
    "Q. Baebius Hispanus Marcellus Silo",
    "Baebius Hispanus",
    "Paternus",
    "C. Ovinius Paternus",
    "Ti. Cl. Nero",
    "Tib. Claudius Ti. f. Nero",
]
name = st.sampled_from(NAMES) | st.sampled_from(ROMAN) | text
year = st.none() | st.integers(min_value=-800, max_value=600)


@st.composite
def records(draw: st.DrawFn, id: str | None = None) -> Record:
    y1, y2 = draw(year), draw(year)
    if y1 is not None and y2 is not None and y1 > y2:
        y1, y2 = y2, y1
    return Record(
        id=id or draw(st.text(min_size=1, max_size=5)),
        name=draw(name),
        patronym=draw(st.sampled_from(NAMES)),
        place=draw(st.sampled_from(["", "Rhodos", "Kos", "Knidos"])),
        date_from=y1,
        date_to=y2,
        role=draw(st.sampled_from(["", "priest", "prytanis"])),
        source=draw(st.sampled_from(["", "IG XII 1, 46", "SEG 30, 554"])),
    )


@given(text)
def test_plain_is_idempotent_and_ascii(s: str) -> None:
    p = plain(s)
    assert plain(p) == p
    assert all("a" <= c <= "z" for c in p)


@given(text)
def test_key_has_no_doubled_letters(s: str) -> None:
    k = name_key(s)
    assert all(x != y for x, y in itertools.pairwise(k))


@given(text, text)
def test_jaro_winkler_bounds_and_symmetry(a: str, b: str) -> None:
    v = jaro_winkler(a, b)
    assert 0.0 <= v <= 1.0
    assert v == jaro_winkler(b, a)
    if a == b:
        assert v == 1.0


@given(records("a"), records("b"))
@settings(max_examples=2000)
def test_scoring_is_symmetric(a: Record, b: Record) -> None:
    sa, sb = score_pair(a, b), score_pair(b, a)
    assert (sa is None) == (sb is None)
    if sa is not None and sb is not None:
        assert sa.points == sb.points
        assert [e.kind for e in sa.evidence] == [e.kind for e in sb.evidence]
        assert band(sa) is band(sb)


@given(records("a"), records("b"))
def test_points_are_the_sum_of_evidence(a: Record, b: Record) -> None:
    s = score_pair(a, b)
    if s is not None:
        assert s.points == sum(e.points for e in s.evidence)


@given(records("a"), records("b"))
def test_likely_always_rests_on_name_and_father(a: Record, b: Record) -> None:
    s = score_pair(a, b)
    if s is not None and band(s) is Band.LIKELY:
        assert a.patronym
        assert b.patronym
        assert core_key(a.name, "classical") == core_key(b.name, "classical")  # the name proper


@given(st.lists(records(), min_size=0, max_size=12, unique_by=lambda r: r.id))
def test_candidates_are_unique_unordered_pairs(recs: list[Record]) -> None:
    pairs = [frozenset((c.a, c.b)) for c in candidates(recs, minimum=-100)]
    assert len(pairs) == len(set(pairs))
    assert all(len(p) == 2 for p in pairs)


@st.composite
def records_and_decisions(draw: st.DrawFn) -> tuple[list[Record], list[Decision]]:
    n = draw(st.integers(min_value=1, max_value=15))
    recs = [Record(id=f"r{i:02d}", name="Kallias") for i in range(n)]
    ids = [r.id for r in recs]
    pair = st.tuples(
        st.sampled_from(ids), st.sampled_from(ids), st.sampled_from(["same", "different", "unsure"])
    )
    decs = [Decision(a, b, d) for a, b, d in draw(st.lists(pair, max_size=30))]
    return recs, decs


@given(records_and_decisions())
@settings(max_examples=500)
def test_resolution_invariants(case: tuple[list[Record], list[Decision]]) -> None:
    recs, decs = case
    res = resolve(recs, decs)
    person = {x.id: x.person for x in res.assignments}
    assert list(person) == [r.id for r in recs]  # every record once, in order
    last = {d.pair: d.decision for d in decs}
    for (a, b), d in last.items():
        if d == "same":
            assert person[a] == person[b]  # every final 'same' holds
    for c in res.conflicts:
        assert last[(c.a, c.b)] == "different"
        assert person[c.a] == person[c.b]
    numbers = sorted({int(p[1:]) for p in person.values()})
    assert numbers == list(range(1, len(numbers) + 1))  # persons numbered without gaps


@given(records_and_decisions(), st.randoms())
def test_resolution_ignores_decision_order_between_pairs(
    case: tuple[list[Record], list[Decision]], rnd: random.Random
) -> None:
    recs, decs = case
    last = list({d.pair: d for d in decs}.values())  # one decision per pair
    shuffled = last[:]
    rnd.shuffle(shuffled)
    assert resolve(recs, last).assignments == resolve(recs, shuffled).assignments
