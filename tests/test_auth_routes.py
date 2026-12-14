from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.models.usersession import UserSession


PASSWORD = "correct-horse-42"


@pytest.fixture
def test_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    with Session(test_engine) as session:
        yield session


@pytest.fixture
def client(test_engine):
    def override_get_db():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _registration_payload(**overrides):
    payload = {"username": "test-user", "password": PASSWORD}
    payload.update(overrides)
    return payload


def _register_user(client):
    response = client.post("/auth/register", json=_registration_payload())
    assert response.status_code == 201
    return response.json()


def test_register_creates_user_and_returns_only_public_fields(client, db_session):
    response = client.post("/auth/register", json=_registration_payload())

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "username", "role", "is_active"}
    assert body["id"] > 0
    assert body["username"] == "test-user"
    assert body["role"] == "user"
    assert body["is_active"] is True
    assert "password" not in body
    assert "password_hash" not in body
    assert "session" not in client.cookies

    user = db_session.get(User, body["id"])
    assert user is not None
    assert user.password_hash != PASSWORD
    assert PasswordHash.recommended().verify(PASSWORD, user.password_hash)


def test_register_rejects_duplicate_username_with_conflict(client, db_session):
    _register_user(client)

    response = client.post("/auth/register", json=_registration_payload())

    assert response.status_code == 409
    assert response.json()["detail"] == "Username already taken"
    assert db_session.scalar(select(func.count()).select_from(User)) == 1


@pytest.mark.parametrize(
    "payload",
    [
        {"username": "u", "password": PASSWORD},
        {"username": "valid-user", "password": "short"},
        {"username": "valid-user", "password": "p" * 65},
        {
            "username": "valid-user",
            "password": PASSWORD,
            "role": "admin",
        },
        {
            "username": "valid-user",
            "password": PASSWORD,
            "is_active": False,
        },
    ],
)
def test_register_rejects_invalid_or_unexpected_fields(client, payload):
    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422


def test_login_sets_secure_session_cookie_and_does_not_return_token(
    client, db_session
):
    registered_user = _register_user(client)

    response = client.post(
        "/auth/login",
        json={"username": "test-user", "password": PASSWORD},
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"id", "username", "role", "is_active"}
    assert body["id"] == registered_user["id"]
    assert "password" not in body
    assert "password_hash" not in body

    cookie_header = response.headers["set-cookie"]
    assert "session=" in cookie_header
    assert "httponly" in cookie_header.lower()
    assert "secure" in cookie_header.lower()
    assert "samesite=lax" in cookie_header.lower()
    assert "max-age=86400" in cookie_header.lower()
    assert "path=/" in cookie_header.lower()

    raw_token = client.cookies.get("session")
    assert raw_token
    session_record = db_session.scalar(
        select(UserSession).where(UserSession.user_id == body["id"])
    )
    assert session_record is not None
    assert session_record.token_hash == sha256(
        raw_token.encode("utf-8")
    ).hexdigest()
    assert session_record.token_hash != raw_token


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("unknown-user", PASSWORD),
        ("test-user", "incorrect-password-42"),
    ],
)
def test_login_rejects_invalid_credentials_without_setting_cookie(
    client, username, password
):
    if username == "test-user":
        _register_user(client)

    response = client.post(
        "/auth/login",
        json={"username": username, "password": password},
    )

    assert response.status_code == 401
    assert "set-cookie" not in response.headers


def test_login_rejects_empty_password(client):
    response = client.post(
        "/auth/login",
        json={"username": "test-user", "password": ""},
    )

    assert response.status_code == 401
    assert "set-cookie" not in response.headers


def test_login_does_not_set_cookie_when_session_creation_fails(
    client, monkeypatch
):
    _register_user(client)
    monkeypatch.setattr("app.api.routes.auth.create_session", lambda *_args: None)

    response = client.post(
        "/auth/login",
        json={"username": "test-user", "password": PASSWORD},
    )

    assert response.status_code == 401
    assert "set-cookie" not in response.headers


def test_logout_revokes_session_clears_cookie_and_returns_no_content(
    client, db_session
):
    _register_user(client)
    login_response = client.post(
        "/auth/login",
        json={"username": "test-user", "password": PASSWORD},
    )
    assert login_response.status_code == 200
    raw_token = client.cookies.get("session")
    assert raw_token

    response = client.post("/auth/logout")

    assert response.status_code == 204
    assert response.content == b""
    assert "session" not in client.cookies
    clear_cookie = response.headers["set-cookie"].lower()
    assert "session=" in clear_cookie
    assert "max-age=0" in clear_cookie
    assert "path=/" in clear_cookie
    assert db_session.scalar(select(func.count()).select_from(UserSession)) == 0


@pytest.mark.parametrize("cookie", [None, "invalid-session-token"])
def test_logout_without_valid_session_still_clears_cookie(client, cookie):
    if cookie is not None:
        client.cookies.set("session", cookie, path="/")

    response = client.post("/auth/logout")

    assert response.status_code == 204
    assert response.content == b""
    assert "session=" in response.headers["set-cookie"].lower()
    assert "max-age=0" in response.headers["set-cookie"].lower()
