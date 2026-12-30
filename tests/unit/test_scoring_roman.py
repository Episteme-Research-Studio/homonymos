"""Scoring Roman names: name parts, praenomen and filiation."""

from __future__ import annotations

from homonymos.scoring import Band, Kind, band, score_pair
from tests.conftest import rec


def ev(a: str, b: str, **kw: object) -> dict[Kind, int]:
    s = score_pair(rec("a", a, **kw), rec("b", b))
    assert s is not None, (a, b)
    return {e.kind: e.points for e in s.evidence}


def test_praenomen_and_tribe_do_not_hide_the_same_name() -> None:
    assert ev("C. Iulius C. f. Fab. Rufus", "C. Iulius Rufus")[Kind.SAME_NAME] == 4
    assert ev("Gaius Iulius Rufus", "Γάιος Ἰούλιος Ῥοῦφος")[Kind.NAME_SPELLINGS] == 3


def test_short_form_within_long_form() -> None:
    e = ev("Q. Baebius Hispanus", "Q. Baebius Hispanus Pompeius Marcellus Antonius Silo")
    assert e[Kind.NAME_CONTAINED] == 3
    assert e[Kind.SAME_PRAENOMEN] == 1


def test_a_containment_beats_mere_similarity() -> None:
    e = ev("Caecilius Celer", "Caecilius Celer Rectus")
    assert Kind.NAME_CONTAINED in e
    assert Kind.SIMILAR_NAME not in e


def test_a_single_shared_name_is_weak() -> None:
    assert ev("Pacatianus", "Claudius Sollemnius Pacatianus") == {Kind.NAME_PART: 1}


def test_names_overlapping_only_in_part_are_not_scored() -> None:
    assert score_pair(rec("a", "Asinius Rufus"), rec("b", "Pomponius Rufus")) is None


def test_different_praenomina_count_against() -> None:
    e = ev("L. Annius Rufus", "M. Annius Rufus")
    assert e[Kind.DIFFERENT_PRAENOMEN] == -4


def test_filiation() -> None:
    assert ev("T. Flavius T. f. Celer", "T. Flavius T. f. Celer")[Kind.SAME_FILIATION] == 1
    assert ev("T. Flavius T. f. Celer", "T. Flavius M. f. Celer")[Kind.DIFFERENT_FILIATION] == -6


def test_freeborn_and_freed_are_two_people() -> None:
    assert ev("C. Iulius C. f. Rufus", "C. Iulius C. l. Rufus")[Kind.DIFFERENT_STATUS] == -6
    assert Kind.DIFFERENT_STATUS not in ev("C. Iulius Rufus", "C. Iulius C. l. Rufus")


def test_filiation_gives_way_to_a_patronym_given_on_both_sides() -> None:
    s = score_pair(
        rec("a", "T. Flavius T. f. Celer", patronym="Titus"),
        rec("b", "T. Flavius M. f. Celer", patronym="Titus"),
    )
    assert s is not None
    kinds = [e.kind for e in s.evidence]
    assert Kind.SAME_FATHER in kinds
    assert Kind.DIFFERENT_FILIATION not in kinds


def test_reasons_read_well() -> None:
    s = score_pair(rec("a", "L. Annius Rufus"), rec("b", "M. Annius Rufus"))
    assert s is not None
    assert "different praenomina (L. / M.)" in s.reasons


def test_part_evidence_is_never_likely() -> None:
    s = score_pair(
        rec("a", "Q. Baebius Hispanus", patronym="Quintus", place="Roma", date_from=120, role="cos"),
        rec(
            "b", "Q. Baebius Hispanus Marcellus", patronym="Quintus", place="Roma", date_from=120, role="cos"
        ),
    )
    assert s is not None
    assert s.points >= 8
    assert band(s) is Band.POSSIBLE


def test_greek_names_unchanged() -> None:
    assert ev("Dionysios", "Διονύσιος") == {Kind.SAME_NAME: 4}
