"""A reconciliation service for OpenRefine (Reconciliation Service API v0.2).

Run ``homonymos serve reference.csv``, then in OpenRefine choose a name column >
Reconcile > Start reconciling > Add standard service, and give
``http://127.0.0.1:8000/reconcile``. Columns for father's name, place, years, role and
source can be sent as properties (``patronym``, ``place``, ``date_from``, ``date_to``,
``role``, ``source``); each candidate's description says why it scored as it did.

The module has two layers. :class:`Index` and :class:`Service` are plain Python that
turn a request path and parameters into a response, and are tested without a network;
:func:`make_server` puts them behind the standard library's HTTP server. The service
listens on this machine only unless another host is given.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Mapping, Sequence
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from . import __version__
from .nameparts import parse_name
from .names import name_key
from .pairs import blocks, core_key, part_blocks
from .records import Record
from .scoring import Band, Score, band, score_pair
from .settings import DEFAULT, Settings

__all__ = [
    "PROPERTIES",
    "TYPE",
    "Index",
    "ReconcileServer",
    "Service",
    "make_server",
    "query_record",
    "serve",
]

#: The properties a query can carry, as (id, label).
PROPERTIES: tuple[tuple[str, str], ...] = (
    ("patronym", "Father's name"),
    ("place", "Place"),
    ("date_from", "Earliest year"),
    ("date_to", "Latest year"),
    ("role", "Role"),
    ("source", "Source"),
)
#: The one entity type the service knows.
TYPE: dict[str, str] = {"id": "person", "name": "Person"}

MAX_BODY = 5_000_000  # bytes; OpenRefine sends batches of ten queries, far below this
DEFAULT_LIMIT = 5
_CALLBACK = re.compile(r"^[A-Za-z_$][\w$.]{0,63}$")  # a JSONP callback must be a plain name

Params = Mapping[str, Sequence[str]]
Response = tuple[int, str, str]  # status, content type, body


def _year(v: object) -> int | None:
    try:
        return int(float(str(v).strip()))
    except (TypeError, ValueError):
        return None


def query_record(q: Mapping[str, Any]) -> Record:
    """Turn one reconciliation query into a record to score.

    Property values may be text or ``{"id": ..., "name": ...}`` objects. A year that
    cannot be read is left out (a query is a search, not a dataset), and years given in
    the wrong order are put in order.
    """
    props: dict[str, str] = {}
    for p in q.get("properties") or []:
        v = p.get("v")
        props[str(p.get("pid"))] = str(
            v.get("name", "") if isinstance(v, dict) else (v if v is not None else "")
        )
    years = [y for y in (_year(props.get("date_from")), _year(props.get("date_to"))) if y is not None]
    return Record(
        id="?query",
        name=str(q.get("query", "")),
        patronym=props.get("patronym", ""),
        place=props.get("place", ""),
        date_from=min(years) if years else None,
        date_to=max(years) if years else None,
        role=props.get("role", ""),
        source=props.get("source", ""),
    )


def _label(r: Record) -> str:
    bits = [r.name]
    if r.patronym:
        bits.append(f"son of {r.patronym}")
    if r.place:
        bits.append(r.place)
    if r.date_from is not None:
        bits.append(str(r.date_from) if r.date_from == r.date_to else f"{r.date_from} to {r.date_to}")
    return ", ".join(bits)


class Index:
    """Reference records, blocked by name key, ready to be matched against queries."""

    def __init__(self, records: Sequence[Record], settings: Settings = DEFAULT) -> None:
        """Index the reference records."""
        self.settings = settings
        self.by_id = {r.id: r for r in records}
        self._blocks = blocks(records, settings)
        self._parts = part_blocks(records, settings) if settings.rules == "classical" else {}

    def __len__(self) -> int:
        """Return how many reference records there are."""
        return len(self.by_id)

    def match(self, q: Mapping[str, Any]) -> list[dict[str, Any]]:
        """Return the best candidates for one query, in the API's result format.

        A candidate is marked ``match`` (OpenRefine then accepts it without asking) only
        if it is the top result, its band is *likely*, and no other candidate is also
        *likely*: two likely namesakes are for a person to tell apart.
        """
        s = self.settings
        qr = query_record(q)
        k = core_key(qr.name, s.rules)
        pool: dict[str, Record] = {}
        if k:
            pool.update((r.id, r) for r in self._blocks.get(k[: s.block], []))
            for part in parse_name(qr.name, s.rules).parts:
                pool.update((r.id, r) for r in self._parts.get(name_key(part, s.rules), []))
        scored: list[tuple[Score, Band, Record]] = []
        for r in pool.values():
            sc = score_pair(qr, r, s)
            if sc is not None:
                scored.append((sc, band(sc, s), r))
        scored.sort(key=lambda x: (-x[0].points, x[2].id))
        likely = sum(b is Band.LIKELY for _, b, _ in scored)
        try:
            limit = max(1, int(q.get("limit") or DEFAULT_LIMIT))
        except (TypeError, ValueError):
            limit = DEFAULT_LIMIT
        return [
            {
                "id": r.id,
                "name": _label(r),
                "type": [TYPE],
                "score": max(0, min(100, sc.points * 10)),
                "match": n == 0 and b is Band.LIKELY and likely == 1,
                "description": f"{b.value} ({sc.points:+d}): {sc.reasons}",
            }
            for n, (sc, b, r) in enumerate(scored[:limit])
        ]


class Service:
    """The service's routes, as a function from (path, parameters) to a response."""

    def __init__(self, index: Index, base: str) -> None:
        """Serve ``index``; ``base`` is the service's public address, used in the manifest."""
        self.index, self.base = index, base

    def manifest(self) -> dict[str, Any]:
        """Return the service manifest that OpenRefine reads first."""
        return {
            "versions": ["0.2"],
            "name": f"Homonymos {__version__}",
            "identifierSpace": "https://epistemeresearchstudio.com/workshop/homonymos/#id",
            "schemaSpace": "https://epistemeresearchstudio.com/workshop/homonymos/#schema",
            "defaultTypes": [TYPE],
            "view": {"url": self.base + "/view/{{id}}"},
            "preview": {"url": self.base + "/view/{{id}}", "width": 420, "height": 160},
            "suggest": {"property": {"service_url": self.base, "service_path": "/suggest/property"}},
        }

    def _json(self, obj: object, params: Params) -> Response:
        body = json.dumps(obj, ensure_ascii=False)
        cb = (params.get("callback") or [""])[0]
        if not cb:
            return 200, "application/json", body
        if not _CALLBACK.match(cb):
            return 400, "text/plain", "callback must be a plain JavaScript name"
        return 200, "application/javascript", f"{cb}({body})"

    def _view(self, rid: str) -> Response:
        r = self.index.by_id.get(rid)
        if r is None:
            return 404, "text/plain", f"no record {rid!r}"
        years = "" if r.date_from is None else f"{r.date_from} to {r.date_to}"
        rows = "".join(
            f"<tr><th>{k}</th><td>{html.escape(v)}</td></tr>"
            for k, v in (
                ("id", r.id),
                ("name", r.name),
                ("father", r.patronym),
                ("place", r.place),
                ("years", years),
                ("role", r.role),
                ("source", r.source),
            )
            if v
        )
        return (
            200,
            "text/html",
            (f"<!doctype html><meta charset=utf-8><table style='font:14px Georgia,serif'>{rows}</table>"),
        )

    def handle(self, path: str, params: Params) -> Response:  # noqa: PLR0911 - a router: one return per route
        """Answer one request.

        Args:
            path: The request path, e.g. ``/reconcile`` or ``/reconcile/view/a01``.
            params: Query-string and form parameters, each a list of values.

        Returns:
            (status, content type, body).
        """
        path = path.rstrip("/")
        if "/view/" in path:
            return self._view(unquote(path.split("/view/", 1)[1]))
        if path.endswith("/suggest/property"):
            prefix = (params.get("prefix") or [""])[0].lower()
            return self._json(
                {
                    "result": [
                        {"id": i, "name": n} for i, n in PROPERTIES if prefix in i or prefix in n.lower()
                    ]
                },
                params,
            )
        if path.endswith("/properties"):
            return self._json(
                {"type": TYPE["id"], "properties": [{"id": i, "name": n} for i, n in PROPERTIES]}, params
            )
        try:
            if "queries" in params:
                batch = json.loads(params["queries"][0])
                if not isinstance(batch, dict):
                    raise TypeError
                return self._json({k: {"result": self.index.match(q)} for k, q in batch.items()}, params)
            if "query" in params:
                raw = params["query"][0]
                q = json.loads(raw) if raw.lstrip().startswith("{") else {"query": raw}
                return self._json({"result": self.index.match(q)}, params)
        except (ValueError, TypeError, AttributeError):
            return 400, "text/plain", "queries must be a JSON object of reconciliation queries"
        return self._json(self.manifest(), params)


class ReconcileServer(ThreadingHTTPServer):
    """An HTTP server that carries its :class:`Service`."""

    daemon_threads = True

    def __init__(self, address: tuple[str, int], records: Sequence[Record], settings: Settings) -> None:
        """Bind to ``address`` and build the service for ``records``."""
        super().__init__(address, _Handler)
        host, port = str(self.server_address[0]), self.server_address[1]
        shown = "127.0.0.1" if host in ("", "0.0.0.0") else host  # noqa: S104 - a display name only
        self.base = f"http://{shown}:{port}/reconcile"
        self.service = Service(Index(records, settings), self.base)


class _Handler(BaseHTTPRequestHandler):
    server: ReconcileServer
    server_version = f"homonymos/{__version__}"

    def log_message(self, format: str, *args: object) -> None:
        """Keep the terminal quiet."""

    def _reply(self, code: int, ctype: str, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        """Answer a GET request."""
        u = urlparse(self.path)
        self._reply(*self.server.service.handle(u.path, parse_qs(u.query)))

    def do_POST(self) -> None:
        """Answer a POST request (OpenRefine sends batches as a form)."""
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if not 0 <= n <= MAX_BODY:
            self.close_connection = True
            self._reply(413, "text/plain", f"request body must be at most {MAX_BODY} bytes")
            return
        u = urlparse(self.path)
        params = parse_qs(u.query)
        params.update(parse_qs(self.rfile.read(n).decode("utf-8", errors="replace")))
        self._reply(*self.server.service.handle(u.path, params))

    def do_OPTIONS(self) -> None:
        """Answer a CORS preflight."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def make_server(
    records: Sequence[Record], settings: Settings = DEFAULT, host: str = "127.0.0.1", port: int = 8000
) -> ReconcileServer:
    """Build (but do not start) the service's HTTP server. Port 0 picks a free port."""
    return ReconcileServer((host, port), records, settings)


def serve(
    records: Sequence[Record], settings: Settings = DEFAULT, host: str = "127.0.0.1", port: int = 8000
) -> None:  # pragma: no cover - runs until interrupted
    """Run the service until interrupted with Ctrl-C."""
    httpd = make_server(records, settings, host, port)
    print(
        f"Homonymos reconciliation service for {len(records)} records at {httpd.base}\n"
        "In OpenRefine: Reconcile > Start reconciling > Add standard service > paste that address.\n"
        "Stop with Ctrl-C.",
        flush=True,
    )
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
