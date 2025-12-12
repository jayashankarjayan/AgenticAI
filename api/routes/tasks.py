"""
Task management API routes.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_db
from database.schemas import (
    ParentTicketCreate, TaskCreateResponse, TaskResponse,
    ParentTicketWithTasks, TaskUpdate, TaskStatusUpdateResponse,
)
from services.task_service import TaskService
from services.session_service import SessionService
from utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


@router.post("/create", response_model=TaskCreateResponse)
async def create_tasks(
    request: ParentTicketCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create tasks for a parent ticket."""
    try:
        # Create parent ticket
        session_service = SessionService(db)
        parent = await session_service.get_or_create_parent_ticket(request.parent_ticket)

        # Create tasks
        task_service = TaskService(db)
        task_ids = []

        for task_data in request.tasks:
            task = await task_service.create_task(
                parent_ticket=request.parent_ticket,
                task_data=task_data,
            )
            task_ids.append(task.id)

        return TaskCreateResponse(
            parent_ticket=request.parent_ticket,
            session_id=parent.session_id,
            created_tasks=len(task_ids),
            task_ids=task_ids,
        )

    except Exception as e:
        logger.error("Failed to create tasks", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/{parent_ticket}", response_model=ParentTicketWithTasks)
async def get_tasks(
    parent_ticket: str,
    db: AsyncSession = Depends(get_db),
):
    """Get all tasks for a parent ticket."""
    try:
        session_service = SessionService(db)
        parent = await session_service.get_parent_ticket(parent_ticket)

        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Parent ticket {parent_ticket} not found",
            )

        task_service = TaskService(db)
        tasks = await task_service.get_tasks_by_parent_ticket(parent_ticket)

        return ParentTicketWithTasks(
            id=parent.id,
            parent_ticket=parent.parent_ticket,
            session_id=parent.session_id,
            created_at=parent.created_at,
            updated_at=parent.updated_at,
            status=parent.status,
            extra_data=parent.extra_data,
            tasks=[TaskResponse.model_validate(task) for task in tasks],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get tasks", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/{task_id}/status", response_model=TaskStatusUpdateResponse)
async def update_task_status(
    task_id: int,
    request: TaskUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update task status (for MANUAL tasks)."""
    try:
        task_service = TaskService(db)

        # Get current task
        task = await task_service.get_task_by_id(task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task {task_id} not found",
            )

        previous_status = task.status

        # Update status
        if request.status:
            task = await task_service.update_task_status(
                task_id=task_id,
                new_status=request.status,
                changed_by=request.changed_by,
                notes=request.worknotes,
                worknotes=request.worknotes,
            )

        return TaskStatusUpdateResponse(
            task_id=task_id,
            previous_status=previous_status,
            current_status=task.status,
            updated_at=task.updated_at,
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error("Failed to update task status", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
