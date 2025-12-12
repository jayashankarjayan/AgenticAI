"""
Enumerations for task management system.
"""
from enum import Enum


class TaskStatus(str, Enum):
    """Task status enumeration."""
    TO_DO = "to_do"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class TaskOperator(str, Enum):
    """Task operator enumeration."""
    SYSTEMIZE = "SYSTEMIZE"
    MANUAL = "MANUAL"
    PARALLELIZE = "PARALLELIZE"


class ParentTicketStatus(str, Enum):
    """Parent ticket status enumeration."""
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class NotificationStatus(str, Enum):
    """Notification status enumeration."""
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class WorkflowPhase(str, Enum):
    """Workflow execution phase enumeration."""
    PREPARATION = "preparation"
    PARALLELIZE = "parallelize"
    SYSTEMIZE = "systemize"
    MANUAL = "manual"
    COMPLETED = "completed"
    FAILED = "failed"
