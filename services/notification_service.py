"""
Notification service for sending REST notifications.
"""
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import httpx

from database.models import Notification, Task
from utils.enums import NotificationStatus
from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class NotificationService:
    """Service for sending notifications to external systems."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.timeout = settings.notification_timeout
        self.max_retries = settings.notification_max_retries

    async def create_notification(
        self,
        task_id: int,
        endpoint_url: str,
        payload: Dict[str, Any],
    ) -> Notification:
        """
        Create a notification record.

        Args:
            task_id: Task ID
            endpoint_url: URL to send notification to
            payload: Notification payload

        Returns:
            Created notification
        """
        notification = Notification(
            task_id=task_id,
            endpoint_url=endpoint_url,
            payload=payload,
            status=NotificationStatus.PENDING.value,
        )

        self.db.add(notification)
        await self.db.commit()
        await self.db.refresh(notification)

        logger.info(
            "Notification created",
            notification_id=notification.id,
            task_id=task_id,
            endpoint_url=endpoint_url,
        )

        return notification

    async def send_notification(
        self,
        task_id: int,
        endpoint_url: Optional[str] = None,
        task_name: Optional[str] = None,
        parent_ticket: Optional[str] = None,
    ) -> Notification:
        """
        Send a notification for a task.

        Args:
            task_id: Task ID
            endpoint_url: URL to send notification to (defaults to settings)
            task_name: Task name (will be fetched if not provided)
            parent_ticket: Parent ticket (will be fetched if not provided)

        Returns:
            Notification record

        Raises:
            ValueError: If task not found
        """
        # Get task if details not provided
        if not task_name or not parent_ticket:
            result = await self.db.execute(
                select(Task).where(Task.id == task_id)
            )
            task = result.scalar_one_or_none()
            if not task:
                raise ValueError(f"Task with ID {task_id} not found")
            task_name = task.task_name
            parent_ticket = task.parent_ticket

        # Use default endpoint if not provided
        if not endpoint_url:
            endpoint_url = settings.default_notification_endpoint

        # Create payload
        payload = {
            "task_id": task_id,
            "parent_ticket": parent_ticket,
            "task_name": task_name,
            "action_required": "manual_completion",
            "callback_url": f"{settings.api_base_url}/api/v1/tasks/{task_id}/status",
            "timestamp": datetime.utcnow().isoformat(),
        }

        # Create notification record
        notification = await self.create_notification(task_id, endpoint_url, payload)

        # Send notification with retries
        await self._send_with_retries(notification)

        return notification

    async def _send_with_retries(self, notification: Notification) -> None:
        """
        Send notification with retry logic.

        Args:
            notification: Notification record
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for attempt in range(1, self.max_retries + 1):
                try:
                    notification.attempts = attempt
                    notification.last_attempt_at = datetime.utcnow()

                    logger.info(
                        "Sending notification",
                        notification_id=notification.id,
                        attempt=attempt,
                        endpoint_url=notification.endpoint_url,
                    )

                    response = await client.post(
                        notification.endpoint_url,
                        json=notification.payload,
                        headers={"Content-Type": "application/json"},
                    )

                    if response.status_code in [200, 201, 202]:
                        notification.status = NotificationStatus.SENT.value
                        notification.sent_at = datetime.utcnow()
                        await self.db.commit()

                        logger.info(
                            "Notification sent successfully",
                            notification_id=notification.id,
                            status_code=response.status_code,
                        )
                        return

                    else:
                        error_msg = f"HTTP {response.status_code}: {response.text}"
                        notification.error_message = error_msg
                        logger.warning(
                            "Notification failed with non-200 status",
                            notification_id=notification.id,
                            status_code=response.status_code,
                            attempt=attempt,
                        )

                except httpx.TimeoutException as e:
                    error_msg = f"Timeout: {str(e)}"
                    notification.error_message = error_msg
                    logger.warning(
                        "Notification timeout",
                        notification_id=notification.id,
                        attempt=attempt,
                        error=error_msg,
                    )

                except httpx.RequestError as e:
                    error_msg = f"Request error: {str(e)}"
                    notification.error_message = error_msg
                    logger.warning(
                        "Notification request error",
                        notification_id=notification.id,
                        attempt=attempt,
                        error=error_msg,
                    )

                except Exception as e:
                    error_msg = f"Unexpected error: {str(e)}"
                    notification.error_message = error_msg
                    logger.error(
                        "Notification unexpected error",
                        notification_id=notification.id,
                        attempt=attempt,
                        error=error_msg,
                    )

                await self.db.commit()

                # Wait before retry (exponential backoff)
                if attempt < self.max_retries:
                    wait_time = 2 ** attempt  # 2, 4, 8 seconds
                    logger.info(
                        "Waiting before retry",
                        notification_id=notification.id,
                        wait_time=wait_time,
                    )
                    await asyncio.sleep(wait_time)

            # All retries exhausted
            notification.status = NotificationStatus.FAILED.value
            await self.db.commit()

            logger.error(
                "Notification failed after all retries",
                notification_id=notification.id,
                max_retries=self.max_retries,
            )

    async def get_notification_by_id(self, notification_id: int) -> Optional[Notification]:
        """
        Get notification by ID.

        Args:
            notification_id: Notification ID

        Returns:
            Notification if found, None otherwise
        """
        result = await self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        return result.scalar_one_or_none()

    async def get_notifications_for_task(self, task_id: int) -> list[Notification]:
        """
        Get all notifications for a task.

        Args:
            task_id: Task ID

        Returns:
            List of notifications
        """
        result = await self.db.execute(
            select(Notification)
            .where(Notification.task_id == task_id)
            .order_by(Notification.created_at)
        )
        return list(result.scalars().all())
