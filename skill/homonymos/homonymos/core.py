"""Homonymos core: are these attestations the same person?

The method is deliberately simple and fully stated, so that every score can be
explained in words and reproduced by hand (and by the R port, which follows this
file rule for rule):

1. Each name is reduced to a *key*: accents removed, Greek transliterated, and,
   with the "classical" rules, Greek and Latin spellings of one name brought
   together (Dionysios / Dionysius / Διονύσιος).
2. Records are compared only within a *block* (the first three letters of the
   name key), so that large tables stay tractable.
3. Each pair is scored by a short list of *evidence items*, each worth a fixed
   number of points and each carrying a sentence that says why.
4. A person decides. Decisions are logged with a reason; persons are built from
   the decisions alone, and contradictions are reported.
"""
from __future__ import annotations

import csv
import unicodedata
from functools import lru_cache
from dataclasses import dataclass, field

# ---------------------------------------------------------------- names

GREEK = [  # two-letter combinations first
    ("γγ", "ng"), ("γκ", "nk"), ("γξ", "nx"), ("γχ", "nch"), ("ου", "ou"),
    ("α", "a"), ("β", "b"), ("γ", "g"), ("δ", "d"), ("ε", "e"), ("ζ", "z"),
    ("η", "e"), ("θ", "th"), ("ι", "i"), ("κ", "k"), ("λ", "l"), ("μ", "m"),
    ("ν", "n"), ("ξ", "x"), ("ο", "o"), ("π", "p"), ("ρ", "r"), ("σ", "s"),
    ("ς", "s"), ("τ", "t"), ("υ", "y"), ("φ", "ph"), ("χ", "ch"), ("ψ", "ps"),
    ("ω", "o"),
]

# Latin endings brought to their Greek forms, longest first.
ENDINGS = [("ius", "ios"), ("us", "os"), ("um", "on")]

# Letter groups merged for the key, in this order.
MERGES = [("ph", "f"), ("th", "t"), ("ch", "k"), ("rh", "r"), ("c", "k"),
          ("y", "i"), ("ae", "ai"), ("oe", "oi"), ("ou", "u"), ("ei", "i"), ("j", "i")]


ROUGH = "\u0314"   # combining reversed comma: the Greek rough breathing


def _rough(word: str) -> str:
    """Write a rough breathing as h: Ἑρμίας > hερμιας, ῥόδος > rhοδος."""
    d = unicodedata.normalize("NFD", word)
    head = d[:4]
    if ROUGH not in head:
        return d
    base = "".join(ch for ch in head if not unicodedata.combining(ch))[:1].lower()
    return ("r" + "h" + d[1:]) if base == "ρ" else ("h" + d)


@lru_cache(maxsize=None)
def plain(text: str) -> str:
    """Lower case, accents removed, Greek transliterated (rough breathing as h),
    letters a-z only."""
    s = " ".join(_rough(w) for w in (text or "").split())
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    for g, l in GREEK:
        s = s.replace(g, l)
    return "".join(ch for ch in s if "a" <= ch <= "z")


@lru_cache(maxsize=None)
def name_key(text: str, rules: str = "classical") -> str:
    """The comparison key of a name. 'plain' rules only fold case, accents,
    Greek letters and doubled letters; 'classical' also joins Greek and Latin
    spellings of the same name."""
    s = plain(text)
    if rules == "classical":
        for end, rep in ENDINGS:
            if s.endswith(end) and len(s) > len(end) + 2:
                s = s[: -len(end)] + rep
                break
        for a, b in MERGES:
            s = s.replace(a, b)
    out = []
    for ch in s:  # collapse doubled letters
        if not out or out[-1] != ch:
            out.append(ch)
    return "".join(out)


@lru_cache(maxsize=1_000_000)
def jaro_winkler(a: str, b: str) -> float:
    """Jaro-Winkler similarity (prefix scale 0.1, prefix up to 4)."""
    if a == b:
        return 1.0
    la, lb = len(a), len(b)
    if not la or not lb:
        return 0.0
    window = max(la, lb) // 2 - 1
    if window < 0:
        window = 0
    ma, mb = [False] * la, [False] * lb
    matches = 0
    for i in range(la):
        lo, hi = max(0, i - window), min(i + window + 1, lb)
        for j in range(lo, hi):
            if not mb[j] and a[i] == b[j]:
                ma[i] = mb[j] = True
                matches += 1
                break
    if not matches:
        return 0.0
    ta = [a[i] for i in range(la) if ma[i]]
    tb = [b[j] for j in range(lb) if mb[j]]
    trans = sum(1 for x, y in zip(ta, tb) if x != y) / 2
    jaro = (matches / la + matches / lb + (matches - trans) / matches) / 3
    prefix = 0
    for x, y in zip(a[:4], b[:4]):
        if x != y:
            break
        prefix += 1
    return round(jaro + prefix * 0.1 * (1 - jaro), 6)


# ---------------------------------------------------------------- records

FIELDS = ["id", "name", "patronym", "place", "date_from", "date_to", "role", "source"]


@dataclass
class Record:
    id: str
    name: str
    patronym: str = ""
    place: str = ""
    date_from: int | None = None
    date_to: int | None = None
    role: str = ""
    source: str = ""
    extra: dict = field(default_factory=dict)


def _year(v) -> int | None:
    v = (str(v) if v is not None else "").strip()
    if not v:
        return None
    try:
        return int(float(v))
    except ValueError:
        return None


def read_records(path: str, columns: dict | None = None) -> list[Record]:
    """Read a CSV. `columns` maps Homonymos field names to the file's own
    column names, e.g. {"patronym": "father"}. Years: integers, BC negative."""
    columns = {f: f for f in FIELDS} | (columns or {})
    recs = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for i, row in enumerate(csv.DictReader(fh), 1):
            g = lambda f: (row.get(columns[f]) or "").strip()  # noqa: E731
            df, dt = _year(g("date_from")), _year(g("date_to"))
            if df is None and dt is not None:
                df = dt
            if dt is None and df is not None:
                dt = df
            used = set(columns.values())
            recs.append(Record(id=g("id") or f"r{i}", name=g("name"), patronym=g("patronym"),
                               place=g("place"), date_from=df, date_to=dt, role=g("role"),
                               source=g("source"),
                               extra={k: v for k, v in row.items() if k not in used}))
    return recs


# ---------------------------------------------------------------- scoring

@dataclass
class Settings:
    rules: str = "classical"
    similar: float = 0.92      # Jaro-Winkler threshold for "similar"
    generation: int = 30       # a gap this small says nothing either way
    lifespan: int = 80         # a gap larger than this rules out one life
    likely: int = 8            # score at or above: likely the same person
    possible: int = 4          # score at or above: worth a look
    block: int = 3             # letters of the name key used for blocking


def score_pair(a: Record, b: Record, s: Settings = Settings()):
    """Return (points, [(points, reason), ...]) or None if the names differ."""
    ka, kb = name_key(a.name, s.rules), name_key(b.name, s.rules)
    items = []
    if ka and ka == kb:
        if plain(a.name) == plain(b.name):
            items.append((4, f"same name ({a.name})"))
        else:
            items.append((3, f"same name in two spellings ({a.name} / {b.name})"))
    elif ka and kb and jaro_winkler(ka, kb) >= s.similar:
        items.append((1, f"similar names ({a.name} / {b.name})"))
    else:
        return None

    if a.patronym and b.patronym:
        pa, pb = name_key(a.patronym, s.rules), name_key(b.patronym, s.rules)
        if pa == pb:
            items.append((4, f"same father's name ({a.patronym})"))
        elif jaro_winkler(pa, pb) >= s.similar:
            items.append((1, f"similar father's names ({a.patronym} / {b.patronym})"))
        else:
            items.append((-6, f"different father's names ({a.patronym} / {b.patronym})"))

    if a.place and b.place:
        if name_key(a.place, s.rules) == name_key(b.place, s.rules):
            items.append((2, f"same place ({a.place})"))
        else:
            items.append((-1, f"different places ({a.place} / {b.place})"))

    if a.date_from is not None and b.date_from is not None:
        gap = max(a.date_from, b.date_from) - min(a.date_to, b.date_to)
        if gap <= 0:
            items.append((2, "dates overlap"))
        elif gap <= s.generation:
            items.append((0, f"dates {gap} years apart, within one life"))
        elif gap > s.lifespan:
            items.append((-8, f"dates {gap} years apart, too far for one life"))
        else:
            items.append((-4, f"dates {gap} years apart, a generation or more"))

    if a.role and b.role and name_key(a.role, "plain") == name_key(b.role, "plain"):
        items.append((1, f"same role ({a.role})"))

    if a.source and b.source and a.source.strip().lower() == b.source.strip().lower():
        items.append((-6, f"both in the same source ({a.source}): two entries in one text are usually two people"))

    return sum(p for p, _ in items), items


def band(points: int, s: Settings = Settings(), items=None) -> str:
    """'likely' needs the score and two pieces of evidence that homonymy cannot
    fake on its own: the same name (not merely a similar one) and the same
    father's name. Without them a pair is at most 'possible'."""
    if items is not None and points >= s.likely:
        texts = [t for _, t in items]
        same_name = any(t.startswith("same name") for t in texts)
        same_father = any(t.startswith("same father's name") for t in texts)
        if not (same_name and same_father):
            return "possible"
    return "likely" if points >= s.likely else "possible" if points >= s.possible else "unlikely"


def candidates(recs: list[Record], s: Settings = Settings(), minimum: int | None = None):
    """All pairs in the same block scoring at least `minimum` (default: 'possible')."""
    minimum = s.possible if minimum is None else minimum
    blocks: dict[str, list[Record]] = {}
    for r in recs:
        k = name_key(r.name, s.rules)
        if k:
            blocks.setdefault(k[: s.block], []).append(r)
    out = []
    for key in sorted(blocks):
        group = blocks[key]
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a, b = group[i], group[j]
                res = score_pair(a, b, s)
                if res is None:
                    continue
                pts, items = res
                if pts >= minimum:
                    out.append(dict(a=a.id, b=b.id, score=pts, band=band(pts, s, items),
                                    reasons="; ".join(f"{p:+d} {t}" for p, t in items)))
    out.sort(key=lambda c: (-c["score"], c["a"], c["b"]))
    return out


# ---------------------------------------------------------------- decisions

DECISION_FIELDS = ["a", "b", "decision", "note", "by", "when"]


def read_decisions(path: str) -> list[dict]:
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    except FileNotFoundError:
        return []


class _UF:
    def __init__(self, ids):
        self.p = {i: i for i in ids}

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            # keep the smaller id as the root, so person ids are stable
            if rb < ra:
                ra, rb = rb, ra
            self.p[rb] = ra


def resolve(recs: list[Record], decisions: list[dict]):
    """Build persons from 'same' decisions only. Returns (assignments, conflicts).
    The last decision on a pair counts. A conflict is a pair marked 'different'
    that ends up in one person through a chain of 'same' decisions."""
    ids = [r.id for r in recs]
    known = set(ids)
    last = {}
    for d in decisions:
        a, b = d.get("a", ""), d.get("b", "")
        if a in known and b in known:
            last[tuple(sorted((a, b)))] = d
    uf = _UF(ids)
    for (a, b), d in last.items():
        if d.get("decision") == "same":
            uf.union(a, b)
    roots = sorted({uf.find(i) for i in ids}, key=ids.index)
    pid = {root: f"P{n:05d}" for n, root in enumerate(roots, 1)}
    assignments = [dict(id=i, person=pid[uf.find(i)]) for i in ids]
    conflicts = []
    for (a, b), d in last.items():
        if d.get("decision") == "different" and uf.find(a) == uf.find(b):
            conflicts.append(dict(a=a, b=b, person=pid[uf.find(a)],
                                  note="marked different, but joined through other 'same' decisions"))
    return assignments, conflicts
