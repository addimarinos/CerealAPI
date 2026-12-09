from collections.abc import Mapping

from app.schemas.filters import CerealQueryOptions


def parse_cereal_query(query_params: Mapping[str, str]) -> CerealQueryOptions:

    for key, value in query_params.items():
        if key in {"sort_by, sort_direction"}:
            continue

    
    return CerealQueryOptions()
