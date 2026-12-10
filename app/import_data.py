import argparse
import csv
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.session import engine
from app.models.cereal import Cereal

DEFAULT_CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "cereal.csv"

CSV_COLUMNS = (
    "name",
    "mfr",
    "type",
    "calories",
    "protein",
    "fat",
    "sodium",
    "fiber",
    "carbo",
    "sugars",
    "potass",
    "vitamins",
    "shelf",
    "weight",
    "cups",
    "rating",
)

INTEGER_FIELDS = (
    "calories",
    "protein",
    "fat",
    "sodium",
    "sugars",
    "potass",
    "vitamins",
    "shelf",
)
FLOAT_FIELDS = ("fiber", "carbo", "weight", "cups", "rating")
NULLABLE_FIELDS = {"fiber", "carbo", "sugars", "potass"}
MANUFACTURERS = {"A", "G", "K", "N", "P", "Q", "R"}
CEREAL_TYPES = {"C", "H"}


def parse_cereal_csv(
    csv_path: Path | str,
) -> list[dict[str, str | int | float | None]]:
    csv_path = Path(csv_path)
    if csv_path.suffix.lower() != ".csv":
        raise ValueError(f"{csv_path} must be a .csv file")

    records: list[dict[str, str | int | float | None]] = []
    seen_names: set[str] = set()

    with csv_path.open(encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file, delimiter=";")
        headers = [header.strip() if header else "" for header in reader.fieldnames or []]
        reader.fieldnames = headers
        if len(headers) != len(CSV_COLUMNS) or set(headers) != set(CSV_COLUMNS):
            missing = sorted(set(CSV_COLUMNS) - set(headers))
            unexpected = sorted(set(headers) - set(CSV_COLUMNS))
            raise ValueError(
                f"Invalid CSV columns in {csv_path}; "
                f"missing: {missing}, unexpected: {unexpected}"
            )

        for line_number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(
                    f"Expected {len(CSV_COLUMNS)} fields on line {line_number}"
                )
            if row["name"] == "String" and row["mfr"] == "Categorical":
                continue

            name = (row["name"] or "").strip()
            manufacturer = (row["mfr"] or "").strip()
            cereal_type = (row["type"] or "").strip()
            shelf = row["shelf"].strip()
            vitamins = row["vitamins"].strip()
            if not name:
                raise ValueError(f"Missing cereal name on line {line_number}")
            if name in seen_names:
                raise ValueError(f"Duplicate cereal name {name!r} on line {line_number}")
            if manufacturer not in MANUFACTURERS:
                raise ValueError(
                    f"Invalid manufacturer {manufacturer!r} on line {line_number}"
                )
            if cereal_type not in CEREAL_TYPES:
                raise ValueError(
                    f"Invalid cereal type {cereal_type!r} on line {line_number}"
                )
            try:
                shelf_value = int(shelf)
            except ValueError as error:
                raise ValueError(
                    f"Invalid display shelf {shelf!r} on line {line_number}"
                ) from error
            if shelf_value not in {1, 2, 3}:
                raise ValueError(
                    f"Invalid display shelf: {shelf} on line {line_number}. "
                    "Can only be 1, 2 or 3"
                )
            try:
                vitamins_value = int(vitamins)
            except ValueError as error:
                raise ValueError(
                    f"Invalid vitamin percentage {vitamins!r} on line {line_number}"
                ) from error
            if vitamins_value not in {0, 25, 50, 100}:
                raise ValueError(
                    f"Invalid vitamin %: {vitamins} on line {line_number}. "
                    "Can only be 0, 25, 50 or 100"
                )

            record: dict[str, str | int | float | None] = {
                "name": name,
                "mfr": manufacturer,
                "cereal_type": cereal_type,
            }
            for field in INTEGER_FIELDS + FLOAT_FIELDS:
                value = (row[field] or "").strip()
                if field in NULLABLE_FIELDS and value in {"", "-1"}:
                    record[field] = None
                    continue
                try:
                    record[field] = int(value) if field in INTEGER_FIELDS else float(value)
                except ValueError as error:
                    raise ValueError(
                        f"Invalid {field} value {value!r} on line {line_number}"
                    ) from error

            records.append(record)
            seen_names.add(name)

    if not records:
        raise ValueError(f"No cereal records found in {csv_path}")
    return records


def import_cereals(
    csv_path: Path | str = DEFAULT_CSV_PATH, db_engine: Engine = engine
) -> int:
    records = parse_cereal_csv(csv_path)
    names = [str(record["name"]) for record in records]

    with Session(db_engine) as session, session.begin():
        existing = {
            cereal.name: cereal
            for cereal in session.scalars(
                select(Cereal).where(Cereal.name.in_(names))
            )
        }
        for record in records:
            name = str(record["name"])
            cereal = existing.get(name)
            if cereal is None:
                session.add(Cereal(**record))
            else:
                for field, value in record.items():
                    setattr(cereal, field, value)

    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description="Import cereal data from a CSV file.")
    parser.add_argument(
        "csv_path",
        nargs="?",
        type=Path,
        default=DEFAULT_CSV_PATH,
        help=f"CSV file to import (default: {DEFAULT_CSV_PATH})",
    )
    args = parser.parse_args()
    count = import_cereals(args.csv_path)
    print(f"Imported {count} cereal records from {args.csv_path}")


if __name__ == "__main__":
    main()