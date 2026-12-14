import pytest
from pydantic import ValidationError

from app.schemas.filters import (
    CerealQueryOptions,
    FilterCondition,
    FilterField,
    FilterOperator,
    SortDirection,
    SortField,
)


def test_filter_condition_accepts_numeric_comparison():
    condition = FilterCondition(field="fat", operator="gte", value=1)

    assert condition.field is FilterField.FAT
    assert condition.operator is FilterOperator.GTE


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("fat", 1.5),
        ("fiber", 1),
    ],
)
def test_numeric_filter_accepts_integer_or_float_values(field, value):
    condition = FilterCondition(field=field, operator="gte", value=value)

    assert condition.value == value


@pytest.mark.parametrize(
    ("field", "operator", "value"),
    [
        ("mfr", "eq", "K"),
        ("mfr", "ne", "G"),
        ("type", "ne", "H"),
    ],
)
def test_string_filters_accept_equality_operators(field, operator, value):
    condition = FilterCondition(field=field, operator=operator, value=value)

    assert condition.operator.value == operator

def test_name_filter_accepts_contains_operator():
    condition = FilterCondition(
        field="name",
        operator="contains",
        value="corn",
    )

    assert condition.field is FilterField.NAME
    assert condition.operator is FilterOperator.CONTAINS

@pytest.mark.parametrize(
    ("field", "operator", "value"),
    [
        ("type", "gte", "C"),
        ("type", "eq", "warm"),
        ("mfr", "eq", "X"),
        ("fat", "lt", "1"),
        ("unknown", "eq", 1),
        ("calories", "contains", 100),
        ("mfr", "contains", "K"),
        ("type", "contains", "C"),
    ],
)
def test_filter_condition_rejects_invalid_combinations(field, operator, value):
    with pytest.raises(ValidationError):
        FilterCondition(field=field, operator=operator, value=value)


def test_query_options_hold_multiple_filters_and_sorting():
    options = CerealQueryOptions(
        filters=[
            {"field": "fat", "operator": "gte", "value": 1},
            {"field": "type", "value": "C"},
        ],
        sort_by="rating",
        sort_direction="desc",
    )

    assert len(options.filters) == 2
    assert options.sort_by is SortField.RATING
    assert options.sort_direction is SortDirection.DESC


def test_query_options_reject_direction_without_sort_field():
    with pytest.raises(ValidationError, match="sort_direction requires sort_by"):
        CerealQueryOptions(sort_direction="desc")
