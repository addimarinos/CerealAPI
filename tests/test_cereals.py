import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.cereal import Cereal
from app.schemas.cereal import CerealWrite
from app.schemas.filters import (
    CerealQueryOptions,
    FilterCondition,
    FilterField,
    FilterOperator,
    SortDirection,
    SortField,
)
from app.services.cereal_service import (
    create_cereal,
    delete_cereal,
    get_cereal_by_id,
    get_list_cereals,
)


@pytest.fixture
def db_session():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)
    with Session(test_engine) as session:
        yield session
    test_engine.dispose()


def test_get_cereal_by_id_returns_existing_cereal(db_session):
    cereal = Cereal(
        name="Test Cereal",
        mfr="K",
        cereal_type="C",
        calories=100,
        protein=2,
        fat=1,
        sodium=150,
        fiber=2.5,
        carbo=12,
        sugars=8,
        potass=90,
        vitamins=25,
        shelf=2,
        weight=1,
        cups=0.75,
        rating=42.5,
    )
    db_session.add(cereal)
    db_session.commit()

    result = get_cereal_by_id(db_session, cereal.id)

    assert result is cereal


def test_get_cereal_by_id_returns_none_when_missing(db_session):
    assert get_cereal_by_id(db_session, 999) is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("shelf", 0),
        ("shelf", 4),
        ("vitamins", -1),
        ("vitamins", 75),
    ],
)
def test_database_rejects_invalid_shelf_or_vitamins(db_session, field, value):
    cereal_data = {
        "name": "Constraint Test Cereal",
        "mfr": "K",
        "cereal_type": "C",
        "calories": 100,
        "protein": 2,
        "fat": 1,
        "sodium": 150,
        "fiber": 2.5,
        "carbo": 12,
        "sugars": 8,
        "potass": 90,
        "vitamins": 25,
        "shelf": 2,
        "weight": 1,
        "cups": 0.75,
        "rating": 42.5,
    }
    cereal_data[field] = value
    db_session.add(Cereal(**cereal_data))

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


@pytest.mark.parametrize(
    ("field", "values"),
    [
        ("shelf", [1, 2, 3]),
        ("vitamins", [0, 25, 50, 100]),
    ],
)
def test_database_accepts_allowed_shelf_and_vitamins(db_session, field, values):
    for index, value in enumerate(values):
        cereal_data = {
            "name": f"Allowed Value Cereal {field} {value}",
            "mfr": "K",
            "cereal_type": "C",
            "calories": 100,
            "protein": 2,
            "fat": 1,
            "sodium": 150,
            "fiber": 2.5,
            "carbo": 12,
            "sugars": 8,
            "potass": 90,
            "vitamins": 25,
            "shelf": 2,
            "weight": 1,
            "cups": 0.75,
            "rating": 42.5,
        }
        cereal_data[field] = value
        db_session.add(Cereal(**cereal_data))

    db_session.commit()


def test_delete_cereal_returns_true_when_cereal_exists(db_session):
    cereal = Cereal(
        name="Test Cereal",
        mfr="K",
        cereal_type="C",
        calories=100,
        protein=2,
        fat=1,
        sodium=150,
        fiber=2.5,
        carbo=12,
        sugars=8,
        potass=90,
        vitamins=25,
        shelf=2,
        weight=1,
        cups=0.75,
        rating=42.5,
    )
    db_session.add(cereal)
    db_session.commit()
    cereal_id = cereal.id

    assert delete_cereal(db_session, cereal_id) is True
    assert db_session.get(Cereal, cereal_id) is None


def test_delete_cereal_returns_false_when_cereal_is_missing(db_session):
    assert delete_cereal(db_session, 999) is False


def _cereal_write(**overrides):
    data = {
        "name": "Created Cereal",
        "mfr": "K",
        "cereal_type": "C",
        "calories": 100,
        "protein": 2,
        "fat": 1,
        "sodium": 150,
        "fiber": None,
        "carbo": 12.0,
        "sugars": None,
        "potass": 90,
        "vitamins": 25,
        "shelf": 2,
        "weight": 1.0,
        "cups": 0.75,
        "rating": 42.5,
    }
    data.update(overrides)
    return CerealWrite(**data)


@pytest.mark.parametrize("requested_id", [None, 999])
def test_create_cereal_persists_payload_and_uses_database_id(
    db_session, requested_id
):
    payload = _cereal_write(id=requested_id)

    result = create_cereal(db_session, payload)

    assert result.id is not None
    if requested_id is not None:
        assert result.id != requested_id

    expected_values = payload.model_dump(exclude={"id"})
    result_values = CerealWrite.model_validate(result).model_dump(exclude={"id"})
    assert result_values == expected_values

    cereal_id = result.id
    db_session.expunge(result)
    persisted_cereal = db_session.get(Cereal, cereal_id)
    assert persisted_cereal is not None
    assert (
        CerealWrite.model_validate(persisted_cereal).model_dump(exclude={"id"})
        == expected_values
    )


def _add_sortable_cereals(db_session):
    zeta = Cereal(
        name="Zeta",
        mfr="K",
        cereal_type="C",
        calories=120,
        protein=3,
        fat=2,
        sodium=200,
        fiber=3.0,
        carbo=15.0,
        sugars=8,
        potass=90,
        vitamins=25,
        shelf=3,
        weight=1.2,
        cups=0.9,
        rating=60.0,
    )
    alpha = Cereal(
        name="Alpha",
        mfr="G",
        cereal_type="H",
        calories=80,
        protein=1,
        fat=0,
        sodium=50,
        fiber=1.0,
        carbo=10.0,
        sugars=2,
        potass=50,
        vitamins=0,
        shelf=1,
        weight=0.8,
        cups=0.5,
        rating=40.0,
    )
    db_session.add_all([zeta, alpha])
    db_session.commit()
    return zeta, alpha


def test_get_list_cereals_returns_all_cereals_without_options(db_session):
    zeta, alpha = _add_sortable_cereals(db_session)

    result = get_list_cereals(db_session, CerealQueryOptions())

    assert {cereal.id for cereal in result} == {zeta.id, alpha.id}


def test_get_list_cereals_returns_empty_list_when_database_is_empty(db_session):
    assert get_list_cereals(db_session, CerealQueryOptions()) == []


@pytest.mark.parametrize(
    ("operator", "value", "expected_names"),
    [
        (FilterOperator.EQ, 120, ["Zeta"]),
        (FilterOperator.NE, 120, ["Alpha"]),
        (FilterOperator.GT, 80, ["Zeta"]),
        (FilterOperator.GTE, 120, ["Zeta"]),
        (FilterOperator.LT, 120, ["Alpha"]),
        (FilterOperator.LTE, 80, ["Alpha"]),
    ],
)
def test_get_list_cereals_applies_numeric_filter_operators(
    db_session, operator, value, expected_names
):
    _add_sortable_cereals(db_session)
    options = CerealQueryOptions(
        filters=[
            FilterCondition(field=FilterField.CALORIES, operator=operator, value=value)
        ]
    )

    result = get_list_cereals(db_session, options)

    assert [cereal.name for cereal in result] == expected_names


@pytest.mark.parametrize(
    ("field", "operator", "value", "expected_names"),
    [
        (FilterField.NAME, FilterOperator.EQ, "Zeta", ["Zeta"]),
        (FilterField.NAME, FilterOperator.NE, "Zeta", ["Alpha"]),
        (FilterField.MFR, FilterOperator.EQ, "G", ["Alpha"]),
        (FilterField.NAME, FilterOperator.CONTAINS, "et", ["Zeta"]),
        (FilterField.NAME, FilterOperator.CONTAINS, "zE", ["Zeta"]),
    ],
)
def test_get_list_cereals_applies_string_filters(
    db_session, field, operator, value, expected_names
):
    _add_sortable_cereals(db_session)
    options = CerealQueryOptions(
        filters=[FilterCondition(field=field, operator=operator, value=value)]
    )

    result = get_list_cereals(db_session, options)

    assert [cereal.name for cereal in result] == expected_names


@pytest.mark.parametrize(
    ("field", "value", "expected_names"),
    [
        (FilterField.NAME, "Zeta", ["Zeta"]),
        (FilterField.MFR, "K", ["Zeta"]),
        (FilterField.TYPE, "C", ["Zeta"]),
        (FilterField.TYPE, "H", ["Alpha"]),
        (FilterField.CALORIES, 120, ["Zeta"]),
        (FilterField.PROTEIN, 3, ["Zeta"]),
        (FilterField.FAT, 2, ["Zeta"]),
        (FilterField.SODIUM, 200, ["Zeta"]),
        (FilterField.FIBER, 3.0, ["Zeta"]),
        (FilterField.CARBO, 15.0, ["Zeta"]),
        (FilterField.SUGARS, 8, ["Zeta"]),
        (FilterField.POTASS, 90, ["Zeta"]),
        (FilterField.VITAMINS, 25, ["Zeta"]),
        (FilterField.SHELF, 3, ["Zeta"]),
        (FilterField.WEIGHT, 1.2, ["Zeta"]),
        (FilterField.CUPS, 0.9, ["Zeta"]),
        (FilterField.RATING, 60.0, ["Zeta"]),
    ],
)
def test_get_list_cereals_filters_each_supported_field(
    db_session, field, value, expected_names
):
    _add_sortable_cereals(db_session)
    options = CerealQueryOptions(
        filters=[FilterCondition(field=field, value=value)]
    )

    result = get_list_cereals(db_session, options)

    assert [cereal.name for cereal in result] == expected_names


def test_get_list_cereals_normalizes_type_for_not_equal_filter(db_session):
    _add_sortable_cereals(db_session)
    options = CerealQueryOptions(
        filters=[
            FilterCondition(
                field=FilterField.TYPE,
                operator=FilterOperator.NE,
                value="C",
            )
        ]
    )

    result = get_list_cereals(db_session, options)

    assert [cereal.name for cereal in result] == ["Alpha"]


@pytest.mark.parametrize(
    ("field", "attribute", "value"),
    [
        (FilterField.FIBER, "fiber", 3.0),
        (FilterField.CARBO, "carbo", 15.0),
        (FilterField.SUGARS, "sugars", 8),
        (FilterField.POTASS, "potass", 90),
    ],
)
def test_get_list_cereals_excludes_nulls_from_not_equal_filters(
    db_session, field, attribute, value
):
    zeta, alpha = _add_sortable_cereals(db_session)
    setattr(alpha, attribute, None)
    db_session.commit()

    equal_options = CerealQueryOptions(
        filters=[
            FilterCondition(field=field, operator=FilterOperator.EQ, value=value)
        ]
    )
    not_equal_options = CerealQueryOptions(
        filters=[
            FilterCondition(field=field, operator=FilterOperator.NE, value=value)
        ]
    )

    assert [
        cereal.name for cereal in get_list_cereals(db_session, equal_options)
    ] == [zeta.name]
    assert get_list_cereals(db_session, not_equal_options) == []


def test_get_list_cereals_combines_filters_with_and(db_session):
    _add_sortable_cereals(db_session)
    options = CerealQueryOptions(
        filters=[
            FilterCondition(field=FilterField.MFR, value="K"),
            FilterCondition(
                field=FilterField.CALORIES,
                operator=FilterOperator.GTE,
                value=100,
            ),
        ]
    )

    result = get_list_cereals(db_session, options)

    assert [cereal.name for cereal in result] == ["Zeta"]

def test_get_list_cereals_contains_returns_empty_when_no_match(db_session):
    _add_sortable_cereals(db_session)

    options = CerealQueryOptions(
        filters=[
            FilterCondition(
                field=FilterField.NAME,
                operator=FilterOperator.CONTAINS,
                value="corn",
            )
        ]
    )

    assert get_list_cereals(db_session, options) == []

def test_get_list_cereals_returns_empty_list_when_no_cereal_matches(db_session):
    _add_sortable_cereals(db_session)
    options = CerealQueryOptions(
        filters=[FilterCondition(field=FilterField.NAME, value="Missing")]
    )

    assert get_list_cereals(db_session, options) == []


@pytest.mark.parametrize(
    ("sort_field", "ascending_names"),
    [
        (SortField.ID, ["Zeta", "Alpha"]),
        (SortField.NAME, ["Alpha", "Zeta"]),
        (SortField.MFR, ["Alpha", "Zeta"]),
        (SortField.TYPE, ["Zeta", "Alpha"]),
        (SortField.CALORIES, ["Alpha", "Zeta"]),
        (SortField.PROTEIN, ["Alpha", "Zeta"]),
        (SortField.FAT, ["Alpha", "Zeta"]),
        (SortField.SODIUM, ["Alpha", "Zeta"]),
        (SortField.FIBER, ["Alpha", "Zeta"]),
        (SortField.CARBO, ["Alpha", "Zeta"]),
        (SortField.SUGARS, ["Alpha", "Zeta"]),
        (SortField.POTASS, ["Alpha", "Zeta"]),
        (SortField.VITAMINS, ["Alpha", "Zeta"]),
        (SortField.SHELF, ["Alpha", "Zeta"]),
        (SortField.WEIGHT, ["Alpha", "Zeta"]),
        (SortField.CUPS, ["Alpha", "Zeta"]),
        (SortField.RATING, ["Alpha", "Zeta"]),
    ],
)
def test_get_list_cereals_sorts_each_supported_field(
    db_session, sort_field, ascending_names
):
    _add_sortable_cereals(db_session)

    ascending = get_list_cereals(
        db_session, CerealQueryOptions(sort_by=sort_field)
    )
    descending = get_list_cereals(
        db_session,
        CerealQueryOptions(
            sort_by=sort_field, sort_direction=SortDirection.DESC
        ),
    )

    assert [cereal.name for cereal in ascending] == ascending_names
    assert [cereal.name for cereal in descending] == list(reversed(ascending_names))