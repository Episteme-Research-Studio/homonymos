"""The parts of a name: praenomen, filiation, tribe and the name proper.

Under the classical rules a Roman name is read the way an epigrapher reads it:

* a **praenomen** at the start, abbreviated (*C.*, *Cn.*, *Ti.*, *M'.*) or written out
  (*Gaius*, *Γάιος*), provided more of the name follows;
* a **filiation** (*C. f.*, son of Gaius; *L. n.*, grandson of Lucius), whose first
  praenomen is the father's; a freedman's mark (*L. l.*, freedman of Lucius) is noted,
  but gives no father, since it names a patron;
* a **tribe** (*Fab.*, *Quir.*, *Ser.* ...), dropped;
* the **name proper**: nomen and cognomina, or a Greek name with what follows it, with
  the common nomen abbreviations (*Aur.*, *Fl.*, *Cl.* ...) written out.

A Greek name has no praenomen and comes through whole. Under the plain rules the parts
are simply the words. The tables below are the whole of it; the R port uses the same.
"""

from __future__ import annotations

from functools import cache
from typing import NamedTuple

from .names import RULES, name_key

__all__ = ["NOMEN_ABBREVIATIONS", "PRAENOMINA", "TRIBES", "NameParts", "parse_name"]

#: Praenomina, as abbreviation (without the dot) -> canonical abbreviation.
PRAENOMINA: dict[str, str] = {
    "A": "A", "Ap": "Ap", "App": "Ap", "C": "C", "G": "C", "Cn": "Cn", "Gn": "Cn", "D": "D", "K": "K",
    "L": "L", "M": "M", "M'": "M'", "Mam": "Mam", "N": "N", "Num": "N", "P": "P", "Q": "Q", "Ser": "Ser",
    "Sex": "Sex", "S": "Sex", "Sp": "Sp", "T": "T", "Ti": "Ti", "Tib": "Ti", "V": "V", "Vib": "V",
}  # fmt: skip

#: Praenomina written out, in Latin or Greek, keyed by name key -> canonical abbreviation.
_PRAENOMINA_WRITTEN: dict[str, str] = {
    name_key(w): abbr
    for abbr, words in {
        "A": ["Aulus", "Αὖλος"], "Ap": ["Appius", "Ἄππιος"], "C": ["Gaius", "Caius", "Γάιος"],
        "Cn": ["Gnaeus", "Cnaeus", "Γναῖος"], "D": ["Decimus", "Δέκμος", "Δέκιμος"],
        "L": ["Lucius", "Λεύκιος"],
        "M": ["Marcus", "Μᾶρκος", "Μάρκος"], "M'": ["Manius", "Μάνιος"], "N": ["Numerius", "Νουμέριος"],
        "P": ["Publius", "Πόπλιος", "Πούπλιος"], "Q": ["Quintus", "Κόιντος", "Κοΐντος"],
        "Ser": ["Servius", "Σερούιος", "Σέρουιος"], "Sex": ["Sextus", "Σέξτος"], "Sp": ["Spurius", "Σπόριος"],
        "T": ["Titus", "Τίτος"], "Ti": ["Tiberius", "Τιβέριος"],
    }.items()
    for w in words
}  # fmt: skip

#: The 35 Roman tribes, abbreviated (without the dot).
TRIBES: frozenset[str] = frozenset(
    (
        "Aem", "Ani", "Arn", "Cam", "Cla", "Clu", "Col", "Cor", "Esq", "Fab", "Fal", "Gal", "Hor",
        "Lem", "Mae", "Men", "Ouf", "Pal", "Pap", "Pol", "Pom", "Pub", "Pup", "Qui", "Quir", "Rom",
        "Sab", "Sca", "Ser", "Ste", "Stel", "Sub", "Suc", "Ter", "Tro", "Vel", "Vol", "Vot", "Volt",
    )
)  # fmt: skip

#: Common abbreviations of a nomen, as found in inscriptions, and the nomen written out.
NOMEN_ABBREVIATIONS: dict[str, str] = {
    "Ael": "Aelius", "Ant": "Antonius", "Anton": "Antonius", "Aur": "Aurelius", "Aurel": "Aurelius",
    "Cl": "Claudius", "Claud": "Claudius", "Corn": "Cornelius", "Cornel": "Cornelius", "Fl": "Flavius",
    "Flav": "Flavius", "Iul": "Iulius", "Iu": "Iulius", "Jul": "Iulius", "Pomp": "Pompeius",
    "Sept": "Septimius", "Ulp": "Ulpius", "Val": "Valerius",
}  # fmt: skip

_RELATION = {"f": "son", "n": "grandson", "l": "freedman"}


class NameParts(NamedTuple):
    """A name read into its parts.

    Attributes:
        praenomen: The praenomen, as its canonical abbreviation (``"C"``, ``"Ti"``), or ``""``.
        father: The father's praenomen from a filiation (``C. f.``), or ``""``.
        parts: The name proper, word by word, as written (abbreviations written out).
        freed: Whether the name carries a freedman's mark (``L. l.``).
    """

    praenomen: str
    father: str
    parts: tuple[str, ...]
    freed: bool = False

    @property
    def core(self) -> str:
        """The name proper as one string, e.g. ``"Iulius Caesar"``."""
        return " ".join(self.parts)


def _abbr(word: str) -> str | None:
    """The abbreviation in a dotted word ('C.' -> 'C', "M'." -> "M'"), or None if the word has no dot."""
    return word[:-1] if word.endswith(".") and len(word) > 1 else None


@cache
def parse_name(text: str, rules: str = "classical") -> NameParts:
    """Read a name into praenomen, father's praenomen and the name proper.

    Args:
        text: A name as written.
        rules: ``"classical"`` reads Roman names as described above; ``"plain"`` returns
            the words as parts and nothing else.

    Returns:
        The parts.

    Raises:
        ValueError: If ``rules`` is not one of :data:`homonymos.names.RULES`.

    Examples:
        >>> parse_name("C. Iulius C. f. Fab. Caesar")
        NameParts(praenomen='C', father='C', parts=('Iulius', 'Caesar'))
    """
    if rules not in RULES:
        raise ValueError(f"rules must be one of {', '.join(RULES)}, not {rules!r}")
    words = (text or "").split()
    if rules == "plain" or len(words) < 2:
        return NameParts("", "", tuple(words))
    praenomen = ""
    first = _abbr(words[0])
    if first in PRAENOMINA:
        praenomen = PRAENOMINA[first]
        words = words[1:]
    elif name_key(words[0]) in _PRAENOMINA_WRITTEN:
        praenomen = _PRAENOMINA_WRITTEN[name_key(words[0])]
        words = words[1:]
    father, parts, freed, i = "", [], False, 0
    while i < len(words):
        w, a = words[i], _abbr(words[i])
        nxt = _abbr(words[i + 1]) if i + 1 < len(words) else None
        if a in PRAENOMINA and nxt in _RELATION:  # a filiation or a freedman's mark
            if nxt == "f" and not father:
                father = PRAENOMINA[a]
            freed = freed or nxt == "l"
            i += 2
        elif a in TRIBES and i > 0:  # a tribe follows the nomen or the filiation
            i += 1
        elif a in NOMEN_ABBREVIATIONS:
            parts.append(NOMEN_ABBREVIATIONS[a])
            i += 1
        else:
            parts.append(w)
            i += 1
    return NameParts(praenomen, father, tuple(parts), freed)
