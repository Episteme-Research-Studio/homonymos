"""The agent skill: valid by the Agent Skills specification, in step with src/, and working."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "homonymos"
sys.path.insert(0, str(ROOT / "tools"))
import build_skill  # noqa: E402


def frontmatter() -> dict[str, str]:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must start with YAML frontmatter"
    out: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if line and not line.startswith(" "):
            k, _, v = line.partition(":")
            out[k.strip()] = v.strip()
    return out


def test_frontmatter_follows_the_specification() -> None:
    fm = frontmatter()
    assert set(fm) <= {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fm["name"])
    assert len(fm["name"]) <= 64
    assert fm["name"] == SKILL.name  # must match the folder
    assert 0 < len(fm["description"]) <= 1024
    assert 0 < len(fm["compatibility"]) <= 500


def test_metadata_version_matches_the_package() -> None:
    from homonymos import __version__

    assert f'version: "{__version__}"' in (SKILL / "SKILL.md").read_text(encoding="utf-8")


def test_body_is_within_the_recommended_size() -> None:
    assert len((SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines()) < 500


def test_referenced_files_exist() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for ref in re.findall(r"\]\(([^)#]+)\)", text):
        if not ref.startswith("http"):
            assert (SKILL / ref).exists(), ref
    assert (SKILL / "scripts" / "hm.py").exists()


@pytest.mark.skipif(shutil.which("skills-ref") is None, reason="skills-ref not installed")
def test_reference_validator() -> None:
    p = subprocess.run(
        ["skills-ref", "validate", str(SKILL)], capture_output=True, text=True, encoding="utf-8", check=False
    )
    assert p.returncode == 0, p.stdout + p.stderr


def test_bundled_package_matches_src() -> None:
    assert build_skill.differs() == [], "run: python tools/build_skill.py"


def test_bundled_script_runs_without_the_installed_package(gold_path: Path, tmp_path: Path) -> None:
    """Run as an agent would: a plain interpreter, the skill folder only, no install."""
    p = subprocess.run(
        [sys.executable, "-I", "scripts/hm.py", "candidates", str(gold_path)],
        cwd=SKILL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert p.returncode == 0, p.stderr
    assert p.stdout.startswith("a,b,score,band,reasons")
    assert "13 likely, 13 possible" in p.stderr


def test_package_archive(tmp_path: Path) -> None:
    out = build_skill.build(tmp_path)
    names = zipfile.ZipFile(out).namelist()
    assert "homonymos/SKILL.md" in names
    assert "homonymos/scripts/homonymos/cli.py" in names
    assert not any("__pycache__" in n for n in names)
