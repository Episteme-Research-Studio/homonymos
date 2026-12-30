"""The reconciliation service over real HTTP, the way OpenRefine calls it."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator

import pytest

from homonymos.reconcile import make_server
from homonymos.records import Record
from homonymos.settings import Settings


@pytest.fixture(scope="module")
def base(gold: list[Record]) -> Iterator[str]:
    import threading

    httpd = make_server(gold, Settings(), "127.0.0.1", 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}/reconcile"
    httpd.shutdown()
    httpd.server_close()


def get(url: str) -> tuple[int, dict[str, str], bytes]:
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        with e:
            return e.code, dict(e.headers), e.read()


def test_manifest_and_cors(base: str) -> None:
    code, headers, body = get(base)
    assert code == 200
    assert headers["Access-Control-Allow-Origin"] == "*"
    assert json.loads(body)["versions"] == ["0.2"]
    assert json.loads(body)["view"]["url"].startswith(base)


def test_post_batch_as_openrefine_sends_it(base: str) -> None:
    q = {
        "q0": {
            "query": "Dionysius",
            "type": "person",
            "limit": 3,
            "properties": [{"pid": "patronym", "v": "Hermias"}],
        }
    }
    data = urllib.parse.urlencode({"queries": json.dumps(q)}).encode()
    with urllib.request.urlopen(base, data=data) as r:
        res = json.load(r)["q0"]["result"]
    assert res
    assert res[0]["type"] == [{"id": "person", "name": "Person"}]


def test_get_batch(base: str) -> None:
    q = urllib.parse.quote(json.dumps({"q0": {"query": "Hermias"}}))
    code, _, body = get(f"{base}?queries={q}")
    assert code == 200
    assert "q0" in json.loads(body)


def test_preview_page(base: str) -> None:
    code, headers, body = get(base + "/view/a01")
    assert code == 200
    assert headers["Content-Type"].startswith("text/html")
    assert b"Dionysios" in body


def test_oversized_body_is_refused(base: str) -> None:
    import http.client

    u = urllib.parse.urlparse(base)
    conn = http.client.HTTPConnection(u.hostname or "", u.port, timeout=5)
    try:
        conn.putrequest("POST", u.path)
        conn.putheader("Content-Length", str(50_000_000))
        conn.endheaders()
        assert conn.getresponse().status == 413
    finally:
        conn.close()


def test_bad_content_length_is_refused(base: str) -> None:
    import http.client

    u = urllib.parse.urlparse(base)
    conn = http.client.HTTPConnection(u.hostname or "", u.port, timeout=5)
    try:
        conn.putrequest("POST", u.path)
        conn.putheader("Content-Length", "lots")
        conn.endheaders()
        assert conn.getresponse().status == 413
    finally:
        conn.close()


def test_cors_preflight(base: str) -> None:
    req = urllib.request.Request(base, method="OPTIONS")
    with urllib.request.urlopen(req) as r:
        assert r.status == 204
        assert "POST" in r.headers["Access-Control-Allow-Methods"]
