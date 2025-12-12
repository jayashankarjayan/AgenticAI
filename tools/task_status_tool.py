"""
ADK Tool for updating task status.
"""
from typing import Dict, Any
from google.adk.tools import FunctionTool
from database.db_connection import AsyncSessionLocal
from services.task_service import TaskService
from utils.enums import TaskStatus
from utils.logger import get_logger

logger = get_logger(__name__)


async def update_task_status_impl(
    task_id: int,
    status: str,
    changed_by: str = "agent",
    notes: str = "",
) -> Dict[str, Any]:
    """
    Implementation for updating task status.

    Args:
        task_id: Task ID
        status: New status (to_do, in_progress, completed)
        changed_by: Who is changing the status
        notes: Optional notes

    Returns:
        Dictionary with result
    """
    async with AsyncSessionLocal() as db:
        try:
            task_service = TaskService(db)

            # Map string to enum
            status_enum = TaskStatus(status)

            task = await task_service.update_task_status(
                task_id=task_id,
                new_status=status_enum,
                changed_by=changed_by,
                notes=notes,
            )

            return {
                "success": True,
                "task_id": task.id,
                "previous_status": status,
                "new_status": task.status,
                "message": f"Task {task_id} status updated to {task.status}",
            }

        except Exception as e:
            logger.error("Failed to update task status", task_id=task_id, error=str(e))
            return {
                "success": False,
                "task_id": task_id,
                "error": str(e),
            }


# ADK Tool definition
task_status_tool = FunctionTool(
    func=update_task_status_impl,
)
