"""Building persons from decisions."""

from __future__ import annotations

from homonymos.decisions import Decision
from homonymos.records import Record
from homonymos.resolve import UnionFind, resolve
from tests.conftest import rec


def recs(*ids: str) -> list[Record]:
    return [rec(i) for i in ids]


class TestUnionFind:
    def test_smaller_id_is_root(self) -> None:
        uf = UnionFind(["b", "a", "c"])
        uf.union("b", "c")
        uf.union("c", "a")
        assert uf.find("b") == uf.find("c") == "a"

    def test_groups(self) -> None:
        uf = UnionFind(["a", "b", "c"])
        uf.union("a", "b")
        assert uf.groups() == {"a": ["a", "b"], "c": ["c"]}


def test_no_decisions_means_one_person_each() -> None:
    res = resolve(recs("a", "b"), [])
    assert [(x.id, x.person) for x in res.assignments] == [("a", "P00001"), ("b", "P00002")]
    assert res.conflicts == []
    assert res.ignored == []


def test_chain_of_same() -> None:
    res = resolve(recs("a", "b", "c"), [Decision("a", "b", "same"), Decision("b", "c", "same")])
    assert {x.person for x in res.assignments} == {"P00001"}


def test_last_decision_on_a_pair_counts() -> None:
    res = resolve(recs("a", "b"), [Decision("a", "b", "same"), Decision("b", "a", "unsure")])
    assert len({x.person for x in res.assignments}) == 2


def test_conflict_is_reported() -> None:
    d = [Decision("a", "b", "same"), Decision("b", "c", "same"), Decision("a", "c", "different")]
    res = resolve(recs("a", "b", "c"), d)
    assert [(c.a, c.b, c.person) for c in res.conflicts] == [("a", "c", "P00001")]


def test_person_numbers_follow_input_order() -> None:
    res = resolve(recs("c", "a", "b"), [Decision("a", "b", "same")])
    assert {x.id: x.person for x in res.assignments} == {"c": "P00001", "a": "P00002", "b": "P00002"}


def test_decisions_on_unknown_ids_are_ignored_and_listed() -> None:
    res = resolve(recs("a"), [Decision("a", "zz", "same")])
    assert res.ignored == [Decision("a", "zz", "same")]


def test_counts() -> None:
    res = resolve(recs("a", "b", "c"), [Decision("a", "b", "same")])
    assert res.persons == 2
