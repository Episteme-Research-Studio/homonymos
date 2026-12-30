"""Reading the parts of a name: praenomen, filiation, tribe, and the name proper."""

from __future__ import annotations

import pytest

from homonymos.nameparts import NameParts, parse_name


@pytest.mark.parametrize(
    ("raw", "praenomen", "father", "parts", "freed"),
    [
        ("C. Iulius C. f. Fab. Caesar", "C", "C", ("Iulius", "Caesar"), False),
        ("Ti. Claudius Ti. f. Quir. Nero", "Ti", "Ti", ("Claudius", "Nero"), False),
        ("Tib. Claudius Nero", "Ti", "", ("Claudius", "Nero"), False),  # Tib. is Ti.
        ("M'. Acilius Glabrio", "M'", "", ("Acilius", "Glabrio"), False),
        (
            "Ser. Sulpicius Ser. f. Ser. Galba",
            "Ser",
            "Ser",
            ("Sulpicius", "Galba"),
            False,
        ),  # Ser. as tribe Sergia
        ("Q. Baebius Q. f. L. n. Gal. Hispanus", "Q", "Q", ("Baebius", "Hispanus"), False),  # grandson too
        ("L. Licinius L. l. Felix", "L", "", ("Licinius", "Felix"), True),  # a freedman: L. is his patron
        ("Gaius Iulius Rufus", "C", "", ("Iulius", "Rufus"), False),  # praenomen written out
        ("Γάιος Ἰούλιος Ῥοῦφος", "C", "", ("Ἰούλιος", "Ῥοῦφος"), False),  # and in Greek
        ("M. Aur. Antoninus", "M", "", ("Aurelius", "Antoninus"), False),  # nomen abbreviation expanded
        ("T. Fl. Celer", "T", "", ("Flavius", "Celer"), False),
        ("Dionysios", "", "", ("Dionysios",), False),
        ("Διονύσιος Ἑρμίου", "", "", ("Διονύσιος", "Ἑρμίου"), False),
    ],
)
def test_roman_and_greek_names(
    raw: str, praenomen: str, father: str, parts: tuple[str, ...], freed: bool
) -> None:
    assert parse_name(raw) == NameParts(praenomen, father, parts, freed)


def test_a_lone_abbreviation_is_a_name_not_a_praenomen() -> None:
    assert parse_name("C.") == NameParts("", "", ("C.",))
    assert parse_name("Titus") == NameParts("", "", ("Titus",))  # one word: a name, perhaps Greek Titos


def test_praenomen_only_at_the_start() -> None:
    assert parse_name("Iulius C. Rufus").praenomen == ""


def test_plain_rules_read_words_only() -> None:
    assert parse_name("C. Iulius Rufus", "plain") == NameParts("", "", ("C.", "Iulius", "Rufus"))
    assert parse_name("John William Smith", "plain").parts == ("John", "William", "Smith")


def test_core_is_the_name_proper() -> None:
    assert parse_name("C. Iulius C. f. Fab. Caesar").core == "Iulius Caesar"


def test_unknown_rules_are_refused() -> None:
    with pytest.raises(ValueError, match="rules"):
        parse_name("C. Iulius", "byzantine")
