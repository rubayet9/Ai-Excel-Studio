"""
AI Excel Studio — File Model.

Tracks all uploaded, generated, imported, or temporary files with SHA-256 integrity hashes.
"""

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base
from app.infrastructure.database.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.infrastructure.database.models.export import Export
    from app.infrastructure.database.models.project import Project
    from app.infrastructure.database.models.template import Template
    from app.infrastructure.database.models.workbook import Workbook, WorkbookVersion


class File(Base, UUIDMixin, TimestampMixin):
    """File record with SHA-256 hash, MIME validation, and path tracking."""

    __tablename__ = "files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_name: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), default="upload", nullable=False)
    path: Mapped[str] = mapped_column(String(1024), nullable=False)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="files")
    workbooks: Mapped[list["Workbook"]] = relationship(
        "Workbook",
        back_populates="file",
        foreign_keys="Workbook.file_id",
    )
    workbook_versions: Mapped[list["WorkbookVersion"]] = relationship(
        "WorkbookVersion",
        back_populates="file",
        foreign_keys="WorkbookVersion.file_id",
    )
    exports: Mapped[list["Export"]] = relationship(
        "Export",
        back_populates="file",
    )
    templates: Mapped[list["Template"]] = relationship(
        "Template",
        back_populates="file",
    )
