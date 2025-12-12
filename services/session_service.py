"""
Session service for ADK session management.
"""
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database.models import ParentTicket
from utils.enums import ParentTicketStatus
from utils.logger import get_logger

logger = get_logger(__name__)


class SessionService:
    """Service for managing ADK sessions and parent tickets."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create_parent_ticket(
        self,
        parent_ticket: str,
        extra_data: Optional[Dict[str, Any]] = None,
    ) -> ParentTicket:
        """
        Get or create a parent ticket.

        Args:
            parent_ticket: Parent ticket identifier
            extra_data: Optional extra data

        Returns:
            ParentTicket instance
        """
        # Check if exists
        result = await self.db.execute(
            select(ParentTicket).where(ParentTicket.parent_ticket == parent_ticket)
        )
        existing = result.scalar_one_or_none()

        if existing:
            logger.info("Parent ticket found", parent_ticket=parent_ticket)
            return existing

        # Create new
        session_id = f"session_{parent_ticket}"
        parent = ParentTicket(
            parent_ticket=parent_ticket,
            session_id=session_id,
            status=ParentTicketStatus.ACTIVE.value,
            extra_data=extra_data or {},
        )

        self.db.add(parent)
        await self.db.commit()
        await self.db.refresh(parent)

        logger.info(
            "Parent ticket created",
            parent_ticket=parent_ticket,
            session_id=session_id,
        )

        return parent

    async def get_parent_ticket(self, parent_ticket: str) -> Optional[ParentTicket]:
        """Get parent ticket by identifier."""
        result = await self.db.execute(
            select(ParentTicket).where(ParentTicket.parent_ticket == parent_ticket)
        )
        return result.scalar_one_or_none()

    async def update_parent_ticket_status(
        self,
        parent_ticket: str,
        status: ParentTicketStatus,
    ) -> ParentTicket:
        """Update parent ticket status."""
        parent = await self.get_parent_ticket(parent_ticket)
        if not parent:
            raise ValueError(f"Parent ticket {parent_ticket} not found")

        parent.status = status.value
        await self.db.commit()
        await self.db.refresh(parent)

        logger.info(
            "Parent ticket status updated",
            parent_ticket=parent_ticket,
            status=status.value,
        )

        return parent

    async def delete_parent_ticket(self, parent_ticket: str) -> int:
        """Delete parent ticket and associated tasks."""
        parent = await self.get_parent_ticket(parent_ticket)
        if not parent:
            raise ValueError(f"Parent ticket {parent_ticket} not found")

        tasks_count = len(parent.tasks)
        await self.db.delete(parent)
        await self.db.commit()

        logger.info(
            "Parent ticket deleted",
            parent_ticket=parent_ticket,
            tasks_archived=tasks_count,
        )

        return tasks_count
