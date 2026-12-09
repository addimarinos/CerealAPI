from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas.cereal import CerealRead
from app.db.session import get_db
from app.services import cereal_service


router = APIRouter(prefix="/cereals", tags=["cereals"])




@router.get("/{cereal_id}", response_model=CerealRead)
def get_cereal_by_id(cereal_id: int, db: Session = Depends(get_db)):
    cereal = cereal_service.get_cereal_by_id(db, cereal_id)
    if cereal is None:
        raise HTTPException(status_code=404, detail="Cereal not found")
    return cereal