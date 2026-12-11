from datetime import datetime, timedelta, timezone
from hashlib import sha256

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.user import User
from app.models.usersession import UserSession
from app.services.auth_service import (
    create_session,
    is_valid_session,
    revoke_session,
)


@pytest.fixture
def db_session():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)
    with Session(test_engine) as session:
        yield session
    test_engine.dispose()


def _create_user(db_session, username="test-user", is_active=True):
    user = User(
        username=username,
        password_hash="not-a-real-password-hash",
        is_active=is_active,
    )
    db_session.add(user)
    db_session.commit()
    return user


def test_create_session_stores_token_hash_and_returns_valid_token(db_session):
    user = _create_user(db_session)

    raw_token = create_session(db_session, user.id)

    assert raw_token is not None
    session_record = db_session.scalar(
        select(UserSession).where(UserSession.user_id == user.id)
    )
    assert session_record is not None
    assert session_record.token_hash == sha256(
        raw_token.encode("utf-8")
    ).hexdigest()
    assert session_record.token_hash != raw_token
    assert is_valid_session(db_session, raw_token) is True


@pytest.mark.parametrize("cookie", [None, "", "unknown-token"])
def test_is_valid_session_rejects_missing_or_unknown_tokens(db_session, cookie):
    assert is_valid_session(db_session, cookie) is False


def test_is_valid_session_rejects_expired_session(db_session):
    user = _create_user(db_session)
    raw_token = "expired-token"
    db_session.add(
        UserSession(
            user_id=user.id,
            token_hash=sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
        )
    )
    db_session.commit()

    assert is_valid_session(db_session, raw_token) is False


def test_is_valid_session_rejects_inactive_user(db_session):
    user = _create_user(db_session, is_active=False)
    raw_token = "inactive-user-token"
    db_session.add(
        UserSession(
            user_id=user.id,
            token_hash=sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
    )
    db_session.commit()

    assert is_valid_session(db_session, raw_token) is False


def test_create_session_rejects_missing_or_inactive_user(db_session):
    inactive_user = _create_user(db_session, is_active=False)

    assert create_session(db_session, 999) is None
    assert create_session(db_session, inactive_user.id) is None


def test_revoke_session_deletes_session_and_invalidates_token(db_session):
    user = _create_user(db_session)
    raw_token = create_session(db_session, user.id)
    assert raw_token is not None

    assert revoke_session(db_session, raw_token) is True
    assert is_valid_session(db_session, raw_token) is False
    assert db_session.scalar(select(UserSession)) is None


@pytest.mark.parametrize("cookie", [None, "", "unknown-token"])
def test_revoke_session_returns_false_for_missing_or_unknown_tokens(
    db_session, cookie
):
    assert revoke_session(db_session, cookie) is False
