"""
ADK Tool for checking automation status.
"""
from typing import Dict, Any, Optional
from google.adk.tools import FunctionTool
from services.automation_service import AutomationService
from utils.logger import get_logger

logger = get_logger(__name__)


async def check_automation_impl(
    task_id: int,
    task_name: str,
    automation_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Implementation for checking automation status.

    Args:
        task_id: Task ID
        task_name: Task name
        automation_metadata: Optional metadata

    Returns:
        Dictionary with result
    """
    try:
        automation_service = AutomationService()

        result = await automation_service.check_automation(
            task_id=task_id,
            task_name=task_name,
            automation_metadata=automation_metadata,
        )

        return {
            "success": True,
            "task_id": task_id,
            "completed": result.completed,
            "message": result.message,
            "metadata": result.metadata,
        }

    except Exception as e:
        logger.error("Failed to check automation", task_id=task_id, error=str(e))
        return {
            "success": False,
            "task_id": task_id,
            "completed": False,
            "error": str(e),
        }


# ADK Tool definition
automation_check_tool = FunctionTool(
    func=check_automation_impl,
)
