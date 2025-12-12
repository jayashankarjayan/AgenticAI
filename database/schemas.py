"""
Pydantic schemas for API request/response validation.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

from utils.enums import TaskStatus, TaskOperator, ParentTicketStatus, NotificationStatus


# Task Schemas
class TaskBase(BaseModel):
    """Base task schema."""
    task_name: str = Field(..., min_length=1, max_length=255)
    operator: TaskOperator
    has_automation: bool = False
    order: int = Field(..., ge=1, alias="order")
    worknotes: Optional[str] = None


class TaskCreate(TaskBase):
    """Schema for creating a task."""
    pass


class TaskUpdate(BaseModel):
    """Schema for updating a task."""
    status: Optional[TaskStatus] = None
    worknotes: Optional[str] = None
    changed_by: str = Field(..., min_length=1, max_length=100)


class TaskResponse(BaseModel):
    """Schema for task response."""
    id: int
    parent_ticket: str
    task_name: str
    status: TaskStatus
    operator: TaskOperator
    has_automation: bool
    order_index: int
    worknotes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    extra_data: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


# Parent Ticket Schemas
class ParentTicketCreate(BaseModel):
    """Schema for creating a parent ticket with tasks."""
    parent_ticket: str = Field(..., min_length=1, max_length=255)
    tasks: List[TaskCreate]


class ParentTicketResponse(BaseModel):
    """Schema for parent ticket response."""
    id: int
    parent_ticket: str
    session_id: str
    created_at: datetime
    updated_at: datetime
    status: ParentTicketStatus
    extra_data: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class ParentTicketWithTasks(ParentTicketResponse):
    """Schema for parent ticket with tasks."""
    tasks: List[TaskResponse]

    model_config = ConfigDict(from_attributes=True)


# Task Creation Response
class TaskCreateResponse(BaseModel):
    """Schema for task creation response."""
    parent_ticket: str
    session_id: str
    created_tasks: int
    task_ids: List[int]


# Task Status History Schemas
class TaskStatusHistoryResponse(BaseModel):
    """Schema for task status history response."""
    id: int
    task_id: int
    from_status: Optional[str] = None
    to_status: str
    changed_by: str
    changed_at: datetime
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# Notification Schemas
class NotificationResponse(BaseModel):
    """Schema for notification response."""
    id: int
    task_id: int
    endpoint_url: str
    payload: Optional[Dict[str, Any]] = None
    status: NotificationStatus
    attempts: int
    last_attempt_at: Optional[datetime] = None
    created_at: datetime
    sent_at: Optional[datetime] = None
    error_message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# Workflow Schemas
class WorkflowExecuteRequest(BaseModel):
    """Schema for workflow execution request."""
    parent_ticket: str = Field(..., min_length=1, max_length=255)
    notification_endpoint: Optional[str] = None
    async_mode: bool = False


class WorkflowExecuteResponse(BaseModel):
    """Schema for workflow execution response."""
    parent_ticket: str
    session_id: str
    status: str
    execution_id: str


class WorkflowStatusResponse(BaseModel):
    """Schema for workflow status response."""
    parent_ticket: str
    workflow_status: str
    current_phase: str
    completed_tasks: int
    total_tasks: int
    failed_tasks: int


# Session Schemas
class SessionResponse(BaseModel):
    """Schema for session response."""
    parent_ticket: str
    session_id: str
    status: str
    created_at: datetime
    last_update: datetime
    state_summary: Dict[str, Any]


class SessionDeleteResponse(BaseModel):
    """Schema for session deletion response."""
    parent_ticket: str
    session_deleted: bool
    tasks_archived: int


# Task Status Update Response
class TaskStatusUpdateResponse(BaseModel):
    """Schema for task status update response."""
    task_id: int
    previous_status: str
    current_status: str
    updated_at: datetime
