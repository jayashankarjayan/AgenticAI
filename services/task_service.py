"""
Task service for business logic and database operations.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.models import Task, TaskStatusHistory, ParentTicket
from database.schemas import TaskCreate, TaskUpdate
from utils.enums import TaskStatus, TaskOperator
from utils.logger import get_logger

logger = get_logger(__name__)


class TaskService:
    """Service for task-related operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(
        self,
        parent_ticket: str,
        task_data: TaskCreate,
    ) -> Task:
        """
        Create a new task.

        Args:
            parent_ticket: Parent ticket identifier
            task_data: Task creation data

        Returns:
            Created task
        """
        task = Task(
            parent_ticket=parent_ticket,
            task_name=task_data.task_name,
            status=TaskStatus.TO_DO.value,
            operator=task_data.operator.value,
            has_automation=task_data.has_automation,
            order_index=task_data.order,
            worknotes=task_data.worknotes,
        )

        self.db.add(task)
        await self.db.flush()

        # Create initial history entry
        history = TaskStatusHistory(
            task_id=task.id,
            from_status=None,
            to_status=TaskStatus.TO_DO.value,
            changed_by="system",
            notes="Task created",
        )
        self.db.add(history)
        await self.db.commit()
        await self.db.refresh(task)

        logger.info(
            "Task created",
            task_id=task.id,
            parent_ticket=parent_ticket,
            operator=task_data.operator.value,
        )

        return task

    async def get_task_by_id(self, task_id: int) -> Optional[Task]:
        """
        Get task by ID.

        Args:
            task_id: Task ID

        Returns:
            Task if found, None otherwise
        """
        result = await self.db.execute(
            select(Task).where(Task.id == task_id)
        )
        return result.scalar_one_or_none()

    async def get_tasks_by_parent_ticket(
        self,
        parent_ticket: str,
        include_history: bool = False,
    ) -> List[Task]:
        """
        Get all tasks for a parent ticket.

        Args:
            parent_ticket: Parent ticket identifier
            include_history: Whether to include status history

        Returns:
            List of tasks
        """
        query = select(Task).where(Task.parent_ticket == parent_ticket).order_by(Task.order_index)

        if include_history:
            query = query.options(selectinload(Task.history))

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_tasks_by_operator(
        self,
        parent_ticket: str,
        operator: TaskOperator,
    ) -> List[Task]:
        """
        Get tasks by operator type.

        Args:
            parent_ticket: Parent ticket identifier
            operator: Task operator type

        Returns:
            List of tasks
        """
        result = await self.db.execute(
            select(Task)
            .where(Task.parent_ticket == parent_ticket, Task.operator == operator.value)
            .order_by(Task.order_index)
        )
        return list(result.scalars().all())

    async def update_task_status(
        self,
        task_id: int,
        new_status: TaskStatus,
        changed_by: str = "agent",
        notes: Optional[str] = None,
        worknotes: Optional[str] = None,
    ) -> Task:
        """
        Update task status.

        Args:
            task_id: Task ID
            new_status: New status
            changed_by: Who changed the status
            notes: History notes
            worknotes: Updated worknotes

        Returns:
            Updated task

        Raises:
            ValueError: If task not found or invalid status transition
        """
        task = await self.get_task_by_id(task_id)
        if not task:
            raise ValueError(f"Task with ID {task_id} not found")

        old_status = task.status

        # Validate status transition
        if not self._is_valid_transition(old_status, new_status.value):
            raise ValueError(
                f"Invalid status transition from {old_status} to {new_status.value}"
            )

        # Update task
        task.status = new_status.value
        if worknotes:
            task.worknotes = worknotes

        # Update timestamps
        if new_status == TaskStatus.IN_PROGRESS and not task.started_at:
            task.started_at = datetime.utcnow()
        elif new_status == TaskStatus.COMPLETED and not task.completed_at:
            task.completed_at = datetime.utcnow()

        # Create history entry
        history = TaskStatusHistory(
            task_id=task.id,
            from_status=old_status,
            to_status=new_status.value,
            changed_by=changed_by,
            notes=notes or f"Status updated to {new_status.value}",
        )
        self.db.add(history)

        await self.db.commit()
        await self.db.refresh(task)

        logger.info(
            "Task status updated",
            task_id=task_id,
            from_status=old_status,
            to_status=new_status.value,
            changed_by=changed_by,
        )

        return task

    def _is_valid_transition(self, from_status: str, to_status: str) -> bool:
        """
        Validate status transition.

        Args:
            from_status: Current status
            to_status: New status

        Returns:
            True if transition is valid
        """
        valid_transitions = {
            TaskStatus.TO_DO.value: [TaskStatus.IN_PROGRESS.value],
            TaskStatus.IN_PROGRESS.value: [TaskStatus.COMPLETED.value, TaskStatus.TO_DO.value],
            TaskStatus.COMPLETED.value: [],  # No transitions from completed
        }

        return to_status in valid_transitions.get(from_status, [])

    async def get_tasks_by_status(
        self,
        parent_ticket: str,
        status: TaskStatus,
    ) -> List[Task]:
        """
        Get tasks by status.

        Args:
            parent_ticket: Parent ticket identifier
            status: Task status

        Returns:
            List of tasks
        """
        result = await self.db.execute(
            select(Task)
            .where(Task.parent_ticket == parent_ticket, Task.status == status.value)
            .order_by(Task.order_index)
        )
        return list(result.scalars().all())

    async def get_task_history(self, task_id: int) -> List[TaskStatusHistory]:
        """
        Get task status history.

        Args:
            task_id: Task ID

        Returns:
            List of status history entries
        """
        result = await self.db.execute(
            select(TaskStatusHistory)
            .where(TaskStatusHistory.task_id == task_id)
            .order_by(TaskStatusHistory.changed_at)
        )
        return list(result.scalars().all())

    async def get_workflow_progress(self, parent_ticket: str) -> Dict[str, Any]:
        """
        Get workflow progress summary.

        Args:
            parent_ticket: Parent ticket identifier

        Returns:
            Dictionary with progress information
        """
        tasks = await self.get_tasks_by_parent_ticket(parent_ticket)

        total_tasks = len(tasks)
        completed_tasks = len([t for t in tasks if t.status == TaskStatus.COMPLETED.value])
        in_progress_tasks = len([t for t in tasks if t.status == TaskStatus.IN_PROGRESS.value])
        to_do_tasks = len([t for t in tasks if t.status == TaskStatus.TO_DO.value])

        # Group by operator
        tasks_by_operator = {}
        for operator in TaskOperator:
            operator_tasks = [t for t in tasks if t.operator == operator.value]
            tasks_by_operator[operator.value] = {
                "total": len(operator_tasks),
                "completed": len([t for t in operator_tasks if t.status == TaskStatus.COMPLETED.value]),
                "in_progress": len([t for t in operator_tasks if t.status == TaskStatus.IN_PROGRESS.value]),
            }

        return {
            "parent_ticket": parent_ticket,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "in_progress_tasks": in_progress_tasks,
            "to_do_tasks": to_do_tasks,
            "progress_percentage": (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
            "tasks_by_operator": tasks_by_operator,
        }
