from app.api.filter_parser import parse_cereal_query
from app.schemas.filters import CerealQueryOptions


def test_empty_query_returns_default_options():
    options = parse_cereal_query({})

    assert options == CerealQueryOptions()


