"""Scoring a pair: each evidence item, its points, and the bands."""

from __future__ import annotations

import pytest

from homonymos.scoring import Band, Evidence, Kind, Score, band, score_pair
from homonymos.settings import Settings
from tests.conftest import rec


def kinds(score: Score | None) -> list[Kind]:
    assert score is not None
    return [e.kind for e in score.evidence]


class TestName:
    def test_same_name(self) -> None:
        s = score_pair(rec("a", "Dionysios"), rec("b", "Dionysios"))
        assert s is not None
        assert s.evidence[0] == Evidence(4, Kind.SAME_NAME, "same name (Dionysios)")

    def test_two_spellings(self) -> None:
        s = score_pair(rec("a", "Dionysios"), rec("b", "Dionysius"))
        assert s is not None
        assert s.evidence[0].kind is Kind.NAME_SPELLINGS
        assert s.points == 3

    def test_transliteration_is_the_same_name(self) -> None:
        s = score_pair(rec("a", "Dionysios"), rec("b", "Διονύσιος"))
        assert s is not None
        assert s.evidence[0].kind is Kind.SAME_NAME

    def test_similar_names(self) -> None:
        s = score_pair(rec("a", "Theodoros"), rec("b", "Theodotos"))
        assert kinds(s)[0] is Kind.SIMILAR_NAME
        assert s is not None
        assert s.points == 1

    def test_different_names_are_not_scored(self) -> None:
        assert score_pair(rec("a", "Dionysios"), rec("b", "Dionysodoros")) is None

    def test_empty_names_are_not_scored(self) -> None:
        assert score_pair(rec("a", ""), rec("b", "")) is None


class TestFather:
    @pytest.mark.parametrize(
        ("pa", "pb", "kind", "points"),
        [
            ("Hermias", "Ἑρμίας", Kind.SAME_FATHER, 4),
            ("Theodoros", "Theodotos", Kind.SIMILAR_FATHER, 1),
            ("Hermias", "Kallias", Kind.DIFFERENT_FATHER, -6),
        ],
    )
    def test_values(self, pa: str, pb: str, kind: Kind, points: int) -> None:
        s = score_pair(rec("a", patronym=pa), rec("b", patronym=pb))
        assert s is not None
        assert s.evidence[1].kind is kind
        assert s.evidence[1].points == points

    def test_one_side_missing_says_nothing(self) -> None:
        assert kinds(score_pair(rec("a", patronym="Hermias"), rec("b"))) == [Kind.SAME_NAME]


class TestPlace:
    def test_same_and_different(self) -> None:
        assert Kind.SAME_PLACE in kinds(score_pair(rec("a", place="Rhodos"), rec("b", place="Ῥόδος")))
        assert Kind.DIFFERENT_PLACE in kinds(score_pair(rec("a", place="Rhodos"), rec("b", place="Knidos")))


class TestDates:
    @pytest.mark.parametrize(
        ("b_year", "kind", "points"),
        [
            (-200, Kind.DATES_OVERLAP, 2),
            (-170, Kind.DATES_WITHIN_LIFE, 0),  # 30 years: the generation limit, inclusive
            (-169, Kind.DATES_GENERATION, -4),  # 31 years
            (-120, Kind.DATES_GENERATION, -4),  # 80 years: the lifespan limit, inclusive
            (-119, Kind.DATES_TOO_FAR, -8),  # 81 years
        ],
    )
    def test_gaps(self, b_year: int, kind: Kind, points: int) -> None:
        s = score_pair(rec("a", date_from=-200), rec("b", date_from=b_year))
        assert s is not None
        (e,) = [e for e in s.evidence if e.kind.name.startswith("DATES")]
        assert (e.kind, e.points) == (kind, points)

    def test_ranges_overlap(self) -> None:
        s = score_pair(rec("a", date_from=-250, date_to=-200), rec("b", date_from=-210, date_to=-150))
        assert Kind.DATES_OVERLAP in kinds(s)

    def test_settings_change_the_limits(self) -> None:
        s = score_pair(
            rec("a", date_from=-200), rec("b", date_from=-150), Settings(lifespan=40, generation=20)
        )
        assert Kind.DATES_TOO_FAR in kinds(s)


class TestRoleAndSource:
    def test_same_role(self) -> None:
        assert Kind.SAME_ROLE in kinds(score_pair(rec("a", role="Prytanis"), rec("b", role="prytanis")))

    def test_different_role_says_nothing(self) -> None:
        assert kinds(score_pair(rec("a", role="prytanis"), rec("b", role="priest"))) == [Kind.SAME_NAME]

    def test_same_source_counts_against(self) -> None:
        s = score_pair(rec("a", source="IG XII 1, 46"), rec("b", source="ig xii 1, 46 "))
        assert s is not None
        assert s.evidence[-1].kind is Kind.SAME_SOURCE
        assert s.evidence[-1].points == -6


class TestScore:
    def test_points_are_the_sum(self) -> None:
        s = score_pair(
            rec("a", patronym="Hermias", place="Rhodos", date_from=-200),
            rec("b", patronym="Hermias", place="Rhodos", date_from=-200),
        )
        assert s is not None
        assert s.points == 4 + 4 + 2 + 2

    def test_reasons_text(self) -> None:
        s = score_pair(rec("a", patronym="Hermias"), rec("b", patronym="Kallias"))
        assert s is not None
        assert s.reasons == "+4 same name (Dionysios); -6 different father's names (Hermias / Kallias)"

    def test_symmetric_points(self) -> None:
        a = rec("a", "Dionysios", patronym="Hermias", date_from=-200)
        b = rec("b", "Διονύσιος", patronym="Kallias", date_from=-150)
        sa, sb = score_pair(a, b), score_pair(b, a)
        assert sa is not None
        assert sb is not None
        assert sa.points == sb.points


class TestBand:
    def full(self, **kw: object) -> Score:
        s = score_pair(
            rec("a", patronym="Hermias", place="Rhodos", date_from=-200, **kw),  # type: ignore[arg-type]
            rec("b", patronym="Hermias", place="Rhodos", date_from=-200),
        )
        assert s is not None
        return s

    def test_likely_needs_score_name_and_father(self) -> None:
        assert band(self.full()) is Band.LIKELY

    def test_high_score_without_father_is_only_possible(self) -> None:
        s = score_pair(
            rec("a", place="Rhodos", date_from=-200, role="priest"),
            rec("b", place="Rhodos", date_from=-200, role="priest"),
        )
        assert s is not None
        assert s.points >= 8
        assert band(s) is Band.POSSIBLE

    def test_similar_name_is_never_likely(self) -> None:
        s = score_pair(
            rec("a", "Theodoros", patronym="Kallias", place="Rhodos", date_from=-200, role="p"),
            rec("b", "Theodotos", patronym="Kallias", place="Rhodos", date_from=-200, role="p"),
        )
        assert s is not None
        assert s.points >= 8
        assert band(s) is Band.POSSIBLE

    def test_thresholds(self) -> None:
        assert band(Score(4, ())) is Band.POSSIBLE
        assert band(Score(3, ())) is Band.UNLIKELY
        assert band(Score(8, ())) is Band.POSSIBLE  # no name or father evidence

    def test_band_values_are_strings(self) -> None:
        assert [b.value for b in Band] == ["likely", "possible", "unlikely"]
