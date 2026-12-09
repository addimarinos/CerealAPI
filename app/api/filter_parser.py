from collections.abc import Mapping
from pydantic import ValidationError

from app.schemas.filters import *

def parse_cereal_query(query_params: Mapping[str, str]) -> CerealQueryOptions:
    params = dict(query_params)
    sort_by = params.pop("sort_by", None)
    sort_direction = params.pop("sort_direction", "asc")


    filters: list[FilterCondition] = []
    for key, value in params.items():

        field_name, seperator, operator_name = key.partition("__")
        if not seperator:
            operator_name = "eq"

        try:
            filter_field = FilterField(field_name)
            filter_operator = FilterOperator(operator_name)
        except ValueError as err:
            raise ValueError(f"Unsupported filter: {key!r}") from err

        if filter_field in NUMERIC_FIELDS:
            try:
                parse_value = int(value)
            except ValueError:
                try:
                    parse_value = float(value)
                except ValueError as err:
                    raise ValueError(
                        f"Filter {field_name!r} requires a numeric value"
                        ) from err
        else:
            parse_value = value

        try:
            filter_condition = FilterCondition(
                field=filter_field,
                operator=filter_operator,
                value=parse_value,
            )
        except ValidationError as err:
            raise ValueError(f"Invalid filter {key!r}: {err}") from err

        filters.append(filter_condition)

    try:
        return CerealQueryOptions(
            filters=filters,
            sort_by=sort_by,
            sort_direction=sort_direction,
        )
    except ValidationError as err:
        raise ValueError(f"Invalid sorting options: {err}") from err
