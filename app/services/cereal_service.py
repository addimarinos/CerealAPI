from sqlalchemy.orm import Session

from app.models.cereal import Cereal


def get_cereal_by_id(db: Session, cereal_id: int) -> Cereal | None:
    return db.get(Cereal, cereal_id)