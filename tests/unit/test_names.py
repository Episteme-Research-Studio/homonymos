"""Name normalisation: plain() and name_key()."""

from __future__ import annotations

import pytest

from homonymos.names import RULES, name_key, plain


class TestPlain:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("Dionysios", "dionysios"),
            ("Διονύσιος", "dionysios"),
            ("Ἑρμίας", "hermias"),  # rough breathing written as h
            ("Ῥόδος", "rhodos"),  # initial rho with rough breathing
            ("ἄγγελος", "angelos"),  # gamma-gamma
            ("Nováková", "novakova"),  # accents
            ("  Kallias  ", "kallias"),
            ("[Ἀπολλ]ώνιος", "apollonios"),  # editorial brackets are not letters
            ("", ""),
        ],
    )
    def test_values(self, raw: str, expected: str) -> None:
        assert plain(raw) == expected

    def test_none_is_empty(self) -> None:
        assert plain(None) == ""

    def test_only_ascii_letters_remain(self) -> None:
        assert plain("Aur. Diogenes-2 (?)") == "aurdiogenes"


class TestNameKey:
    @pytest.mark.parametrize(
        ("a", "b"),
        [
            ("Dionysios", "Διονύσιος"),
            ("Dionysios", "Dionysius"),
            ("Apollonios", "Apollonius"),
            ("Philippos", "Philippus"),
            ("Kallikrates", "Kallicrates"),
            ("Artemidoros", "Ἀρτεμίδωρος"),
            ("Hermias", "Ἑρμίας"),
            ("Kaunos", "Caunus"),
            ("Aristeides", "Aristides"),
            ("Rhodos", "Ῥόδος"),
            ("Iason", "Jason"),
            ("Phoibos", "Phoebus"),
        ],
    )
    def test_spellings_of_one_name_meet(self, a: str, b: str) -> None:
        assert name_key(a) == name_key(b)

    @pytest.mark.parametrize(
        ("a", "b"),
        [
            ("Dionysios", "Dionysodoros"),
            ("Theodotos", "Theodoros"),
            ("Apollonios", "Apollodoros"),
        ],
    )
    def test_different_names_stay_apart(self, a: str, b: str) -> None:
        assert name_key(a) != name_key(b)

    def test_plain_rules_fold_accents_but_not_endings(self) -> None:
        assert name_key("Nováková", "plain") == name_key("Novakova", "plain")
        assert name_key("Novak", "plain") != name_key("Novakus", "plain")

    def test_short_names_keep_their_ending(self) -> None:
        # the ending rule needs at least three letters before the ending
        assert name_key("Pius") == "pius"
        assert name_key("Marius") == "marios"

    def test_endings_apply_to_each_word(self) -> None:
        assert name_key("Iulius Rufus") == name_key("Ἰούλιος Ῥοῦφος") == "iuliosrufos"

    def test_doubled_letters_collapse(self) -> None:
        assert name_key("Kallias", "plain") == "kalias"

    def test_unknown_rules_are_refused(self) -> None:
        with pytest.raises(ValueError, match="rules"):
            name_key("Dionysios", "byzantine")

    def test_rules_constant(self) -> None:
        assert RULES == ("classical", "plain")
