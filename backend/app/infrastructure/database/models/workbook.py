"""
AI Excel Studio — Workbook & WorkbookVersion Models.

Represents Excel workbooks and their immutable version history for rollback / undo.
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base
from app.infrastructure.database.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.infrastructure.database.models.file import File
    from app.infrastructure.database.models.project import Project


class Workbook(Base, UUIDMixin, TimestampMixin):
    """Workbook entity representing an active or imported spreadsheet."""

    __tablename__ = "workbooks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    file_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("files.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    format: Mapped[str] = mapped_column(String(32), default="xlsx", nullable=False)
    sheet_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="workbooks")
    file: Mapped["File"] = relationship(
        "File",
        back_populates="workbooks",
        foreign_keys=[file_id],
    )
    versions: Mapped[list["WorkbookVersion"]] = relationship(
        "WorkbookVersion",
        back_populates="workbook",
        cascade="all, delete-orphan",
        order_by="WorkbookVersion.version_number",
    )


class WorkbookVersion(Base, UUIDMixin, TimestampMixin):
    """Immutable version snapshot of a workbook for rollback and history."""

    __tablename__ = "workbook_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workbook_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("workbooks.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    parent_version_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("workbook_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    operation_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    file_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("files.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    workbook: Mapped["Workbook"] = relationship("Workbook", back_populates="versions")
    file: Mapped["File"] = relationship(
        "File",
        back_populates="workbook_versions",
        foreign_keys=[file_id],
    )
