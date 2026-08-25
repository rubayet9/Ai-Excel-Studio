"""
AI Excel Studio — Template Model.

Represents pre-configured spreadsheet templates with styles, layouts, and mappings.
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base
from app.infrastructure.database.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.infrastructure.database.models.file import File
    from app.infrastructure.database.models.project import Project


class Template(Base, UUIDMixin, TimestampMixin):
    """Spreadsheet template configuration."""

    __tablename__ = "templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("files.id", ondelete="SET NULL"),
        nullable=True,
    )
    template_type: Mapped[str] = mapped_column(String(64), default="custom", nullable=False)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Relationships
    project: Mapped["Project | None"] = relationship("Project", back_populates="templates")
    file: Mapped["File | None"] = relationship("File", back_populates="templates")
