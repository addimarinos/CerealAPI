from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class FilterField(str, Enum):
    NAME = "name"
    MFR = "mfr"
    TYPE = "type"
    CALORIES = "calories"
    PROTEIN = "protein"
    FAT = "fat"
    SODIUM = "sodium"
    FIBER = "fiber"
    CARBO = "carbo"
    SUGARS = "sugars"
    POTASS = "potass"
    VITAMINS = "vitamins"
    SHELF = "shelf"
    WEIGHT = "weight"
    CUPS = "cups"
    RATING = "rating"


class FilterOperator(str, Enum):
    EQ = "eq"
    NE = "ne"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    CONTAINS = "contains"


class SortField(str, Enum):
    ID = "id"
    NAME = "name"
    MFR = "mfr"
    TYPE = "type"
    CALORIES = "calories"
    PROTEIN = "protein"
    FAT = "fat"
    SODIUM = "sodium"
    FIBER = "fiber"
    CARBO = "carbo"
    SUGARS = "sugars"
    POTASS = "potass"
    VITAMINS = "vitamins"
    SHELF = "shelf"
    WEIGHT = "weight"
    CUPS = "cups"
    RATING = "rating"


class SortDirection(str, Enum):
    ASC = "asc"
    DESC = "desc"


NUMERIC_FIELDS = {
    # Integers
    FilterField.CALORIES,
    FilterField.PROTEIN,
    FilterField.FAT,
    FilterField.SODIUM,
    FilterField.SUGARS,
    FilterField.POTASS,
    FilterField.VITAMINS,
    FilterField.SHELF,
    # Floats below
    FilterField.FIBER,
    FilterField.CARBO,
    FilterField.WEIGHT,
    FilterField.CUPS,
    FilterField.RATING,
}
STRING_FIELDS = {FilterField.NAME, FilterField.MFR, FilterField.TYPE}
RANGE_OPERATORS = {
    FilterOperator.GT,
    FilterOperator.GTE,
    FilterOperator.LT,
    FilterOperator.LTE,
}
MANUFACTURERS = {"A", "G", "K", "N", "P", "Q", "R"}


class FilterCondition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: FilterField
    operator: FilterOperator = FilterOperator.EQ
    value: str | int | float

    @model_validator(mode="after")
    def validate_field_operator_value(self) -> "FilterCondition":
        if self.operator == FilterOperator.CONTAINS and self.field != FilterField.NAME:
            raise ValueError(
                f"Operator contains is only valid for the name field "
            )
        if self.field in NUMERIC_FIELDS:
            if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
                raise ValueError(f"{self.field.value} requires a numeric value")
        elif self.field in STRING_FIELDS:
            if not isinstance(self.value, str):
                raise ValueError(f"{self.field.value} requires a string value")
            if self.operator in RANGE_OPERATORS:
                raise ValueError(
                    f"Operator {self.operator.value!r} is not valid for "
                    f"string field {self.field.value!r}"
                )

        if self.field == FilterField.MFR and self.value not in MANUFACTURERS:
            raise ValueError(f"Invalid manufacturer code: {self.value!r}")
        if self.field == FilterField.TYPE and self.value not in {"C", "H"}:
            raise ValueError("type must be 'C' for cold or 'H' for hot")
        if self.field == FilterField.NAME and not self.value.strip():
            raise ValueError("name filter cannot be empty")

        return self


class CerealQueryOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    filters: list[FilterCondition] = Field(default_factory=list)
    sort_by: SortField | None = None
    sort_direction: SortDirection = SortDirection.ASC

    @model_validator(mode="after")
    def validate_sort_options(self) -> "CerealQueryOptions":
        if self.sort_by is None and self.sort_direction != SortDirection.ASC:
            raise ValueError("sort_direction requires sort_by")
        return self
