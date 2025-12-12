"""
Workflow execution API routes.
"""
import asyncio
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_db
from database.schemas import WorkflowExecuteRequest, WorkflowExecuteResponse, WorkflowStatusResponse
from services.task_service import TaskService
from services.session_service import SessionService
from agents.workflow_orchestrator import WorkflowOrchestrator
from config.settings import settings
from utils.logger import get_logger
from utils.enums import WorkflowPhase
import uuid

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/workflows", tags=["workflows"])


async def execute_workflow_background(parent_ticket: str, notification_endpoint: str = None):
    """Background task for workflow execution."""
    try:
        orchestrator = WorkflowOrchestrator(
            parent_ticket=parent_ticket,
            notification_endpoint=notification_endpoint or settings.default_notification_endpoint,
        )
        result = await orchestrator.execute()
        logger.info("Background workflow completed", parent_ticket=parent_ticket, result=result)
    except Exception as e:
        logger.error("Background workflow failed", parent_ticket=parent_ticket, error=str(e))


@router.post("/execute", response_model=WorkflowExecuteResponse)
async def execute_workflow(
    request: WorkflowExecuteRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Execute workflow for a parent ticket."""
    try:
        # Verify parent ticket exists
        session_service = SessionService(db)
        parent = await session_service.get_parent_ticket(request.parent_ticket)

        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Parent ticket {request.parent_ticket} not found",
            )

        execution_id = f"exec_{uuid.uuid4().hex[:8]}"

        if request.async_mode:
            # Execute in background
            background_tasks.add_task(
                execute_workflow_background,
                request.parent_ticket,
                request.notification_endpoint,
            )

            return WorkflowExecuteResponse(
                parent_ticket=request.parent_ticket,
                session_id=parent.session_id,
                status="started",
                execution_id=execution_id,
            )
        else:
            # Execute synchronously
            orchestrator = WorkflowOrchestrator(
                parent_ticket=request.parent_ticket,
                notification_endpoint=request.notification_endpoint or settings.default_notification_endpoint,
            )
            result = await orchestrator.execute()

            return WorkflowExecuteResponse(
                parent_ticket=request.parent_ticket,
                session_id=parent.session_id,
                status="completed" if result.get("success") else "failed",
                execution_id=execution_id,
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to execute workflow", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/{parent_ticket}/status", response_model=WorkflowStatusResponse)
async def get_workflow_status(
    parent_ticket: str,
    db: AsyncSession = Depends(get_db),
):
    """Get workflow status for a parent ticket."""
    try:
        session_service = SessionService(db)
        parent = await session_service.get_parent_ticket(parent_ticket)

        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Parent ticket {parent_ticket} not found",
            )

        # Get progress
        task_service = TaskService(db)
        progress = await task_service.get_workflow_progress(parent_ticket)

        # Determine current phase based on task statuses
        current_phase = WorkflowPhase.COMPLETED.value
        if progress["in_progress_tasks"] > 0:
            current_phase = WorkflowPhase.SYSTEMIZE.value
        elif progress["to_do_tasks"] > 0:
            current_phase = WorkflowPhase.PREPARATION.value

        return WorkflowStatusResponse(
            parent_ticket=parent_ticket,
            workflow_status=parent.status,
            current_phase=current_phase,
            completed_tasks=progress["completed_tasks"],
            total_tasks=progress["total_tasks"],
            failed_tasks=0,  # Could be enhanced to track failures
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get workflow status", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
