"""
AI Excel Studio — Job Execution Service.

Manages the complete lifecycle of AI spreadsheet automation jobs:
creation, planning, user confirmation, step execution, auto-repair, and DB persistence.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import AIOrchestrator
from app.core.constants import MAX_REPAIR_ATTEMPTS
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.infrastructure.database.models.job import Job
from app.infrastructure.database.repositories.job_repo import JobRepository
from app.schemas.ai import ExecutionPlanSchema

logger = get_logger(__name__)


class JobService:
    """Service managing AI jobs and step-by-step tool execution."""

    def __init__(
        self,
        session: AsyncSession,
        orchestrator: AIOrchestrator | None = None,
    ) -> None:
        self.session = session
        self.repo = JobRepository(session)
        self.orchestrator = orchestrator or AIOrchestrator()

    async def create_and_plan_job(
        self,
        project_id: int,
        user_prompt: str,
        context: dict[str, Any] | None = None,
        auto_run: bool = True,
    ) -> Job:
        """
        Create a new AI job, generate and validate its execution plan.

        If the plan is safe and auto_run=True, executes the steps immediately.
        If the plan contains destructive operations, sets status to 'awaiting_confirmation'.
        """
        job = await self.repo.create(
            project_id=project_id,
            job_type="spreadsheet_automation",
            user_prompt=user_prompt,
            status="planning",
            progress=0.0,
        )
        await self.session.commit()

        try:
            plan = await self.orchestrator.generate_and_validate_plan(
                user_prompt=user_prompt,
                context=context,
            )

            job.plan_json = plan.model_dump()
            job.status = "awaiting_confirmation" if plan.requires_confirmation else "queued"
            await self.session.commit()

            if auto_run and not plan.requires_confirmation:
                await self.run_job(job.id)

            # Reload with steps
            refreshed = await self.repo.get_with_steps(job.id)
            return refreshed or job
        except Exception as exc:
            logger.error("Job planning failed", job_id=job.id, error=str(exc))
            await self.repo.update_status(
                job_id=job.id,
                status="failed",
                error_json={"message": str(exc)},
            )
            await self.session.commit()
            refreshed = await self.repo.get_with_steps(job.id)
            return refreshed or job

    async def run_job(self, job_id: int) -> Job:
        """Execute all steps of an approved/queued job."""
        job = await self.repo.get_with_steps(job_id)
        if not job:
            raise AppError(f"Job with ID {job_id} not found.", error_code="JOB_NOT_FOUND")

        if not job.plan_json:
            raise AppError(f"Job {job_id} has no execution plan.", error_code="JOB_NO_PLAN")

        plan = ExecutionPlanSchema.model_validate(job.plan_json)

        # Mark job running
        job.status = "running"
        job.started_at = datetime.now(UTC)
        job.progress = 5.0
        await self.session.commit()

        # Populate DB steps if not already created
        if not job.steps:
            for idx, step_schema in enumerate(plan.steps):
                await self.repo.add_step(
                    job_id=job.id,
                    sequence=idx + 1,
                    tool_name=step_schema.tool,
                    description=step_schema.description,
                    input_json=step_schema.arguments,
                )
            await self.session.commit()

        # Reload job with steps
        job = await self.repo.get_with_steps(job_id)
        assert job is not None

        steps_list = list(job.steps)
        total_steps = len(steps_list)
        results: list[dict[str, Any]] = []

        for idx, step in enumerate(steps_list):
            step.status = "running"
            step.started_at = datetime.now(UTC)
            await self.session.commit()

            # Execute tool through deterministic registry
            exec_result = self.orchestrator.execute_step(
                tool_name=step.tool_name,
                arguments=step.input_json or {},
            )

            if exec_result.success:
                step.status = "completed"
                step.output_json = {"result": exec_result.result}
                step.finished_at = datetime.now(UTC)
                results.append({"step_id": step.id, "tool": step.tool_name, "success": True})
                job.progress = min(95.0, round(((idx + 1) / total_steps) * 90.0 + 5.0, 1))
                await self.session.commit()
            else:
                logger.warning(
                    "Step execution failed",
                    job_id=job.id,
                    step_id=step.id,
                    tool=step.tool_name,
                    error=exec_result.error,
                )

                # Attempt runtime auto-repair
                repaired = False
                for repair_attempt in range(1, MAX_REPAIR_ATTEMPTS + 1):
                    try:
                        repaired_plan = await self.orchestrator.repair_plan_after_step_failure(
                            user_prompt=job.user_prompt or "",
                            failed_plan=plan,
                            failed_step_index=idx,
                            error_message=exec_result.error or "Unknown error",
                        )

                        # Retry the failed step with repaired arguments
                        repaired_step_schema = repaired_plan.steps[0]
                        retry_exec = self.orchestrator.execute_step(
                            tool_name=repaired_step_schema.tool,
                            arguments=repaired_step_schema.arguments,
                        )

                        if retry_exec.success:
                            step.status = "completed"
                            step.output_json = {
                                "result": retry_exec.result,
                                "repaired_on_attempt": repair_attempt,
                            }
                            step.finished_at = datetime.now(UTC)
                            results.append({
                                "step_id": step.id,
                                "tool": step.tool_name,
                                "success": True,
                                "repaired": True,
                            })
                            repaired = True
                            await self.session.commit()
                            break
                    except Exception as repair_exc:
                        logger.warning("Repair attempt failed", attempt=repair_attempt, error=str(repair_exc))

                if not repaired:
                    step.status = "failed"
                    step.error_json = {"error": exec_result.error}
                    step.finished_at = datetime.now(UTC)
                    job.status = "failed"
                    job.error_json = {
                        "failed_step": step.tool_name,
                        "error": exec_result.error,
                    }
                    job.finished_at = datetime.now(UTC)
                    await self.session.commit()
                    return job

        # All steps succeeded
        job.status = "completed"
        job.progress = 100.0
        job.finished_at = datetime.now(UTC)
        job.result_json = {
            "summary": plan.summary,
            "total_steps": total_steps,
            "steps_completed": len(results),
        }
        await self.session.commit()

        refreshed = await self.repo.get_with_steps(job.id)
        return refreshed or job

    async def confirm_job(self, job_id: int) -> Job:
        """Confirm execution for a job awaiting user approval."""
        job = await self.repo.get_by_id(job_id)
        if not job:
            raise AppError(f"Job with ID {job_id} not found.", error_code="JOB_NOT_FOUND")

        if job.status != "awaiting_confirmation":
            raise AppError(
                f"Job {job_id} is in status '{job.status}', cannot confirm.",
                error_code="INVALID_JOB_STATE",
            )

        return await self.run_job(job_id)

    async def cancel_job(self, job_id: int) -> Job:
        """Cancel a queued or running job."""
        job = await self.repo.update_status(job_id=job_id, status="cancelled")
        if not job:
            raise AppError(f"Job with ID {job_id} not found.", error_code="JOB_NOT_FOUND")
        await self.session.commit()
        refreshed = await self.repo.get_with_steps(job.id)
        return refreshed or job
