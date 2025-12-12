"""
Session management API routes.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_db
from database.schemas import SessionResponse, SessionDeleteResponse
from services.session_service import SessionService
from services.task_service import TaskService
from utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/sessions", tags=["sessions"])


@router.get("/{parent_ticket}", response_model=SessionResponse)
async def get_session(
    parent_ticket: str,
    db: AsyncSession = Depends(get_db),
):
    """Get session details for a parent ticket."""
    try:
        session_service = SessionService(db)
        parent = await session_service.get_parent_ticket(parent_ticket)

        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Parent ticket {parent_ticket} not found",
            )

        # Get task summary
        task_service = TaskService(db)
        progress = await task_service.get_workflow_progress(parent_ticket)

        state_summary = {
            "current_phase": "active",
            "completed_tasks": progress["completed_tasks"],
            "pending_tasks": progress["to_do_tasks"] + progress["in_progress_tasks"],
            "progress_percentage": progress["progress_percentage"],
        }

        return SessionResponse(
            parent_ticket=parent.parent_ticket,
            session_id=parent.session_id,
            status=parent.status,
            created_at=parent.created_at,
            last_update=parent.updated_at,
            state_summary=state_summary,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get session", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.delete("/{parent_ticket}", response_model=SessionDeleteResponse)
async def delete_session(
    parent_ticket: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete session and associated tasks."""
    try:
        session_service = SessionService(db)
        tasks_archived = await session_service.delete_parent_ticket(parent_ticket)

        return SessionDeleteResponse(
            parent_ticket=parent_ticket,
            session_deleted=True,
            tasks_archived=tasks_archived,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error("Failed to delete session", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
