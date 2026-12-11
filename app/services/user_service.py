from sqlalchemy import select, exists
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from pwdlib import PasswordHash

from app.models.user import User

class UsernameAlreadyExists(Exception): pass


def create_user(db: Session, username: str, pwd: str) -> User | None:
    if not username or not pwd or not (16 <= len(pwd) <= 64):
        return None

    username_exists = db.scalar(
        select(exists().where(User.username == username))
    )
    if username_exists:
        raise UsernameAlreadyExists
    
    ph = PasswordHash.recommended()
    hashed_pwd = ph.hash(pwd)
    user = User(
        username=username,
        password_hash=hashed_pwd
    )
    try:
        db.add(user)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if "UNIQUE constraint failed: users.username" in str(exc.orig):
            raise UsernameAlreadyExists from exc
        raise

    db.refresh(user)
    return user


def auth_user(db: Session, username: str, pwd: str) -> User | None:
    if not username or not pwd or not (16 <= len(pwd) <= 64):
            return None
    
    user = db.scalar(
         select(User).where(User.username == username)
    )
    if user is None or not user.is_active:
        return None
    
    ph = PasswordHash.recommended()
    valid, updated_hash = ph.verify_and_update(pwd, user.password_hash)
    if not valid:
        return None
    
    if updated_hash is not None: 
        user.password_hash = updated_hash
        db.commit()
        db.refresh(user)

    return user