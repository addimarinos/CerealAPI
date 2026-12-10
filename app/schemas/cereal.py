from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CerealRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    mfr: str
    cereal_type: str = Field(serialization_alias="type")

    calories: int
    protein: int
    fat: int
    sodium: int
    fiber: float | None
    carbo: float | None
    sugars: int | None
    potass: int | None
    vitamins: int
    shelf: int
    weight: float
    cups: float
    rating: float


class CerealWrite(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    name: str
    mfr: Literal["A", "G", "K", "N", "P", "Q", "R"]
    cereal_type: Literal["C", "H"] = Field(serialization_alias="type")

    calories: int
    protein: int
    fat: int
    sodium: int
    fiber: float | None
    carbo: float | None
    sugars: int | None
    potass: int | None
    vitamins: Literal[0, 25, 50, 100]
    shelf: Literal[1, 2, 3]
    weight: float
    cups: float
    rating: float