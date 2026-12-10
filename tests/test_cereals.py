import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.cereal import Cereal
from app.services.cereal_service import delete_cereal, get_cereal_by_id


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


def test_get_cereal_by_id_returns_existing_cereal(db_session):
    cereal = Cereal(
        name="Test Cereal",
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

    result = get_cereal_by_id(db_session, cereal.id)

    assert result is cereal


def test_get_cereal_by_id_returns_none_when_missing(db_session):
    assert get_cereal_by_id(db_session, 999) is None


def test_delete_cereal_returns_true_when_cereal_exists(db_session):
    cereal = Cereal(
        name="Test Cereal",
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
    cereal_id = cereal.id

    assert delete_cereal(db_session, cereal_id) is True
    assert db_session.get(Cereal, cereal_id) is None


def test_delete_cereal_returns_false_when_cereal_is_missing(db_session):
    assert delete_cereal(db_session, 999) is False