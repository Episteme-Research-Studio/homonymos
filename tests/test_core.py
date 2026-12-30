"""Tests for the Homonymos core. Run: python -m pytest tests"""
import csv
import itertools
import json
import pathlib
import subprocess
import sys
import threading
import urllib.parse
import urllib.request

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from homonymos import Settings, candidates, jaro_winkler, name_key, read_records, resolve  # noqa: E402

DATA = pathlib.Path(__file__).parent / "data" / "attestations.csv"


@pytest.mark.parametrize("a,b", [
    ("Dionysios", "Διονύσιος"), ("Dionysios", "Dionysius"), ("Apollonios", "Apollonius"),
    ("Philippos", "Philippus"), ("Kallikrates", "Kallicrates"), ("Artemidoros", "Ἀρτεμίδωρος"),
    ("Hermias", "Ἑρμίας"), ("Kaunos", "Caunus"), ("Aristeides", "Aristides"), ("Rhodos", "Ῥόδος"),
])
def test_spellings_meet(a, b):
    assert name_key(a) == name_key(b)


@pytest.mark.parametrize("a,b", [("Dionysios", "Dionysodoros"), ("Theodotos", "Theodoros"),
                                 ("Apollonios", "Apollodoros")])
def test_different_names_stay_apart(a, b):
    assert name_key(a) != name_key(b)


def test_plain_rules_do_not_merge_latin_endings():
    assert name_key("Novak", "plain") != name_key("Novakus", "plain")
    assert name_key("Nováková", "plain") == name_key("Novakova", "plain")


@pytest.mark.parametrize("a,b,expected", [("martha", "marhta", 0.961111), ("dwayne", "duane", 0.84),
                                          ("dixon", "dicksonx", 0.813333)])
def test_jaro_winkler_reference_values(a, b, expected):
    assert jaro_winkler(a, b) == pytest.approx(expected, abs=1e-6)


def truth_pairs(recs):
    by = {}
    for r in recs:
        by.setdefault(r.extra["true_person"], []).append(r.id)
    return {tuple(sorted(p)) for ids in by.values() for p in itertools.combinations(ids, 2)}


def test_gold_set():
    recs = read_records(str(DATA))
    truth = truth_pairs(recs)
    found = candidates(recs, Settings(), minimum=-100)
    likely = {tuple(sorted((c["a"], c["b"]))) for c in found if c["band"] == "likely"}
    flagged = {tuple(sorted((c["a"], c["b"]))) for c in found if c["band"] in ("likely", "possible")}
    # Every 'likely' pair is a true pair, and every true pair is at least flagged for review.
    # The exception is built into the set on purpose: a16 and a17 are two men named
    # Aristeides son of Philon in one list. Against a14 and a15 they are indistinguishable,
    # so both look likely; the same-source rule keeps a16/a17 apart, and resolve() reports
    # a conflict if a reviewer joins both to a14 (see test_indistinguishable_namesakes).
    expected_false = {("a14", "a17"), ("a15", "a17")}
    assert likely - truth == expected_false, sorted(likely - truth)
    assert truth <= flagged, sorted(truth - flagged)


def test_resolve_and_conflicts():
    recs = read_records(str(DATA))
    dec = [dict(a="a01", b="a02", decision="same"), dict(a="a02", b="a03", decision="same"),
           dict(a="a01", b="a03", decision="different"), dict(a="a09", b="a10", decision="same"),
           dict(a="a09", b="a10", decision="unsure")]   # the last decision on a pair counts
    assign, conflicts = resolve(recs, dec)
    person = {x["id"]: x["person"] for x in assign}
    assert person["a01"] == person["a02"] == person["a03"]
    assert person["a09"] != person["a10"]
    assert [(c["a"], c["b"]) for c in conflicts] == [("a01", "a03")]
    assert person["a01"] == "P00001"


def test_cli_round_trip(tmp_path):
    out = tmp_path / "c.csv"
    subprocess.run([sys.executable, "-m", "homonymos.cli", "candidates", str(DATA), "-o", str(out)],
                   check=True, env={"PYTHONPATH": str(DATA.parents[2] / "src")})
    rows = list(csv.DictReader(open(out)))
    assert rows and {"a", "b", "score", "band", "reasons"} <= set(rows[0])


def test_reconciliation_service():
    from http.server import ThreadingHTTPServer
    from homonymos.reconcile import Index, make_handler
    recs = read_records(str(DATA))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(Index(recs, Settings()), "http://x/reconcile"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}/reconcile"
    manifest = json.load(urllib.request.urlopen(base))
    assert manifest["versions"] == ["0.2"] and manifest["defaultTypes"][0]["id"] == "person"
    q = {"q0": {"query": "Dionysius", "limit": 3,
                "properties": [{"pid": "patronym", "v": "Hermias"}, {"pid": "place", "v": "Rhodes"},
                               {"pid": "date_from", "v": "-238"}]}}
    body = urllib.parse.urlencode({"queries": json.dumps(q)}).encode()
    res = json.load(urllib.request.urlopen(base, data=body))["q0"]["result"]
    assert res[0]["id"] in {"a01", "a02", "a03"} and res[0]["score"] >= 80
    assert "same father's name" in res[0]["description"]
    httpd.shutdown()


def test_indistinguishable_namesakes_surface_as_conflict():
    recs = read_records(str(DATA))
    dec = [dict(a="a14", b="a16", decision="same"), dict(a="a14", b="a17", decision="same"),
           dict(a="a16", b="a17", decision="different")]
    _, conflicts = resolve(recs, dec)
    assert [(c["a"], c["b"]) for c in conflicts] == [("a16", "a17")]
