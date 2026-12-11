from sqlalchemy import select
from sqlalchemy.orm import Session
from secrets import token_urlsafe
from hashlib import sha256
from datetime import datetime, timedelta, timezone

from app.models.usersession import UserSession
from app.models.user import User



def is_valid_session(db: Session, cookie: str | None) -> bool:
    if not cookie:
        return False
    cookie_hash = sha256(cookie.encode("utf-8")).hexdigest()

    statement = select(UserSession).where(
        UserSession.token_hash == cookie_hash
    )
    session_record = db.scalar(statement)

    if not session_record:
        return False

    expires_at = session_record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at <= datetime.now(timezone.utc):
        return False

    user = db.get(User, session_record.user_id)

    if user is None or not user.is_active:
        return False

    return True


def create_session(db: Session, user_id: int) -> str | None:
    raw_token = token_urlsafe(32)
    token_hash = sha256(raw_token.encode("utf-8")).hexdigest()

    expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        return None

    db.add(UserSession(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at
    ))
    db.commit()

    return raw_token

def revoke_session(db: Session, cookie: str | None) -> bool:
    if not cookie:
        return False

    cookie_hash = sha256(cookie.encode("utf-8")).hexdigest()
    
    statement = select(UserSession).where(
        UserSession.token_hash == cookie_hash
    )
    session_record = db.scalar(statement)

    if session_record is None:
        return False

    db.delete(session_record)
    db.commit()


    return True