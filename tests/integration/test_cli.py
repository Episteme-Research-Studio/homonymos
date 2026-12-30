"""The command line, end to end: real files in, real files out."""

from __future__ import annotations

import csv
import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

from homonymos import __version__
from homonymos.cli import main


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_candidates(gold_path: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "c.csv"
    assert main(["candidates", str(gold_path), "-o", str(out)]) == 0
    got = rows(out)
    assert list(got[0]) == ["a", "b", "score", "band", "reasons"]
    assert len(got) == 26
    assert sum(r["band"] == "likely" for r in got) == 13
    assert "32 attestations, 26 candidate pairs (13 likely, 13 possible)" in capsys.readouterr().err


def test_candidates_to_stdout(gold_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["candidates", str(gold_path)]) == 0
    assert capsys.readouterr().out.startswith("a,b,score,band,reasons")


def test_column_mapping(tmp_path: Path) -> None:
    src = tmp_path / "mine.csv"
    src.write_text("ident,nomen,father\n1,Kallias,Hipponikos\n2,Καλλίας,Ἱππόνικος\n", encoding="utf-8")
    out = tmp_path / "c.csv"
    assert (
        main(
            [
                "candidates",
                str(src),
                "-o",
                str(out),
                "--columns",
                '{"id": "ident", "name": "nomen", "patronym": "father"}',
            ]
        )
        == 0
    )
    assert rows(out)[0]["score"] == "8"  # same name, transliterated (+4); same father's name (+4)


def test_review_then_resolve(
    gold_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cands, decs, persons = tmp_path / "c.csv", tmp_path / "d.csv", tmp_path / "p.csv"
    main(["candidates", str(gold_path), "-o", str(cands)])
    # answer: x (invalid, asked again), s + note, d, then quit
    monkeypatch.setattr(sys, "stdin", io.StringIO("x\ns\nsame stone\nd\n\nq\n"))
    assert main(["review", str(gold_path), str(cands), str(decs), "--by", "DH"]) == 0
    log = rows(decs)
    assert [d["decision"] for d in log] == ["same", "different"]
    assert log[0]["note"] == "same stone"
    assert log[0]["by"] == "DH"
    assert log[0]["when"]
    # a second session skips what is decided
    monkeypatch.setattr(sys, "stdin", io.StringIO("q\n"))
    main(["review", str(gold_path), str(cands), str(decs)])
    assert "24 pairs to decide (2 already decided)" in capsys.readouterr().out
    assert (
        main(
            ["resolve", str(gold_path), str(decs), "-o", str(persons), "--conflicts", str(tmp_path / "x.csv")]
        )
        == 0
    )
    assert len({r["person"] for r in rows(persons)}) == 31


def test_review_handles_end_of_input(
    gold_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cands, decs = tmp_path / "c.csv", tmp_path / "d.csv"
    main(["candidates", str(gold_path), "-o", str(cands)])
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    assert main(["review", str(gold_path), str(cands), str(decs)]) == 0
    assert not decs.exists() or rows(decs) == []


def test_resolve_writes_conflicts(
    gold_path: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    decs = tmp_path / "d.csv"
    decs.write_text("a,b,decision\na14,a16,same\na14,a17,same\na16,a17,different\n", encoding="utf-8")
    conf = tmp_path / "conflicts.csv"
    assert (
        main(["resolve", str(gold_path), str(decs), "-o", str(tmp_path / "p.csv"), "--conflicts", str(conf)])
        == 0
    )
    assert [(r["a"], r["b"]) for r in rows(conf)] == [("a16", "a17")]
    assert "1 conflicts" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("args", "msg"),
    [
        (["candidates", "missing.csv"], "not found"),
        (["candidates", "{gold}", "--columns", "{bad json"], "--columns"),
        (["candidates", "{gold}", "--columns", '{"father": "x"}'], "unknown field"),
        (["candidates", "{gold}", "--lifespan", "10"], "lifespan"),
    ],
)
def test_errors_are_one_line_and_exit_2(
    gold_path: Path, args: list[str], msg: str, capsys: pytest.CaptureFixture[str]
) -> None:
    args = [a.replace("{gold}", str(gold_path)) for a in args]
    assert main(args) == 2
    err = capsys.readouterr().err
    assert err.startswith("homonymos: error:")
    assert msg in err
    assert "Traceback" not in err


def test_installed_entry_point(gold_path: Path) -> None:
    """`python -m homonymos` works as a module, the way users run it."""
    p = subprocess.run(
        [sys.executable, "-m", "homonymos", "candidates", str(gold_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert p.returncode == 0
    assert p.stdout.startswith("a,b,score")


def test_output_is_utf8_on_a_legacy_console(gold_path: Path, tmp_path: Path) -> None:
    """A Windows console with code page 1252 cannot print Greek; the command must not crash."""
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    p = subprocess.run(
        [sys.executable, "-m", "homonymos", "candidates", str(gold_path)],
        capture_output=True,
        env=env,
        check=False,
    )
    assert p.returncode == 0, p.stderr
    assert "Διονύσιος".encode() in p.stdout or b"Dionysios" in p.stdout
