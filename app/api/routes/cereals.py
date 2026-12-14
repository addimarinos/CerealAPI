from fastapi import APIRouter, Depends, HTTPException, Response, status, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.schemas.cereal import CerealRead, CerealWrite
from app.db.session import get_db
from app.services import cereal_service
from app.services import auth_service
from app.api import filter_parser

router = APIRouter(prefix="/cereals", tags=["cereals"])


def require_authenticated_user(
        request: Request,
        db: Session = Depends(get_db)
) -> None:
    session_token = request.cookies.get("session")

    if not session_token or not auth_service.is_valid_session(db, session_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Login required"
        )


@router.get("", response_model=list[CerealRead])
def get_cereals(request: Request , db: Session = Depends(get_db)):
    try:
        options = filter_parser.parse_cereal_query(request.query_params)
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, 
            detail=str(err)
        ) from err

    return cereal_service.get_list_cereals(db, options)

@router.get("/{cereal_id}", response_model=CerealRead)
def get_cereal_by_id(cereal_id: int, db: Session = Depends(get_db)):
    cereal = cereal_service.get_cereal_by_id(db, cereal_id)
    if cereal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Cereal not found"
            )
    return cereal

@router.get("/{cereal_id}/picture", response_class=FileResponse)
def get_picture_by_id(cereal_id: int, db: Session = Depends(get_db)):
    path = cereal_service.get_picture_by_id(db, cereal_id)
    if path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Cereal or picture not found"
            )
    
    return FileResponse(path)

@router.post(
    "", 
    response_model=CerealRead,
    dependencies=[Depends(require_authenticated_user)]
)
def post_update_cereal(payload: CerealWrite, response: Response, db: Session = Depends(get_db)):
    
    if payload.id is None:
        cereal = cereal_service.create_cereal(db, payload)
        response.status_code = status.HTTP_201_CREATED
        return cereal
    
    cereal = cereal_service.update_cereal(db, payload.id, payload)
    if cereal is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot create a cereal with a chosen ID"
        )
    return cereal

@router.delete(
    "/{cereal_id}", 
    status_code=status.HTTP_204_NO_CONTENT, 
    response_class=Response,
    dependencies=[Depends(require_authenticated_user)]
)
def delete_cereal(cereal_id: int, db: Session = Depends(get_db)):
    deleted = cereal_service.delete_cereal(db, cereal_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Cereal not found"
            )
    return Response(status_code=status.HTTP_204_NO_CONTENT)