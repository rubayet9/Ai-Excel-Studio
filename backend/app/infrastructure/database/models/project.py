"""
AI Excel Studio — Project Model.

Represents an active spreadsheet project containing files, workbooks, and AI jobs.
"""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base
from app.infrastructure.database.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.infrastructure.database.models.ai import AIConversation
    from app.infrastructure.database.models.file import File
    from app.infrastructure.database.models.job import Job
    from app.infrastructure.database.models.places import PlaceSearchSession
    from app.infrastructure.database.models.template import Template
    from app.infrastructure.database.models.workbook import Workbook
    from app.infrastructure.database.models.workspace import Workspace


class Project(Base, UUIDMixin, TimestampMixin):
    """Project entity representing an active workspace project."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workspace_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    workspace: Mapped["Workspace"] = relationship("Workspace", back_populates="projects")
    files: Mapped[list["File"]] = relationship(
        "File",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    workbooks: Mapped[list["Workbook"]] = relationship(
        "Workbook",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    jobs: Mapped[list["Job"]] = relationship(
        "Job",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    conversations: Mapped[list["AIConversation"]] = relationship(
        "AIConversation",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    templates: Mapped[list["Template"]] = relationship(
        "Template",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    place_sessions: Mapped[list["PlaceSearchSession"]] = relationship(
        "PlaceSearchSession",
        back_populates="project",
        cascade="all, delete-orphan",
    )
