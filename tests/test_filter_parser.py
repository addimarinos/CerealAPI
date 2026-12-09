import pytest

from app.api.filter_parser import parse_cereal_query
from app.schemas.filters import (
    CerealQueryOptions,
    FilterField,
    FilterOperator,
    SortDirection,
    SortField,
)


def test_empty_query_returns_default_options():
    options = parse_cereal_query({})

    assert options == CerealQueryOptions()


def test_parses_multiple_filters_and_sort_options():
    options = parse_cereal_query(
        {
            "fat__gte": "1.5",
            "type": "cold",
            "sort_by": "rating",
            "sort_direction": "desc",
        }
    )

    assert [(item.field, item.operator, item.value) for item in options.filters] == [
        (FilterField.FAT, FilterOperator.GTE, 1.5),
        (FilterField.TYPE, FilterOperator.EQ, "cold"),
    ]
    assert options.sort_by is SortField.RATING
    assert options.sort_direction is SortDirection.DESC

@pytest.mark.parametrize(
    "query_params",
    [
        {"sort_by": ""},
        {"sort_direction": ""},
    ],
)
def test_rejects_empty_sort_values(query_params):
    with pytest.raises(ValueError, match="Invalid sorting options"):
        parse_cereal_query(query_params)


def test_rejects_non_numeric_filter_value():
    with pytest.raises(ValueError, match="requires a numeric value"):
        parse_cereal_query({"fat__gte": "high"})


def test_rejects_unsupported_filter_operator():
    with pytest.raises(ValueError, match="Unsupported filter"):
        parse_cereal_query({"fat__between": "1"})


def test_rejects_range_operator_for_string_filter():
    with pytest.raises(ValueError, match="not valid for string field"):
        parse_cereal_query({"type__gte": "cold"})


def test_rejects_invalid_sort_field():
    with pytest.raises(ValueError, match="Invalid sorting options"):
        parse_cereal_query({"sort_by": "unknown"})


