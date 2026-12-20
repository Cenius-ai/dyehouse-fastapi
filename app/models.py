"""ORM models: User, Recipe and Swatch.

Every private record carries a user_id and is queried through it, so one dyer's
library is unreachable from another account. Deleting a recipe cascades to its
swatches (their image files are removed by the router before the delete).
"""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    """Naive UTC timestamp - stored consistently so sorting never mixes zones."""
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("length(email) > 3", name="ck_users_email_len"),
        CheckConstraint("role IN ('admin', 'member')", name="ck_users_role"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="member")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    recipes: Mapped[list["Recipe"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan", passive_deletes=True
    )
    swatches: Mapped[list["Swatch"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan", passive_deletes=True
    )


class Recipe(Base):
    __tablename__ = "recipes"
    __table_args__ = (
        CheckConstraint("length(name) > 0", name="ck_recipes_name_len"),
        CheckConstraint("length(plant_source) > 0", name="ck_recipes_plant_len"),
        CheckConstraint("fibre_weight_g >= 0", name="ck_recipes_weight"),
        CheckConstraint(
            "mordant_ratio_pct >= 0 AND mordant_ratio_pct <= 100", name="ck_recipes_ratio"
        ),
        CheckConstraint("dye_time_min >= 0", name="ck_recipes_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    plant_source: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    fibre_type: Mapped[str] = mapped_column(String(60), nullable=False)
    fibre_weight_g: Mapped[float] = mapped_column(Float, nullable=False)
    mordant_type: Mapped[str] = mapped_column(String(120), nullable=False)
    mordant_ratio_pct: Mapped[float] = mapped_column(Float, nullable=False)
    dye_method: Mapped[str] = mapped_column(Text, nullable=False, default="")
    dye_time_min: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    temperature_c: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    owner: Mapped[User] = relationship(back_populates="recipes")
    swatches: Mapped[list["Swatch"]] = relationship(
        back_populates="recipe", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def mordant_grams(self) -> float:
        """Mordant needed for the recipe's own fibre weight, in grams."""
        return round(self.fibre_weight_g * self.mordant_ratio_pct / 100.0, 1)


class Swatch(Base):
    __tablename__ = "swatches"
    __table_args__ = (
        CheckConstraint("length(title) > 0", name="ck_swatches_title_len"),
        CheckConstraint(
            "image_content_type IN ('image/png', 'image/jpeg')", name="ck_swatches_image_type"
        ),
        CheckConstraint("image_bytes > 0", name="ck_swatches_image_bytes"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    colour_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    colour_family: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    dyed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    image_filename: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    image_content_type: Mapped[str] = mapped_column(String(40), nullable=False)
    image_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    owner: Mapped[User] = relationship(back_populates="swatches")
    recipe: Mapped[Recipe] = relationship(back_populates="swatches")
