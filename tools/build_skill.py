"""Build the agent skill: copy the package into skills/homonymos/scripts/ and zip the skill.

    python tools/build_skill.py           # sync and write dist/homonymos.skill
    python tools/build_skill.py --check   # exit 1 if the bundled copy differs from src/

The bundled copy is committed so that the skill can be installed straight from the
repository (gh skill install, gemini skills install --path); --check keeps it honest.
"""

from __future__ import annotations

import argparse
import filecmp
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "homonymos"
SKILL = ROOT / "skills" / "homonymos"
BUNDLED = SKILL / "scripts" / "homonymos"
SKIP = {"__pycache__", "py.typed"}


def sources() -> list[Path]:
    return sorted(p for p in SRC.glob("*.py"))


def differs() -> list[str]:
    want = {p.name for p in sources()}
    have = {p.name for p in BUNDLED.glob("*.py")} if BUNDLED.exists() else set()
    out = sorted(want ^ have)
    out += [n for n in sorted(want & have) if not filecmp.cmp(SRC / n, BUNDLED / n, shallow=False)]
    return out


def sync() -> None:
    if BUNDLED.exists():
        shutil.rmtree(BUNDLED)
    BUNDLED.mkdir(parents=True)
    for p in sources():
        shutil.copy2(p, BUNDLED / p.name)


def build(dist: Path) -> Path:
    dist.mkdir(parents=True, exist_ok=True)
    out = dist / "homonymos.skill"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(SKILL.rglob("*")):
            if p.is_file() and not (set(p.parts) & SKIP):
                z.write(p, Path("homonymos") / p.relative_to(SKILL))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="only check that the bundled copy matches src/")
    ap.add_argument("--dist", type=Path, default=ROOT / "dist")
    a = ap.parse_args()
    if a.check:
        bad = differs()
        if bad:
            print("skills/homonymos/scripts/homonymos differs from src/homonymos:", ", ".join(bad))
            print("run: python tools/build_skill.py")
            return 1
        print("bundled copy matches src/homonymos")
        return 0
    sync()
    print(f"wrote {build(a.dist)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
