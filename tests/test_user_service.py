import sqlite3

import pytest
from pwdlib import PasswordHash
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.user import User
from app.schemas.usersNsessions import Role
from app.services.user_service import (
    UsernameAlreadyExists,
    auth_user,
    create_user,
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


def _valid_password():
    return "correct-horse-42"


def test_create_user_persists_hashed_password_and_server_defaults(db_session):
    password = _valid_password()

    user = create_user(db_session, "test-user", password)

    assert user is not None
    assert user.id is not None
    assert user.username == "test-user"
    assert user.password_hash != password
    assert PasswordHash.recommended().verify(password, user.password_hash)
    assert user.role == Role.USER
    assert user.is_active is True


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("", _valid_password()),
        ("test-user", ""),
        ("test-user", "p" * 15),
        ("test-user", "p" * 65),
    ],
)
def test_create_user_rejects_invalid_input(db_session, username, password):
    assert create_user(db_session, username, password) is None
    assert db_session.scalar(select(User)) is None


def test_create_user_rejects_duplicate_username(db_session):
    create_user(db_session, "test-user", _valid_password())

    with pytest.raises(UsernameAlreadyExists):
        create_user(db_session, "test-user", _valid_password())

    assert len(db_session.scalars(select(User)).all()) == 1


def test_create_user_translates_commit_time_username_conflict(
    db_session, monkeypatch
):
    def raise_username_conflict():
        raise IntegrityError(
            "INSERT INTO users",
            {},
            sqlite3.IntegrityError("UNIQUE constraint failed: users.username"),
        )

    monkeypatch.setattr(db_session, "commit", raise_username_conflict)

    with pytest.raises(UsernameAlreadyExists):
        create_user(db_session, "racing-user", _valid_password())

    assert db_session.scalar(select(User)) is None


def test_create_user_reraises_other_integrity_errors(db_session, monkeypatch):
    def raise_not_null_error():
        raise IntegrityError(
            "INSERT INTO users",
            {},
            sqlite3.IntegrityError("NOT NULL constraint failed: users.username"),
        )

    monkeypatch.setattr(db_session, "commit", raise_not_null_error)

    with pytest.raises(IntegrityError, match="NOT NULL constraint failed"):
        create_user(db_session, "test-user", _valid_password())

    assert db_session.scalar(select(User)) is None


def test_auth_user_returns_user_for_correct_password(db_session):
    created_user = create_user(db_session, "test-user", _valid_password())

    authenticated_user = auth_user(db_session, "test-user", _valid_password())

    assert authenticated_user is not None
    assert authenticated_user.id == created_user.id


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("missing-user", _valid_password()),
        ("test-user", "incorrect-password-42"),
        ("test-user", "p" * 15),
        ("test-user", "p" * 65),
        ("", _valid_password()),
        ("test-user", ""),
    ],
)
def test_auth_user_rejects_invalid_credentials(db_session, username, password):
    create_user(db_session, "test-user", _valid_password())

    assert auth_user(db_session, username, password) is None


def test_auth_user_rejects_inactive_user(db_session):
    user = create_user(db_session, "test-user", _valid_password())
    assert user is not None
    user.is_active = False
    db_session.commit()

    assert auth_user(db_session, "test-user", _valid_password()) is None


def test_auth_user_persists_replacement_password_hash(db_session, monkeypatch):
    user = create_user(db_session, "test-user", _valid_password())
    assert user is not None

    class RehashingPasswordHash:
        def verify_and_update(self, password, password_hash):
            assert password == _valid_password()
            assert password_hash == user.password_hash
            return True, "replacement-hash"

    class FakePasswordHash:
        @staticmethod
        def recommended():
            return RehashingPasswordHash()

    monkeypatch.setattr(
        "app.services.user_service.PasswordHash",
        FakePasswordHash,
    )

    authenticated_user = auth_user(db_session, "test-user", _valid_password())

    assert authenticated_user is not None
    assert authenticated_user.password_hash == "replacement-hash"
    db_session.expire_all()
    persisted_user = db_session.get(User, user.id)
    assert persisted_user is not None
    assert persisted_user.password_hash == "replacement-hash"
