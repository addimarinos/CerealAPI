from fastapi import APIRouter, Depends, HTTPException, Response, status, Request
from sqlalchemy.orm import Session

from app.schemas.usersNsessions import UserCreate, UserLogin, UserRead
from app.db.session import get_db
from app.services.user_service import create_user, auth_user, UsernameAlreadyExists
from app.services.auth_service import revoke_session, create_session


router = APIRouter(prefix="/auth", tags=["auth"])


# Register
@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    try:
        new_user = create_user(db, payload.username, payload.password)
    except UsernameAlreadyExists as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already taken"
        ) from exc
    if new_user is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid registration data"
        )
    return new_user

# Login
@router.post("/login", response_model=UserRead)
def login(payload: UserLogin, response: Response, db: Session = Depends(get_db)):
    if not payload.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid password"
        )

    user = auth_user(db, payload.username, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    token = create_session(db, user.id)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"    
        )
    
    response.set_cookie(
        key="session",
        value=token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=24 * 60 * 60,
        path="/"
    )
    
    return user                                                     
# Logout                                            
@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    cookie = request.cookies.get("session")
    revoke_session(db, cookie)
    response.status_code = status.HTTP_204_NO_CONTENT
    response.delete_cookie(
        key="session",
        path="/",
        httponly=True,
        secure=True,
        samesite="lax"
        )

    return response
