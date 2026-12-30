"""Name normalisation.

A name is reduced to a *key* in two steps:

1. :func:`plain` removes case and accents, writes a Greek rough breathing as ``h``,
   transliterates Greek letters, and keeps the letters a-z only.
2. :func:`name_key` then, word by word under the ``classical`` rules, brings Latin
   endings to their Greek forms (*-ius* > *-ios*, *-us* > *-os*, *-um* > *-on*) and merges letter groups
   that Greek and Latin spell differently (*ph/f*, *c/k*, *ae/ai*, *ei/i* ...). Under
   both rules doubled letters are collapsed.

So Διονύσιος, Dionysios and Dionysius share the key ``dionisios``. The tables below
are the whole of the method; the R port uses the same tables in the same order.
"""

from __future__ import annotations

import unicodedata
from functools import cache

__all__ = ["ENDINGS", "GREEK", "MERGES", "RULES", "name_key", "plain"]

RULES: tuple[str, ...] = ("classical", "plain")

#: Greek letters and their Latin transliteration; two-letter groups come first.
GREEK: tuple[tuple[str, str], ...] = (
    ("γγ", "ng"),
    ("γκ", "nk"),
    ("γξ", "nx"),
    ("γχ", "nch"),
    ("ου", "ou"),
    ("α", "a"),
    ("β", "b"),
    ("γ", "g"),
    ("δ", "d"),
    ("ε", "e"),
    ("ζ", "z"),
    ("η", "e"),
    ("θ", "th"),
    ("ι", "i"),
    ("κ", "k"),
    ("λ", "l"),
    ("μ", "m"),
    ("ν", "n"),
    ("ξ", "x"),
    ("ο", "o"),
    ("π", "p"),
    ("ρ", "r"),
    ("σ", "s"),
    ("ς", "s"),
    ("τ", "t"),
    ("υ", "y"),
    ("φ", "ph"),
    ("χ", "ch"),
    ("ψ", "ps"),
    ("ω", "o"),
)

#: Latin endings brought to their Greek forms, longest first; only the first that fits applies.
ENDINGS: tuple[tuple[str, str], ...] = (("ius", "ios"), ("us", "os"), ("um", "on"))

#: Letter groups merged under the classical rules, applied in this order.
MERGES: tuple[tuple[str, str], ...] = (
    ("ph", "f"),
    ("th", "t"),
    ("ch", "k"),
    ("rh", "r"),
    ("c", "k"),
    ("y", "i"),
    ("ae", "ai"),
    ("oe", "oi"),
    ("ou", "u"),
    ("ei", "i"),
    ("j", "i"),
)

#: An ending is changed only if at least this many letters stand before it.
MIN_STEM = 3

_ROUGH = "\u0314"  # combining reversed comma: the Greek rough breathing
_ROUGH_WINDOW = 4  # a breathing sits on the first letter or two, with their accents


def _rough(word: str) -> str:
    """Write a rough breathing at the start of a word as h: Ἑρμίας > hερμιας, Ῥόδος > rhοδος."""
    d = unicodedata.normalize("NFD", word)
    head = d[:_ROUGH_WINDOW]
    if _ROUGH not in head:
        return d
    first = "".join(ch for ch in head if not unicodedata.combining(ch))[:1].lower()
    return "rh" + d[1:] if first == "ρ" else "h" + d


@cache
def plain(text: str) -> str:
    """Return a name in lower-case Latin letters a-z, with accents removed and Greek transliterated.

    Args:
        text: A name as written, in Greek or Latin script. ``None`` is read as empty.

    Returns:
        The name's letters only; spaces, digits, brackets and punctuation are dropped.

    Examples:
        >>> plain("Ἑρμίας")
        'hermias'
        >>> plain("[Ἀπολλ]ώνιος")
        'apollonios'
    """
    s = " ".join(_rough(w) for w in (text or "").split())
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    for greek, latin in GREEK:
        s = s.replace(greek, latin)
    return "".join(ch for ch in s if "a" <= ch <= "z")


def _word_key(word: str, rules: str) -> str:
    """One word's letters, with the classical ending and merges applied to the word alone."""
    s = plain(word)
    if rules == "classical":
        for ending, greek in ENDINGS:
            if s.endswith(ending) and len(s) >= len(ending) + MIN_STEM:
                s = s[: -len(ending)] + greek
                break
        for a, b in MERGES:
            s = s.replace(a, b)
    return s


@cache
def name_key(text: str, rules: str = "classical") -> str:
    """Return the comparison key of a name.

    Args:
        text: A name as written.
        rules: ``"classical"`` joins Greek and Latin spellings of one name; ``"plain"``
            only folds case, accents, Greek letters and doubled letters.

    Returns:
        The key. Two names with the same key count as the same name.

    Raises:
        ValueError: If ``rules`` is not one of :data:`RULES`.

    Examples:
        >>> name_key("Διονύσιος") == name_key("Dionysius")
        True
    """
    if rules not in RULES:
        raise ValueError(f"rules must be one of {', '.join(RULES)}, not {rules!r}")
    s = "".join(_word_key(w, rules) for w in (text or "").split())
    out: list[str] = []
    for ch in s:
        if not out or out[-1] != ch:
            out.append(ch)
    return "".join(out)
