"""A reconciliation service (Reconciliation Service API v0.2) for OpenRefine.

Run `homonymos serve persons.csv`, then in OpenRefine choose a name column >
Reconcile > Start reconciling > Add standard service, and give
http://127.0.0.1:8000/reconcile. Columns for father's name, place, years, role
and source can be passed as properties (patronym, place, date_from, date_to,
role, source); each candidate's description says why it scored as it did.
Only the standard library is used, and the service listens on this machine only
unless --host is changed.
"""
from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import __version__
from .core import Record, Settings, band, name_key, score_pair

PROPS = [("patronym", "Father's name"), ("place", "Place"), ("date_from", "Earliest year"),
         ("date_to", "Latest year"), ("role", "Role"), ("source", "Source")]
TYPE = {"id": "person", "name": "Person"}


def _year(v):
    try:
        return int(float(str(v).strip()))
    except (TypeError, ValueError):
        return None


def query_record(q: dict) -> Record:
    props = {p.get("pid"): (p.get("v") if not isinstance(p.get("v"), dict) else p["v"].get("name", ""))
             for p in q.get("properties", []) or []}
    df, dt = _year(props.get("date_from")), _year(props.get("date_to"))
    df = df if df is not None else dt
    dt = dt if dt is not None else df
    return Record(id="?query", name=str(q.get("query", "")), patronym=str(props.get("patronym") or ""),
                  place=str(props.get("place") or ""), date_from=df, date_to=dt,
                  role=str(props.get("role") or ""), source=str(props.get("source") or ""))


class Index:
    def __init__(self, recs: list[Record], s: Settings):
        self.s, self.recs = s, recs
        self.by_id = {r.id: r for r in recs}
        self.blocks: dict[str, list[Record]] = {}
        for r in recs:
            k = name_key(r.name, s.rules)
            if k:
                self.blocks.setdefault(k[: s.block], []).append(r)

    def match(self, q: dict) -> list[dict]:
        qr = query_record(q)
        k = name_key(qr.name, self.s.rules)
        scored = []
        for r in self.blocks.get(k[: self.s.block], []) if k else []:
            res = score_pair(qr, r, self.s)
            if res is None:
                continue
            pts, items = res
            scored.append((pts, r, items))
        scored.sort(key=lambda x: (-x[0], x[1].id))
        limit = int(q.get("limit") or 5)
        out = []
        for n, (pts, r, items) in enumerate(scored[:limit]):
            unique = len(scored) == 1 or band(scored[1][0], self.s, scored[1][2]) != "likely"
            out.append(dict(
                id=r.id, name=_label(r), type=[TYPE], score=max(0, min(100, pts * 10)),
                match=bool(n == 0 and band(pts, self.s, items) == "likely" and unique),
                description=f"{band(pts, self.s, items)} ({pts:+d}): " + "; ".join(f"{p:+d} {t}" for p, t in items)))
        return out


def _label(r: Record) -> str:
    bits = [r.name]
    if r.patronym:
        bits.append(f"son of {r.patronym}")
    if r.place:
        bits.append(r.place)
    if r.date_from is not None:
        bits.append(str(r.date_from) if r.date_from == r.date_to else f"{r.date_from} to {r.date_to}")
    return ", ".join(bits)


def make_handler(index: Index, base: str):
    manifest = {
        "versions": ["0.2"], "name": f"Homonymos {__version__}",
        "identifierSpace": "https://epistemeresearchstudio.com/workshop/homonymos#id",
        "schemaSpace": "https://epistemeresearchstudio.com/workshop/homonymos#schema",
        "defaultTypes": [TYPE],
        "view": {"url": base + "/view/{{id}}"},
        "preview": {"url": base + "/view/{{id}}", "width": 420, "height": 160},
        "suggest": {"property": {"service_url": base, "service_path": "/suggest/property"}},
    }

    class H(BaseHTTPRequestHandler):
        server_version = f"homonymos/{__version__}"

        def log_message(self, *a):  # quiet
            pass

        def _send(self, body, ctype="application/json", code=200):
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _json(self, obj, params):
            body = json.dumps(obj, ensure_ascii=False)
            cb = (params.get("callback") or [None])[0]
            if cb:  # JSONP, which older OpenRefine versions use
                return self._send(f"{cb}({body})", "application/javascript")
            self._send(body)

        def _route(self, params):
            path = urlparse(self.path).path.rstrip("/")
            if path.endswith("/view") or "/view/" in path:
                rid = path.split("/view/", 1)[-1]
                r = index.by_id.get(rid)
                if not r:
                    return self._send("not found", "text/plain", 404)
                rows = "".join(f"<tr><th>{html.escape(k)}</th><td>{html.escape(str(v))}</td></tr>"
                               for k, v in [("id", r.id), ("name", r.name), ("father", r.patronym),
                                            ("place", r.place), ("years", f"{r.date_from} to {r.date_to}"),
                                            ("role", r.role), ("source", r.source)] if v not in ("", None))
                return self._send(f"<!doctype html><meta charset=utf-8><table style='font:14px Georgia'>{rows}</table>",
                                  "text/html")
            if path.endswith("/suggest/property"):
                prefix = (params.get("prefix") or [""])[0].lower()
                return self._json({"result": [{"id": i, "name": n} for i, n in PROPS
                                              if prefix in i or prefix in n.lower()]}, params)
            if path.endswith("/properties"):
                return self._json({"type": "person", "properties": [{"id": i, "name": n} for i, n in PROPS]}, params)
            if "queries" in params:
                qs = json.loads(params["queries"][0])
                return self._json({k: {"result": index.match(q)} for k, q in qs.items()}, params)
            if "query" in params:
                raw = params["query"][0]
                q = json.loads(raw) if raw.startswith("{") else {"query": raw}
                return self._json({"result": index.match(q)}, params)
            return self._json(manifest, params)

        def do_GET(self):
            self._route(parse_qs(urlparse(self.path).query))

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n).decode("utf-8") if n else ""
            params = parse_qs(urlparse(self.path).query)
            params.update(parse_qs(body))
            self._route(params)

    return H


def serve(recs: list[Record], s: Settings = Settings(), host="127.0.0.1", port=8000):
    base = f"http://{host}:{port}/reconcile"
    httpd = ThreadingHTTPServer((host, port), make_handler(Index(recs, s), base))
    print(f"Homonymos reconciliation service for {len(recs)} records at {base}\n"
          "In OpenRefine: Reconcile > Start reconciling > Add standard service > paste that address.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
