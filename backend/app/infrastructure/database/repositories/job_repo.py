"""
AI Excel Studio — Job Repository.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.infrastructure.database.models.job import Job, JobStep
from app.infrastructure.database.repositories.base import BaseRepository


class JobRepository(BaseRepository[Job]):
    """Repository for AI execution jobs and step progress."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Job, session)

    async def get_with_steps(self, job_id: int) -> Job | None:
        """Fetch job with all ordered steps preloaded."""
        result = await self.session.execute(
            select(Job)
            .options(selectinload(Job.steps))
            .where(Job.id == job_id)
        )
        return result.scalar_one_or_none()

    async def list_by_project(
        self,
        project_id: int,
        status: str | None = None,
        limit: int = 50,
    ) -> Sequence[Job]:
        """List recent jobs for a project, optionally filtered by status."""
        stmt = (
            select(Job)
            .options(selectinload(Job.steps))
            .where(Job.project_id == project_id)
        )
        if status:
            stmt = stmt.where(Job.status == status)
        stmt = stmt.order_by(Job.created_at.desc()).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update_status(
        self,
        job_id: int,
        status: str,
        progress: float | None = None,
        result_json: dict[str, Any] | None = None,
        error_json: dict[str, Any] | None = None,
    ) -> Job | None:
        """Update job lifecycle status, progress, and terminal result."""
        job = await self.get_by_id(job_id)
        if not job:
            return None

        job.status = status
        if progress is not None:
            job.progress = progress
        if result_json is not None:
            job.result_json = result_json
        if error_json is not None:
            job.error_json = error_json

        now = datetime.now(UTC)
        if status == "running" and not job.started_at:
            job.started_at = now
        elif status in ("completed", "failed", "cancelled"):
            job.finished_at = now

        await self.session.flush()
        await self.session.refresh(job)
        return job

    async def add_step(
        self,
        job_id: int,
        sequence: int,
        tool_name: str,
        description: str | None = None,
        input_json: dict[str, Any] | None = None,
    ) -> JobStep:
        """Add a step to a job execution plan."""
        step = JobStep(
            job_id=job_id,
            sequence=sequence,
            tool_name=tool_name,
            description=description,
            input_json=input_json,
            status="queued",
        )
        self.session.add(step)
        await self.session.flush()
        await self.session.refresh(step)
        return step
