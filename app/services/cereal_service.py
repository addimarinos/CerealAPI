from sqlalchemy.orm import Session
from sqlalchemy import insert, update, delete

from app.models.cereal import Cereal
from app.schemas.filters import CerealQueryOptions
from app.schemas.cereal import CerealWrite


def get_cereal_by_id(db: Session, cereal_id: int) -> Cereal | None:
    return db.get(Cereal, cereal_id)

def create_cereal(db: Session, new_cereal: CerealWrite):
    return 

def update_cereal(db: Session, cereal_id: int, updated_cereal: CerealWrite):
    return

def delete_cereal(db: Session, cereal_id: int) -> bool:
    cereal = db.get(Cereal, cereal_id)
    if cereal is None:
        return False
    db.delete(cereal)
    db.commit()
    return True

def get_list_cereals(db: Session, filters: CerealQueryOptions):
    return