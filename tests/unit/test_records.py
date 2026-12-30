"""Reading attestations: Record, parse_year, records_from_rows, read_records."""

from __future__ import annotations

from pathlib import Path

import pytest

from homonymos.errors import InputError
from homonymos.records import FIELDS, Record, parse_year, read_records, records_from_rows


class TestParseYear:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("-238", -238),
            ("150", 150),
            (" 12 ", 12),
            ("-238.0", -238),
            (-5, -5),
            ("", None),
            (None, None),
        ],
    )
    def test_values(self, raw: object, expected: int | None) -> None:
        assert parse_year(raw) == expected

    def test_text_is_an_error_not_silence(self) -> None:
        with pytest.raises(InputError, match=r"row 7.*date_from.*c\. 200 BC"):
            parse_year("c. 200 BC", row=7, column="date_from")


class TestRecord:
    def test_defaults(self) -> None:
        r = Record(id="a", name="Kallias")
        assert (r.patronym, r.place, r.date_from, r.date_to, r.role, r.source) == ("", "", None, None, "", "")
        assert dict(r.extra) == {}

    def test_is_immutable_and_hashable(self) -> None:
        r = Record(id="a", name="Kallias", extra={"x": "1"})
        with pytest.raises(AttributeError):
            r.name = "Other"  # type: ignore[misc]
        assert hash(r) == hash(Record(id="a", name="Kallias"))

    def test_one_year_fills_the_other(self) -> None:
        assert Record(id="a", name="K", date_from=-200).date_to == -200
        assert Record(id="a", name="K", date_to=-200).date_from == -200

    def test_reversed_dates_are_refused(self) -> None:
        with pytest.raises(InputError, match="after"):
            Record(id="a", name="K", date_from=-100, date_to=-200)


class TestRecordsFromRows:
    def test_mapping_columns(self) -> None:
        rows = [{"ident": "1", "nomen": "Kallias", "father": "Hipponikos", "note": "x"}]
        (r,) = records_from_rows(rows, {"id": "ident", "name": "nomen", "patronym": "father"})
        assert (r.id, r.name, r.patronym) == ("1", "Kallias", "Hipponikos")
        assert dict(r.extra) == {"note": "x"}

    def test_missing_ids_are_numbered(self) -> None:
        recs = records_from_rows([{"name": "A"}, {"name": "B"}])
        assert [r.id for r in recs] == ["r1", "r2"]

    def test_duplicate_ids_are_refused(self) -> None:
        with pytest.raises(InputError, match=r"duplicate id 'a'.*row 2"):
            records_from_rows([{"id": "a", "name": "A"}, {"id": "a", "name": "B"}])

    def test_unknown_field_in_mapping_is_refused(self) -> None:
        with pytest.raises(InputError, match="unknown field 'father'"):
            records_from_rows([{"name": "A"}], {"father": "f"})

    def test_bad_year_names_the_row(self) -> None:
        with pytest.raises(InputError, match="row 2"):
            records_from_rows([{"name": "A", "date_from": "1"}, {"name": "B", "date_from": "soon"}])

    def test_fields_constant(self) -> None:
        assert FIELDS == ("id", "name", "patronym", "place", "date_from", "date_to", "role", "source")


class TestReadRecords:
    def test_reads_utf8_with_bom(self, tmp_path: Path) -> None:
        p = tmp_path / "a.csv"
        p.write_bytes("\ufeffid,name\n1,Ἑρμίας\n".encode())
        assert read_records(p)[0].name == "Ἑρμίας"

    def test_name_column_is_required(self, tmp_path: Path) -> None:
        p = tmp_path / "a.csv"
        p.write_text("id,nomen\n1,Kallias\n", encoding="utf-8")
        with pytest.raises(InputError, match=r"no column 'name'.*id, nomen"):
            read_records(p)

    def test_empty_file(self, tmp_path: Path) -> None:
        p = tmp_path / "a.csv"
        p.write_text("", encoding="utf-8")
        with pytest.raises(InputError, match="empty"):
            read_records(p)

    def test_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(InputError, match="not found"):
            read_records(tmp_path / "nope.csv")

    def test_not_utf8(self, tmp_path: Path) -> None:
        p = tmp_path / "a.csv"
        p.write_bytes("id,name\n1,Nov\xe1k\n".encode("latin-1"))
        with pytest.raises(InputError, match="UTF-8"):
            read_records(p)

    def test_gold_set(self, gold_path: Path) -> None:
        recs = read_records(gold_path)
        assert len(recs) == 32
        assert recs[0].id == "a01"
