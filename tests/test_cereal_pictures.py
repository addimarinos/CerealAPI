import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.cereal import Cereal
from app.services import cereal_service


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
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def _create_cereal(db_session, name):
    cereal = Cereal(
        name=name,
        mfr="K",
        cereal_type="C",
        calories=100,
        protein=2,
        fat=1,
        sodium=150,
        fiber=2.5,
        carbo=12,
        sugars=8,
        potass=90,
        vitamins=25,
        shelf=2,
        weight=1,
        cups=0.75,
        rating=42.5,
    )
    db_session.add(cereal)
    db_session.commit()
    return cereal


def test_get_cereal_picture_returns_matching_image_publicly(
    client, db_session, tmp_path, monkeypatch
):
    cereal = _create_cereal(db_session, "Test Cereal")
    image_directory = tmp_path / "pictures"
    image_directory.mkdir()
    image_bytes = b"fake-png-image-data"
    (image_directory / "testcereal.PNG").write_bytes(image_bytes)
    monkeypatch.setattr(cereal_service, "DATA_DIR_PICS", image_directory)

    response = client.get(f"/cereals/{cereal.id}/picture")

    assert response.status_code == 200
    assert response.content == image_bytes
    assert response.headers["content-type"] == "image/png"


def test_get_cereal_picture_returns_404_for_missing_cereal(
    client, tmp_path, monkeypatch
):
    image_directory = tmp_path / "pictures"
    image_directory.mkdir()
    monkeypatch.setattr(cereal_service, "DATA_DIR_PICS", image_directory)

    response = client.get("/cereals/999/picture")

    assert response.status_code == 404
    assert response.json()["detail"] == "Cereal or picture not found"


def test_get_cereal_picture_returns_404_when_cereal_has_no_picture(
    client, db_session, tmp_path, monkeypatch
):
    cereal = _create_cereal(db_session, "No Picture Cereal")
    image_directory = tmp_path / "pictures"
    image_directory.mkdir()
    monkeypatch.setattr(cereal_service, "DATA_DIR_PICS", image_directory)

    response = client.get(f"/cereals/{cereal.id}/picture")

    assert response.status_code == 404
    assert response.json()["detail"] == "Cereal or picture not found"


def test_get_cereal_picture_ignores_non_image_files(
    client, db_session, tmp_path, monkeypatch
):
    cereal = _create_cereal(db_session, "Text File Cereal")
    image_directory = tmp_path / "pictures"
    image_directory.mkdir()
    (image_directory / "Text File Cereal.txt").write_text("not an image")
    monkeypatch.setattr(cereal_service, "DATA_DIR_PICS", image_directory)

    response = client.get(f"/cereals/{cereal.id}/picture")

    assert response.status_code == 404
