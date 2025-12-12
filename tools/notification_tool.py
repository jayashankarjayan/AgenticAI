"""
ADK Tool for sending notifications.
"""
from typing import Dict, Any, Optional
from google.adk.tools import FunctionTool
from database.db_connection import AsyncSessionLocal
from services.notification_service import NotificationService
from utils.logger import get_logger

logger = get_logger(__name__)


async def send_notification_impl(
    task_id: int,
    endpoint_url: Optional[str] = None,
    task_name: Optional[str] = None,
    parent_ticket: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Implementation for sending notifications.

    Args:
        task_id: Task ID
        endpoint_url: Optional URL to send notification to
        task_name: Optional task name
        parent_ticket: Optional parent ticket

    Returns:
        Dictionary with result
    """
    async with AsyncSessionLocal() as db:
        try:
            notification_service = NotificationService(db)

            notification = await notification_service.send_notification(
                task_id=task_id,
                endpoint_url=endpoint_url,
                task_name=task_name,
                parent_ticket=parent_ticket,
            )

            return {
                "success": True,
                "task_id": task_id,
                "notification_id": notification.id,
                "status": notification.status,
                "message": f"Notification sent for task {task_id}",
            }

        except Exception as e:
            logger.error("Failed to send notification", task_id=task_id, error=str(e))
            return {
                "success": False,
                "task_id": task_id,
                "error": str(e),
            }


# ADK Tool definition
notification_tool = FunctionTool(
    func=send_notification_impl,
)
