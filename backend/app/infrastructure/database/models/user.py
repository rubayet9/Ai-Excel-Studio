"""
AI Excel Studio — User Model.

Represents a local or authenticated user profile.
"""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base
from app.infrastructure.database.models.base import TimestampMixin, UUIDMixin


class User(Base, UUIDMixin, TimestampMixin):
    """User entity for local/desktop profile."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    display_name: Mapped[str] = mapped_column(String(100), default="Local User", nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
