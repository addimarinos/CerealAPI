import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.import_data import import_cereals, parse_cereal_csv
from app.models.cereal import Cereal


CSV_HEADER = (
    "name;mfr;type;calories;protein;fat;sodium;fiber;carbo;sugars;"
    "potass;vitamins;shelf;weight;cups;rating\n"
)
CSV_TYPES = (
    "String;Categorical;Categorical;Int;Int;Int;Int;Float;Float;Int;"
    "Int;Int;Int;Float;Float;Float\n"
)
CSV_RECORD = (
    "Sample Cereal;K;C;100;2;1;150;2.5;12;8;90;25;2;1;0.75;42.5\n"
)


def test_parser_skips_metadata_row_and_converts_missing_values(tmp_path):
    csv_path = tmp_path / "cereal.csv"
    csv_path.write_text(
        CSV_HEADER
        + CSV_TYPES
        + CSV_RECORD.replace(";2.5;12;8;90;", ";-1;12;-1;-1;"),
        encoding="utf-8",
    )

    records = parse_cereal_csv(csv_path)

    assert len(records) == 1
    assert records[0]["cereal_type"] == "C"
    assert records[0]["fiber"] is None
    assert records[0]["sugars"] is None
    assert records[0]["potass"] is None


def test_import_is_repeatable_and_updates_existing_cereal(tmp_path):
    csv_path = tmp_path / "cereal.csv"
    csv_path.write_text(CSV_HEADER + CSV_TYPES + CSV_RECORD, encoding="utf-8")
    db_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    try:
        Base.metadata.create_all(bind=db_engine)
        assert import_cereals(csv_path, db_engine) == 1
        csv_path.write_text(
            CSV_HEADER + CSV_TYPES + CSV_RECORD.replace(";100;2;1;", ";110;2;1;"),
            encoding="utf-8",
        )
        assert import_cereals(csv_path, db_engine) == 1

        with Session(db_engine) as session:
            assert session.scalar(select(func.count()).select_from(Cereal)) == 1
            cereal = session.scalar(select(Cereal))
            assert cereal is not None
            assert cereal.calories == 110
    finally:
        db_engine.dispose()


def test_parser_rejects_invalid_manufacturer(tmp_path):
    csv_path = tmp_path / "cereal.csv"
    csv_path.write_text(
        CSV_HEADER + CSV_RECORD.replace(";K;C;", ";X;C;"), encoding="utf-8"
    )

    with pytest.raises(ValueError, match="Invalid manufacturer"):
        parse_cereal_csv(csv_path)


def test_parser_accepts_the_same_fields_in_a_different_order(tmp_path):
    csv_path = tmp_path / "reordered.csv"
    columns = CSV_HEADER.strip().split(";")
    values = CSV_RECORD.strip().split(";")
    reordered_header = [columns[1], columns[0], *columns[2:]]
    reordered_values = [values[1], values[0], *values[2:]]
    csv_path.write_text(
        ";".join(reordered_header) + "\n" + ";".join(reordered_values) + "\n",
        encoding="utf-8",
    )

    records = parse_cereal_csv(csv_path)

    assert records[0]["name"] == "Sample Cereal"


def test_parser_rejects_missing_fields(tmp_path):
    csv_path = tmp_path / "incomplete.csv"
    csv_path.write_text(CSV_HEADER.replace(";rating", ""), encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid CSV columns"):
        parse_cereal_csv(csv_path)


def test_parser_rejects_non_csv_files(tmp_path):
    input_path = tmp_path / "cereal.txt"

    with pytest.raises(ValueError, match="must be a .csv file"):
        parse_cereal_csv(input_path)


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("shelf", "0", "Invalid display shelf"),
        ("shelf", "4", "Invalid display shelf"),
        ("vitamins", "-1", "Invalid vitamin %"),
        ("vitamins", "75", "Invalid vitamin %"),
    ],
)
def test_parser_rejects_invalid_shelf_or_vitamins(
    tmp_path, field, value, error
):
    csv_path = tmp_path / "invalid-values.csv"
    columns = CSV_HEADER.strip().split(";")
    values = CSV_RECORD.strip().split(";")
    values[columns.index(field)] = value
    csv_path.write_text(
        CSV_HEADER + ";".join(values) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match=error):
        parse_cereal_csv(csv_path)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("shelf", "1"),
        ("shelf", "2"),
        ("shelf", "3"),
        ("vitamins", "0"),
        ("vitamins", "25"),
        ("vitamins", "50"),
        ("vitamins", "100"),
    ],
)
def test_parser_accepts_allowed_shelf_and_vitamins(tmp_path, field, value):
    csv_path = tmp_path / "valid-values.csv"
    columns = CSV_HEADER.strip().split(";")
    values = CSV_RECORD.strip().split(";")
    values[columns.index(field)] = value
    csv_path.write_text(
        CSV_HEADER + ";".join(values) + "\n",
        encoding="utf-8",
    )

    assert len(parse_cereal_csv(csv_path)) == 1
