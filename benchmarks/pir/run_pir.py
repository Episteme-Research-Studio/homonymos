"""Homonymos against the Prosopographia Imperii Romani (PIR), as exported by the BBAW.

The PIR is a prosopography of the Roman imperial elite, 1st-3rd centuries AD, whose
editors have already decided who is who: each entry is one person. That allows two
honest measurements against expert judgement.

1. **Over-merging.** Every pair of entries is, in the editors' view, two people. Each
   pair Homonymos calls *likely* is therefore a false merge it would put forward.
2. **Recall of the editors' own doubts.** Where the editors write that an entry may be
   (*fortasse idem*), is (*idem est ac*) or is hardly (*vix idem*) the same person as
   another entry, that pair is exactly what a reviewer should be shown. We count how
   many such pairs Homonymos proposes.

The data are not in this repository (their licence is not stated). Get them from
https://github.com/telota/PIR (data/pir_export_2021-05-07.csv) and run:

    python benchmarks/pir/run_pir.py path/to/pir_export_2021-05-07.csv

How a PIR entry becomes a Homonymos record (see `to_record`): the name is the first
name form in the entry, with the praenomen and any filiation removed; the father's
praenomen from a filiation ("M. f.") is the patronym; *origin* is the place; the year
of a consulship ("cos. ... a. 71") is the date; the rank (senator, equestrian ...) is
the role. Entries without a readable name ("[---]") are left out.
"""

from __future__ import annotations

import argparse
import csv
import html
import re
import sys
from collections import Counter
from pathlib import Path

from homonymos import Band, Record, candidates, name_key, score_pair

PRAENOMINA = {
    "A",
    "Ap",
    "C",
    "Cn",
    "D",
    "K",
    "L",
    "M",
    "M'",
    "Mam",
    "N",
    "P",
    "Q",
    "Ser",
    "Sex",
    "Sp",
    "T",
    "Ti",
    "Tib",
    "V",
}
FILIATION = re.compile(
    r"\b((?:" + "|".join(sorted(PRAENOMINA, key=len, reverse=True)) + r")\.)\s*(?:[a-z]\.\s*)?f\."
)
REF = re.compile(r"\b(?:PIR(?:<sup>2</sup>|2)?\s*)?([A-Z]\d?)\s+0*(\d{1,4})[a-z]?\b")
IDEM = re.compile(r"idem", re.I)
NEGATION = re.compile(r"\b(vix|non|nec|neque|minime|haud)\b", re.I)
CONSUL = re.compile(r"cos\.[^;]*?\ba\.\s*(\d{1,4})(?:\s*=\s*(\d{1,3}))?")


def clean_name(annotated: str, roman: bool = True) -> str:
    """The entry's name form, without markup or editors' remarks.

    Expansions of abbreviations, which the PIR writes in round brackets attached to the
    word (``Aur(elius)``), are kept as letters; remarks in brackets after a space are
    dropped; restored letters in square brackets are kept. With ``roman`` (Homonymos 0.2,
    which reads Roman names itself) praenomen, filiation and tribe stay in the name;
    without it (as 0.1 needed) they are removed here.
    """
    flat = html.unescape(re.sub(r"<[^>]+>", " ", annotated))
    forms = re.split(r"\b(plenius|rectius|vel|sive|an|i\. e\.)\s", flat)
    text = forms[0]
    for connector, form in zip(forms[1::2], forms[2::2], strict=True):
        if connector in ("plenius", "rectius"):  # the fuller or the corrected form
            text = form
    text = re.sub(r"(?<=\w)\(([^)\s]*)\)", r"\1", text)  # Aur(elius) -> Aurelius
    text = re.sub(r"\([^)]*\)|\{\{[^}]*\}\}", " ", text)  # remarks
    text = re.sub(r"[\[\]]", "", text)  # restored letters stay, as Homonymos reads them
    text = text.split("=")[0]  # a second name form after '=' is the same person's
    if not roman:
        text = FILIATION.sub(" ", text)
    words = [w for w in re.split(r"\s+", text) if w and not w.endswith("...") and "---" not in w]
    if not roman:
        words = [
            w for w in words if w.rstrip(".?") not in PRAENOMINA and not re.fullmatch(r"[A-Z][a-z]{0,2}\.", w)
        ]
        return " ".join(w.strip(".,;?") for w in words if re.search(r"[A-Za-z]{3}", w))
    words = [w.strip(",;?") for w in words]
    words = [w for w in words if re.search(r"[A-Za-z]{3}", w) or re.fullmatch(r"[A-Za-z][a-z]{0,3}'?\.", w)]
    return " ".join(words) if any(re.search(r"[A-Za-z]{3}", w) for w in words) else ""


def to_record(row: dict[str, str], roman: bool = True) -> Record | None:
    name = clean_name(row["annotated"], roman)
    if not name:
        return None
    fil = FILIATION.search(re.sub(r"<[^>]+>", " ", row["annotated"]))
    year = None
    m = CONSUL.search(row["career"] or "")
    if m:
        y = int(m.group(2) or m.group(1))
        year = y if y <= 400 else None  # an AUC year without its AD equivalent is left out
    return Record(
        id=row["reference"],
        name=name,
        patronym=fil.group(1) if fil and not roman else "",  # 0.2 reads the filiation from the name
        place=(row["origin"] or "").strip(),
        date_from=year,
        date_to=year,
        role=(row["status"] or "").split(",")[0].strip(),
    )


def editor_pairs(rows: list[dict[str, str]]) -> dict[tuple[str, str], str]:
    """Pairs the editors discuss as possibly one person.

    'same' for idem / fortasse idem, 'rejected' for vix idem and the like.
    """
    by_ref = {r["reference"] for r in rows}
    out: dict[tuple[str, str], str] = {}
    for r in rows:
        letter = r["reference"].split()[1]
        text = (r["notes"] or "") + " " + (r["article"] or "")
        for m in IDEM.finditer(text):
            window = text[m.end() : m.end() + 160]
            before = text[max(0, m.start() - 30) : m.start()]
            ref = re.search(r"(?:supra|infra|cf\.)?\s*(?:n\.\s*(\d{1,4})|" + REF.pattern + ")", window)
            if not ref:
                continue
            if ref.group(1):
                target = f"PIR {letter} {int(ref.group(1)):04d}"
            else:
                target = f"PIR {ref.group(2)} {int(ref.group(3)):04d}"
            if target == r["reference"] or target not in by_ref:
                continue
            pair = (min(r["reference"], target), max(r["reference"], target))
            out[pair] = "rejected" if NEGATION.search(before) else out.get(pair, "same")
    return out


def _father(name: str) -> str:
    try:
        from homonymos.nameparts import parse_name  # noqa: PLC0415 - not in 0.1
    except ImportError:
        return ""
    return parse_name(name).father


def why_missed(a: Record, b: Record) -> str:
    """Sort a missed identification by what kept it from the reviewer."""
    from homonymos.nameparts import parse_name  # noqa: PLC0415 - not in 0.1, which this script can also measure

    s = score_pair(a, b)
    if s is not None:
        return f"compared and scored, but below the 'possible' threshold ({s.points} points)"
    ta = {name_key(w) for w in parse_name(a.name).parts}
    tb = {name_key(w) for w in parse_name(b.name).parts}
    if not ta & tb:
        return "names share no part at all (an identification made on other evidence)"
    return "names share some parts, but neither is within the other (e.g. a different nomen)"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pir_csv", type=Path)
    ap.add_argument("--write", type=Path, help="also write the converted records as a Homonymos CSV")
    ap.add_argument(
        "--as-0.1",
        dest="old",
        action="store_true",
        help="convert names as version 0.1 needed (praenomen and filiation removed beforehand)",
    )
    a = ap.parse_args()
    with a.pir_csv.open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if re.fullmatch(r"PIR [A-Z]\d? \d{4}[a-z]?", r["reference"])]
    recs = [x for x in (to_record(r, roman=not a.old) for r in rows) if x is not None]
    if a.write:
        with a.write.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["id", "name", "patronym", "place", "date_from", "date_to", "role"])
            w.writerows(
                [r.id, r.name, r.patronym, r.place, r.date_from or "", r.date_to or "", r.role] for r in recs
            )
    known = {r.id for r in recs}
    found = candidates(recs)
    bands = Counter(c.band for c in found)
    proposed = {(min(c.a, c.b), max(c.a, c.b)): c for c in found}
    editors = {p: k for p, k in editor_pairs(rows).items() if p[0] in known and p[1] in known}

    print(f"PIR entries: {len(rows)}; with a readable name: {len(recs)}")
    print(
        f"  with a father's praenomen: {sum(bool(r.patronym or _father(r.name)) for r in recs)}, a place: "
        f"{sum(bool(r.place) for r in recs)}, a consular year: {sum(r.date_from is not None for r in recs)}"
    )
    print(f"\nPairs proposed: {len(found)} ({bands[Band.LIKELY]} likely, {bands[Band.POSSIBLE]} possible)")
    print(f"  of {len(recs) * (len(recs) - 1) // 2:,} possible pairs of entries")
    print("\n1. Over-merging: 'likely' pairs between entries the editors keep apart")
    likely = [c for c in found if c.band is Band.LIKELY]
    same_by_editors = sum(editors.get((min(c.a, c.b), max(c.a, c.b))) == "same" for c in likely)
    print(
        f"  {len(likely)} likely pairs, of which {same_by_editors} "
        "the editors themselves think may be one person"
    )
    for c in likely[:15]:
        print(f"    {c.a} / {c.b}: {c.score.reasons}")
    print("\n2. The editors' own identifications (idem / fortasse idem / vix idem)")
    for kind in ("same", "rejected"):
        pairs = [p for p, k in editors.items() if k == kind]
        hit = [p for p in pairs if p in proposed]
        print(
            f"  {kind:8}: {len(pairs)} pairs; proposed to the reviewer: {len(hit)}"
            + (f" ({len(hit) / len(pairs):.0%})" if pairs else "")
        )
    rec = {r.id: r for r in recs}
    missed = [p for p, k in editors.items() if k == "same" and p not in proposed]
    print(f"\n  the {len(missed)} 'same' pairs not proposed, by cause:")
    causes: Counter[str] = Counter()
    examples: dict[str, list[str]] = {}
    for a_id, b_id in missed:
        cause = why_missed(rec[a_id], rec[b_id])
        causes[cause] += 1
        examples.setdefault(cause, []).append(f"{rec[a_id].name} / {rec[b_id].name}")
    for cause, n in causes.most_common():
        print(f"    {n:4}  {cause}")
        for ex in examples[cause][:3]:
            print(f"            e.g. {ex}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
