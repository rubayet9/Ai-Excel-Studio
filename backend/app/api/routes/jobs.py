"""
AI Excel Studio — Jobs API Routes.

Endpoints for submitting, tracking, confirming, and cancelling AI automation jobs.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.application.services.job_service import JobService
from app.core.exceptions import AppError
from app.infrastructure.database.repositories.job_repo import JobRepository
from app.schemas.jobs import JobRead

router = APIRouter()


class JobSubmitRequest(BaseModel):
    """Schema for submitting an AI job."""

    project_id: int
    user_prompt: str = Field(min_length=1, max_length=5000)
    context: dict[str, Any] | None = None
    auto_run: bool = True


@router.post("/jobs", response_model=JobRead, status_code=status.HTTP_201_CREATED)
async def submit_job(
    request: JobSubmitRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> JobRead:
    """Submit a new AI automation job."""
    job_service = JobService(session)
    job = await job_service.create_and_plan_job(
        project_id=request.project_id,
        user_prompt=request.user_prompt,
        context=request.context,
        auto_run=request.auto_run,
    )
    return JobRead.model_validate(job)


@router.get("/jobs/{job_id}", response_model=JobRead)
async def get_job(
    job_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> JobRead:
    """Get job status, progress, and step execution details."""
    repo = JobRepository(session)
    job = await repo.get_with_steps(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job with ID {job_id} not found.",
        )
    return JobRead.model_validate(job)


@router.post("/jobs/{job_id}/confirm", response_model=JobRead)
async def confirm_job(
    job_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> JobRead:
    """Confirm execution for a job requiring user approval."""
    job_service = JobService(session)
    try:
        job = await job_service.confirm_job(job_id)
        return JobRead.model_validate(job)
    except AppError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post("/jobs/{job_id}/cancel", response_model=JobRead)
async def cancel_job(
    job_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> JobRead:
    """Cancel a queued or running job."""
    job_service = JobService(session)
    try:
        job = await job_service.cancel_job(job_id)
        return JobRead.model_validate(job)
    except AppError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/jobs/project/{project_id}", response_model=list[JobRead])
async def list_project_jobs(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[JobRead]:
    """List recent AI automation jobs for a project."""
    repo = JobRepository(session)
    jobs = await repo.list_by_project(
        project_id=project_id,
        status=status_filter,
        limit=limit,
    )
    return [JobRead.model_validate(j) for j in jobs]
