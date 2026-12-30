"""The reconciliation logic, without a network: query parsing, matching, routing."""

from __future__ import annotations

import json

import pytest

from homonymos.reconcile import Index, Service, query_record
from homonymos.records import Record
from homonymos.settings import Settings


@pytest.fixture(scope="module")
def service(gold: list[Record]) -> Service:
    return Service(Index(gold, Settings()), base="http://127.0.0.1:8000/reconcile")


Q = {
    "query": "Dionysius",
    "limit": 3,
    "properties": [
        {"pid": "patronym", "v": "Hermias"},
        {"pid": "place", "v": "Rhodes"},
        {"pid": "date_from", "v": "-238"},
    ],
}


class TestQueryRecord:
    def test_properties(self) -> None:
        r = query_record(Q)
        assert (r.name, r.patronym, r.place, r.date_from, r.date_to) == (
            "Dionysius",
            "Hermias",
            "Rhodes",
            -238,
            -238,
        )

    def test_property_given_as_object(self) -> None:
        r = query_record({"query": "K", "properties": [{"pid": "place", "v": {"id": "x", "name": "Kos"}}]})
        assert r.place == "Kos"

    def test_unreadable_year_is_ignored(self) -> None:
        assert (
            query_record({"query": "K", "properties": [{"pid": "date_from", "v": "late"}]}).date_from is None
        )

    def test_reversed_years_are_put_in_order(self) -> None:
        r = query_record(
            {"query": "K", "properties": [{"pid": "date_from", "v": "-100"}, {"pid": "date_to", "v": "-200"}]}
        )
        assert (r.date_from, r.date_to) == (-200, -100)


class TestMatch:
    def test_best_first_with_reasons(self, service: Service) -> None:
        res = service.index.match(Q)
        assert res[0]["id"] in {"a01", "a02", "a03"}
        assert res[0]["score"] >= 80
        assert "same father's name" in res[0]["description"]
        assert len(res) <= 3

    def test_match_only_when_unique_and_likely(self, service: Service) -> None:
        res = service.index.match({"query": "Aristeides", "properties": [{"pid": "patronym", "v": "Philon"}]})
        assert res
        assert not any(r["match"] for r in res)

    def test_unknown_name(self, service: Service) -> None:
        assert service.index.match({"query": "Zzzz"}) == []

    def test_scores_are_clipped(self, service: Service) -> None:
        for r in service.index.match({"query": "Dionysios", "limit": 50}):
            assert 0 <= r["score"] <= 100


class TestRouting:
    def call(self, service: Service, path: str, **params: str) -> tuple[int, str, str]:
        return service.handle(path, {k: [v] for k, v in params.items()})

    def test_manifest(self, service: Service) -> None:
        code, ctype, body = self.call(service, "/reconcile")
        m = json.loads(body)
        assert code == 200
        assert ctype == "application/json"
        assert m["versions"] == ["0.2"]
        assert m["defaultTypes"] == [{"id": "person", "name": "Person"}]
        assert m["view"]["url"].endswith("/view/{{id}}")

    def test_batch(self, service: Service) -> None:
        code, _, body = self.call(
            service, "/reconcile", queries=json.dumps({"q0": Q, "q1": {"query": "Zzzz"}})
        )
        out = json.loads(body)
        assert code == 200
        assert set(out) == {"q0", "q1"}
        assert out["q1"]["result"] == []

    def test_single_query_as_text(self, service: Service) -> None:
        _, _, body = self.call(service, "/reconcile", query="Dionysios")
        assert json.loads(body)["result"]

    def test_bad_json_is_a_400(self, service: Service) -> None:
        code, _, body = self.call(service, "/reconcile", queries="{not json")
        assert code == 400
        assert "queries" in body

    def test_jsonp(self, service: Service) -> None:
        code, ctype, body = self.call(service, "/reconcile", callback="jsonp123")
        assert code == 200
        assert ctype == "application/javascript"
        assert body.startswith("jsonp123({")

    def test_unsafe_callback_is_refused(self, service: Service) -> None:
        code, _, _ = self.call(service, "/reconcile", callback="alert(1)//")
        assert code == 400

    def test_view_escapes_html(self) -> None:
        svc = Service(Index([Record(id="x 1", name="<b>Kallias</b>")], Settings()), base="b")
        code, ctype, body = svc.handle("/reconcile/view/x%201", {})
        assert code == 200
        assert ctype == "text/html"
        assert "&lt;b&gt;Kallias" in body
        assert "<b>Kallias" not in body

    def test_view_unknown(self, service: Service) -> None:
        assert self.call(service, "/reconcile/view/nope")[0] == 404

    def test_suggest_property(self, service: Service) -> None:
        _, _, body = self.call(service, "/reconcile/suggest/property", prefix="fath")
        assert [p["id"] for p in json.loads(body)["result"]] == ["patronym"]

    def test_properties(self, service: Service) -> None:
        _, _, body = self.call(service, "/reconcile/properties")
        assert {p["id"] for p in json.loads(body)["properties"]} >= {"patronym", "place", "date_from"}
