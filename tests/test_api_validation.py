import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.routes.cereals import require_authenticated_user
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.cereal import Cereal
from app.services import cereal_service


FAKE_CEREAL = Cereal(
        id=3,
        name="Test Cereal",
        mfr="K",
        cereal_type="C",
        calories=100,
        protein=2,
        fat=1,
        sodium=150,
        fiber=2.5,
        carbo=12.0,
        sugars=8,
        potass=90,
        vitamins=25,
        shelf=2,
        weight=1.0,
        cups=0.75,
        rating=42.5,
    )
FAKE_CEREAL_NO_ID = Cereal(
        name="Test Cereal no id",
        mfr="K",
        cereal_type="C",
        calories=100,
        protein=2,
        fat=1,
        sodium=150,
        fiber=2.5,
        carbo=12.0,
        sugars=8,
        potass=90,
        vitamins=25,
        shelf=2,
        weight=1.0,
        cups=0.75,
        rating=42.5,
    )

@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    test_engine.dispose()

@pytest.mark.parametrize(
    "params",
    [
        {"fat__gte": "1"},
        {"potass__gt": "3"},
        {"mfr__eq": "K"},
        {"type__eq": "C", "mfr__eq": "K", "fat__gte": "1"},
        {"sort_by": "fat", "sort_direction": "asc"},
        {"sort_by": "id", "sort_direction": "desc"},
        {}
    ],
)
def test_get_cereal_returns_200_for_valid_filters(client, params):
    response = client.get("/cereals", params=params)

    assert response.status_code == 200

@pytest.mark.parametrize(
    "params",
    [
        {"fat__gte": "high"},
        {"unknown": "1"},
        {"mfr__gt": "K"},
        {"mfr": "X"},
        {"type": "warm"},
        {"sort_by": "unknown"},
        {"sort_by": "fat", "sort_direction": "sideways"},
        {"sort_direction": "desc"},
        {"sort_by": ""},
        {"sort_direction": ""},
    ],
)
def test_get_cereals_returns_422_for_invalid_filters(client, params):
    response = client.get("/cereals", params=params)

    assert response.status_code == 422


def test_get_cereal_returns_200_for_valid_id(client, monkeypatch):
    monkeypatch.setattr(
        cereal_service,
        "get_cereal_by_id",
        lambda _db, cereal_id: FAKE_CEREAL if cereal_id == 3 else None,
    )

    response = client.get("/cereals/3")
    assert response.status_code == 200
    assert response.json()["id"] == 3
    assert response.json()["type"] == "C"


def test_get_cereal_returns_422_for_non_integer_id(client):
    response = client.get("/cereals/not-an-id")

    assert response.status_code == 422


def test_get_cereal_returns_404_for_missing_integer_id(client):
    response = client.get("/cereals/999")

    assert response.status_code == 404


def test_delete_cereal_returns_204_for_successfull_deletion(client, monkeypatch):
    app.dependency_overrides[require_authenticated_user] = lambda: None
    monkeypatch.setattr(
        cereal_service,
        "delete_cereal",
        lambda _db, cereal_id: True if cereal_id == 3 else False
    )

    response = client.delete("/cereals/3")
    assert response.status_code == 204

def test_delete_cereal_returns_404_for_missing_integer_id(client):
    app.dependency_overrides[require_authenticated_user] = lambda: None
    response = client.delete("/cereals/999")

    assert response.status_code == 404


def test_delete_cereal_requires_authentication(client):
    response = client.delete("/cereals/999")

    assert response.status_code == 401

def test_post_cereal_requires_authentication(client):
    response = client.post("/cereals")

    assert response.status_code == 401

def test_post_cereal_returns_201_creating_cereal_with_no_id(client, monkeypatch):
    app.dependency_overrides[require_authenticated_user] = lambda: None
    monkeypatch.setattr(
            cereal_service,
            "create_cereal",
            lambda _db, cereal: FAKE_CEREAL if not cereal.id else None,
        )
    response = client.post(
        "/cereals",
        json={
            "name": "Fake cereal no id",
            "mfr":"K",
            "cereal_type":"C",
            "calories": 100,
            "protein": 2,
            "fat": 1,
            "sodium": 150,
            "fiber": 2.5,
            "carbo": 12.0,
            "sugars": 8,
            "potass": 90,
            "vitamins": 25,
            "shelf": 2,
            "weight": 1.0,
            "cups": 0.75,
            "rating": 42.5,
        },
    )
    
    assert response.status_code == 201
    assert response.json()["id"] == 3

def test_post_cereal_returns_200_for_valid_id_updating_cereal(client, monkeypatch):
    app.dependency_overrides[require_authenticated_user] = lambda: None
    monkeypatch.setattr(
            cereal_service,
            "update_cereal",
            lambda _db, cereal_id, cereal: FAKE_CEREAL
            if cereal_id == 3 else None,
        )
    response = client.post(
        "/cereals",
        json={
            "id": 3,
            "name": "Fake cereal no id",
            "mfr":"K",
            "cereal_type":"C",
            "calories": 100,
            "protein": 2,
            "fat": 1,
            "sodium": 150,
            "fiber": 2.5,
            "carbo": 12.0,
            "sugars": 8,
            "potass": 90,
            "vitamins": 25,
            "shelf": 2,
            "weight": 1.0,
            "cups": 0.75,
            "rating": 42.5,
        },
    )
    
    assert response.status_code == 200
    assert response.json()["id"] == 3


def test_post_cereal_returns_422_for_invalid_request_body(client):
    app.dependency_overrides[require_authenticated_user] = lambda: None
    response = client.post(
        "/cereals",
        json={
            "name": "Invalid Cereal",
            "mfr": "K",
            "cereal_type": "C",
            "calories": "not-a-number",
            "protein": 2,
            "fat": 1,
            "sodium": 150,
            "fiber": 2.5,
            "carbo": 12,
            "sugars": 8,
            "potass": 90,
            "vitamins": 25,
            "shelf": 2,
            "weight": 1,
            "cups": 0.75,
            "rating": 42.5,
        },
    )

    assert response.status_code == 422


def test_post_cereal_returns_409_for_unknown_supplied_id(client):
    app.dependency_overrides[require_authenticated_user] = lambda: None
    response = client.post(
        "/cereals",
        json={
            "id": 999,
            "name": "Unknown ID Cereal",
            "mfr": "K",
            "cereal_type": "C",
            "calories": 100,
            "protein": 2,
            "fat": 1,
            "sodium": 150,
            "fiber": 2.5,
            "carbo": 12,
            "sugars": 8,
            "potass": 90,
            "vitamins": 25,
            "shelf": 2,
            "weight": 1,
            "cups": 0.75,
            "rating": 42.5,
        },
    )

    assert response.status_code == 409


def test_post_cereal_returns_422_when_required_field_is_missing(client):
    app.dependency_overrides[require_authenticated_user] = lambda: None
    response = client.post(
        "/cereals",
        json={
            "mfr": "K",
            "cereal_type": "C",
            "calories": 100,
            "protein": 2,
            "fat": 1,
            "sodium": 150,
            "fiber": 2.5,
            "carbo": 12,
            "sugars": 8,
            "potass": 90,
            "vitamins": 25,
            "shelf": 2,
            "weight": 1,
            "cups": 0.75,
            "rating": 42.5,
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("mfr", "X"),
        ("cereal_type", "warm"),
    ],
)
def test_post_cereal_returns_422_for_unsupported_categories(client, field, value):
    app.dependency_overrides[require_authenticated_user] = lambda: None
    body = {
        "name": "Invalid Cereal",
        "mfr": "K",
        "cereal_type": "C",
        "calories": 100,
        "protein": 2,
        "fat": 1,
        "sodium": 150,
        "fiber": 2.5,
        "carbo": 12,
        "sugars": 8,
        "potass": 90,
        "vitamins": 25,
        "shelf": 2,
        "weight": 1,
        "cups": 0.75,
        "rating": 42.5,
    }
    body[field] = value

    response = client.post("/cereals", json=body)

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("shelf", 0),
        ("shelf", 4),
        ("vitamins", -1),
        ("vitamins", 75),
    ],
)
def test_post_cereal_returns_422_for_invalid_shelf_or_vitamins(client, field, value):
    app.dependency_overrides[require_authenticated_user] = lambda: None
    body = {
        "name": "Invalid Nutrient Cereal",
        "mfr": "K",
        "cereal_type": "C",
        "calories": 100,
        "protein": 2,
        "fat": 1,
        "sodium": 150,
        "fiber": 2.5,
        "carbo": 12,
        "sugars": 8,
        "potass": 90,
        "vitamins": 25,
        "shelf": 2,
        "weight": 1,
        "cups": 0.75,
        "rating": 42.5,
    }
    body[field] = value

    response = client.post("/cereals", json=body)

    assert response.status_code == 422
