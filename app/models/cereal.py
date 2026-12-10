from sqlalchemy import Float, Integer, String, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Cereal(Base):
    __tablename__ = "cereals"
    __table_args__ = (
        CheckConstraint("shelf IN (1, 2, 3)", name="ck_cereal_shelf"),
        CheckConstraint("vitamins IN (0, 25, 50, 100)", name="ck_cereals_vitamins"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    mfr: Mapped[str] = mapped_column(String(1))
    cereal_type: Mapped[str] = mapped_column("type", String(1))

    calories: Mapped[int] = mapped_column(Integer)
    protein: Mapped[int] = mapped_column(Integer)
    fat: Mapped[int] = mapped_column(Integer)
    sodium: Mapped[int] = mapped_column(Integer)
    fiber: Mapped[float | None] = mapped_column(Float, nullable=True)
    carbo: Mapped[float | None] = mapped_column(Float, nullable=True)
    sugars: Mapped[int | None] = mapped_column(Integer, nullable=True)
    potass: Mapped[int | None] = mapped_column(Integer, nullable=True)
    vitamins: Mapped[int] = mapped_column(Integer)
    shelf: Mapped[int] = mapped_column(Integer)
    weight: Mapped[float] = mapped_column(Float)
    cups: Mapped[float] = mapped_column(Float)
    rating: Mapped[float] = mapped_column(Float)