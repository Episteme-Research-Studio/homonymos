"""End-to-end test in a real OpenRefine: does OpenRefine's own reconciliation reach the right persons?

The gold set is split in two. The first attestation of each true person becomes the
reference that ``homonymos serve`` offers; the other attestations become an OpenRefine
project, whose name column is reconciled against the service with father's name,
place, years, role and source sent as properties, exactly as a user would set it up in
the Reconcile dialog. The script then reads OpenRefine's judgements back and scores
them against the known truth.

It starts OpenRefine (headless) and the service itself, and stops both at the end.

    python tests/openrefine/run_openrefine.py --refine /path/to/openrefine-3.10.1

Exit status 0 if every automatic match is right and every query's true person is
among OpenRefine's candidates; 1 otherwise.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

GOLD = Path(__file__).resolve().parents[1] / "data" / "attestations.csv"
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
PROPS = ["patronym", "place", "date_from", "date_to", "role", "source"]


def http(url: str, data: bytes | None = None, headers: dict[str, str] | None = None) -> bytes:
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with NO_PROXY.open(req, timeout=60) as r:
        body: bytes = r.read()
        return body


def wait(url: str, seconds: int) -> None:
    end = time.time() + seconds
    while time.time() < end:
        try:
            http(url)
            return
        except OSError:
            time.sleep(1)
    raise SystemExit(f"{url} did not answer within {seconds} s")


def split_gold(tmp: Path) -> tuple[Path, Path, dict[str, str]]:
    with GOLD.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    first: dict[str, str] = {}
    ref, qry = [], []
    for r in rows:
        if r["true_person"] in first:
            qry.append(r)
        else:
            first[r["true_person"]] = r["id"]
            ref.append(r)
    expected = {r["id"]: first[r["true_person"]] for r in qry}
    paths = []
    for name, part in (("reference", ref), ("queries", qry)):
        p = tmp / f"{name}.csv"
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(part)
        paths.append(p)
    return paths[0], paths[1], expected


def multipart(fields: dict[str, str], file_field: str, path: Path) -> tuple[bytes, str]:
    b = uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        out.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    out.append(
        f'--{b}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{path.name}"\r\n'
        "Content-Type: text/csv\r\n\r\n".encode()
        + path.read_bytes()
        + b"\r\n"
    )
    out.append(f"--{b}--\r\n".encode())
    return b"".join(out), f"multipart/form-data; boundary={b}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--refine", required=True, help="unpacked OpenRefine directory (with the 'refine' script)"
    )
    ap.add_argument("--refine-port", type=int, default=3333)
    ap.add_argument("--service-port", type=int, default=8765)
    a = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="hm-openrefine-"))
    reference, queries, expected = split_gold(tmp)
    service = f"http://127.0.0.1:{a.service_port}/reconcile"
    refine = f"http://127.0.0.1:{a.refine_port}"
    env = {k: v for k, v in os.environ.items() if k not in ("JAVA_TOOL_OPTIONS",)}
    env["REFINE_MIN_MEMORY"] = env["REFINE_MEMORY"] = "1200M"
    procs = [
        subprocess.Popen(
            [sys.executable, "-m", "homonymos", "serve", str(reference), "--port", str(a.service_port)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ),
        subprocess.Popen(
            [
                str(Path(a.refine) / "refine"),
                "-i",
                "127.0.0.1",
                "-p",
                str(a.refine_port),
                "-d",
                str(tmp / "workspace"),
                "-x",
                "refine.headless=true",
            ],
            stdout=(tmp / "refine.log").open("w"),
            stderr=subprocess.STDOUT,
            env=env,
        ),
    ]
    try:
        wait(service, 30)
        t0 = time.time()
        wait(refine + "/command/core/get-version", 150)
        version = json.loads(http(refine + "/command/core/get-version"))["version"]
        print(f"OpenRefine {version} up in {time.time() - t0:.0f} s; Homonymos service at {service}")

        def token() -> str:
            return str(json.loads(http(refine + "/command/core/get-csrf-token"))["token"])

        opts = json.dumps(
            {
                "separator": ",",
                "headerLines": 1,
                "guessCellValueTypes": False,
                "processQuotes": True,
                "encoding": "UTF-8",
            }
        )
        body, ctype = multipart(
            {"project-name": "homonymos-e2e", "format": "text/line-based/*sv", "options": opts},
            "project-file",
            queries,
        )
        req = urllib.request.Request(
            f"{refine}/command/core/create-project-from-upload?csrf_token={token()}",
            data=body,
            headers={"Content-Type": ctype},
        )
        with NO_PROXY.open(req, timeout=60) as r:
            project = urllib.parse.parse_qs(urllib.parse.urlparse(r.url).query)["project"][0]
        print(f"project {project} created from {queries.name} ({len(expected)} rows)")

        manifest = json.loads(http(service))
        config = {
            "mode": "standard-service",
            "service": service,
            "identifierSpace": manifest["identifierSpace"],
            "schemaSpace": manifest["schemaSpace"],
            "type": {"id": "person", "name": "Person"},
            "autoMatch": True,
            "batchSize": 10,
            "limit": 5,
            "columnDetails": [{"column": p, "propertyName": p, "propertyID": p} for p in PROPS],
        }
        form = urllib.parse.urlencode(
            {
                "columnName": "name",
                "config": json.dumps(config),
                "engine": json.dumps({"facets": [], "mode": "row-based"}),
            }
        ).encode()
        out = json.loads(
            http(
                f"{refine}/command/core/reconcile?project={project}&csrf_token={token()}",
                form,
                {"Content-Type": "application/x-www-form-urlencoded"},
            )
        )
        if out.get("code") not in ("ok", "pending"):
            raise SystemExit(f"OpenRefine refused the reconcile request: {out}")
        for _ in range(120):
            procs_now = json.loads(http(f"{refine}/command/core/get-processes?project={project}"))[
                "processes"
            ]
            if not procs_now:
                break
            time.sleep(0.5)

        models = json.loads(http(f"{refine}/command/core/get-models?project={project}"))
        col = {c["name"]: c["cellIndex"] for c in models["columnModel"]["columns"]}
        got = json.loads(http(f"{refine}/command/core/get-rows?project={project}&start=0&limit=1000"))
        rows = got["rows"]
        pool = (got.get("pool") or {}).get("recons", {})  # OpenRefine keeps recon results in a pool
        auto_right = auto_wrong = among = top = 0
        print(f"\n{'query':6} {'name':14} {'judgement':10} {'match':6} {'top':6} {'truth':6} candidates")
        for row in rows:
            cells = row["cells"]
            qid, name = cells[col["id"]]["v"], cells[col["name"]]["v"]
            recon = cells[col["name"]].get("r") or {}
            if isinstance(recon, str):
                recon = pool.get(recon, {})
            cands = [c["id"] for c in recon.get("c", [])]
            match = (recon.get("m") or {}).get("id", "")
            truth = expected[qid]
            if match and not cands:  # OpenRefine keeps no candidate list once a cell is matched
                cands = [match]
            if recon.get("j") == "matched":
                auto_right += match == truth
                auto_wrong += match != truth
            among += truth in cands
            top += bool(cands) and cands[0] == truth
            print(
                f"{qid:6} {name[:14]:14} {recon.get('j', '-'):10} {match or '-':6} "
                f"{(cands or ['-'])[0]:6} {truth:6} {', '.join(cands)}"
            )
        n = len(rows)
        print(f"\n{n} queries reconciled by OpenRefine {version}")
        print(f"  matched automatically: {auto_right + auto_wrong} ({auto_right} right, {auto_wrong} wrong)")
        print(f"  true person ranked first: {top} of {n}")
        print(f"  true person among the candidates: {among} of {n}")
        return 0 if auto_wrong == 0 and among == n else 1
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                p.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
