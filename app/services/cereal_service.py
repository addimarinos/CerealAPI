from pathlib import Path
import re

from sqlalchemy.orm import Session
from sqlalchemy import insert, update, delete, select

from app.models.cereal import Cereal
from app.schemas.filters import CerealQueryOptions, FilterField, SortField, SortDirection, FilterOperator
from app.schemas.cereal import CerealWrite

SORT_COLUMNS_MAPPING = {
    SortField.ID: Cereal.id,
    SortField.NAME: Cereal.name,
    SortField.MFR: Cereal.mfr,
    SortField.TYPE: Cereal.cereal_type,
    SortField.CALORIES: Cereal.calories,
    SortField.PROTEIN: Cereal.protein,
    SortField.FAT: Cereal.fat,
    SortField.SODIUM: Cereal.sodium,
    SortField.FIBER: Cereal.fiber,
    SortField.CARBO: Cereal.carbo,
    SortField.SUGARS: Cereal.sugars,
    SortField.POTASS: Cereal.potass,
    SortField.VITAMINS: Cereal.vitamins,
    SortField.SHELF: Cereal.shelf,
    SortField.WEIGHT: Cereal.weight,
    SortField.CUPS: Cereal.cups,
    SortField.RATING: Cereal.rating
}
FILTER_FIELD_MAPPING = {
    FilterField.NAME: Cereal.name,
    FilterField.MFR: Cereal.mfr,
    FilterField.TYPE: Cereal.cereal_type,
    FilterField.CALORIES: Cereal.calories,
    FilterField.PROTEIN: Cereal.protein,
    FilterField.FAT: Cereal.fat,
    FilterField.SODIUM: Cereal.sodium,
    FilterField.FIBER: Cereal.fiber,
    FilterField.CARBO: Cereal.carbo,
    FilterField.SUGARS: Cereal.sugars,
    FilterField.POTASS: Cereal.potass,
    FilterField.VITAMINS: Cereal.vitamins,
    FilterField.SHELF: Cereal.shelf,
    FilterField.WEIGHT: Cereal.weight,
    FilterField.CUPS: Cereal.cups,
    FilterField.RATING: Cereal.rating
}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}

DATA_DIR_PICS = Path(__file__).resolve().parents[2] / "data" / "Cereal Pictures"




def get_cereal_by_id(db: Session, cereal_id: int) -> Cereal | None:
    return db.get(Cereal, cereal_id)

def create_cereal(db: Session, new_cereal: CerealWrite):
    data = new_cereal.model_dump(exclude={"id"})

    cereal = Cereal(**data)
    db.add(cereal)
    db.commit()
    db.refresh(cereal)
    return cereal

def update_cereal(db: Session, cereal_id: int, updated_cereal: CerealWrite):
    cereal = db.get(Cereal, cereal_id)
    if cereal is None:
        return None

    data = updated_cereal.model_dump(exclude={"id"})
    for field, value in data.items():
        setattr(cereal, field, value)

    db.commit()
    db.refresh(cereal)
    return cereal

def delete_cereal(db: Session, cereal_id: int) -> bool:
    cereal = db.get(Cereal, cereal_id)
    if cereal is None:
        return False
    db.delete(cereal)
    db.commit()
    return True

def get_list_cereals(db: Session, options: CerealQueryOptions):
    statement = select(Cereal) 

    criteria = []
    for condition in options.filters:
        column = FILTER_FIELD_MAPPING[condition.field]

        match condition.operator:
            case FilterOperator.CONTAINS:
                criteria.append(column.icontains(condition.value, autoescape=True))
            case FilterOperator.EQ:
                criteria.append(column == condition.value)
            case FilterOperator.NE:
                criteria.append(column != condition.value)
            case FilterOperator.GT:
                criteria.append(column > condition.value)
            case FilterOperator.GTE:
                criteria.append(column >= condition.value)
            case FilterOperator.LT:
                criteria.append(column < condition.value)
            case FilterOperator.LTE:
                criteria.append(column <= condition.value)
    
    if criteria:
        statement = statement.where(*criteria)

    if options.sort_by is not None:
        column = SORT_COLUMNS_MAPPING[options.sort_by]
        order = (
            column.desc()
            if options.sort_direction == SortDirection.DESC
            else column.asc()
        )
        statement = statement.order_by(order)
    
    return db.scalars(statement).all()

def get_picture_by_id(db: Session, cereal_id: int) -> Path | None:
    cereal = db.get(Cereal, cereal_id)
    if cereal is None:
        return None

    stripped_name = re.sub(r"\s+", "", cereal.name).lower()
    
    for file in DATA_DIR_PICS.iterdir():
        if not file.is_file() or file.suffix.lower() not in IMAGE_EXTENSIONS:
            continue

        stripped_filename = re.sub(r"\s+", "", file.stem).lower()

        if stripped_name == stripped_filename:
            return file
    
    return None