"""
SQLAlchemy ORM models for the task management system.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Boolean, Column, Integer, String, Text, DateTime,
    ForeignKey, JSON, Index
)
from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class ParentTicket(Base):
    """Parent ticket model representing a workflow session."""

    __tablename__ = "parent_tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parent_ticket: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    session_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    extra_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Relationships
    tasks: Mapped[list["Task"]] = relationship("Task", back_populates="parent", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<ParentTicket(parent_ticket='{self.parent_ticket}', status='{self.status}')>"


class Task(Base):
    """Task model representing individual work items."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parent_ticket: Mapped[str] = mapped_column(
        String(255), ForeignKey("parent_tickets.parent_ticket"), nullable=False
    )
    task_name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="to_do", nullable=False, index=True)
    operator: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    has_automation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    worknotes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    extra_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Relationships
    parent: Mapped["ParentTicket"] = relationship("ParentTicket", back_populates="tasks")
    history: Mapped[list["TaskStatusHistory"]] = relationship(
        "TaskStatusHistory", back_populates="task", cascade="all, delete-orphan"
    )
    notifications: Mapped[list["Notification"]] = relationship(
        "Notification", back_populates="task", cascade="all, delete-orphan"
    )

    # Indexes
    __table_args__ = (
        Index("idx_tasks_parent_ticket", "parent_ticket"),
        Index("idx_tasks_parent_order", "parent_ticket", "order_index"),
        Index("idx_tasks_status", "status"),
        Index("idx_tasks_operator", "operator"),
        # Unique constraint on parent_ticket and order_index
        Index("uix_parent_order", "parent_ticket", "order_index", unique=True),
    )

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, task_name='{self.task_name}', status='{self.status}', operator='{self.operator}')>"


class TaskStatusHistory(Base):
    """Task status history model for audit trail."""

    __tablename__ = "task_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("tasks.id"), nullable=False)
    from_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    to_status: Mapped[str] = mapped_column(String(50), nullable=False)
    changed_by: Mapped[str] = mapped_column(String(100), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    task: Mapped["Task"] = relationship("Task", back_populates="history")

    def __repr__(self) -> str:
        return f"<TaskStatusHistory(task_id={self.task_id}, from_status='{self.from_status}', to_status='{self.to_status}')>"


class Notification(Base):
    """Notification model for MANUAL task notifications."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("tasks.id"), nullable=False)
    endpoint_url: Mapped[str] = mapped_column(String(512), nullable=False)
    payload: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_attempt_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    task: Mapped["Task"] = relationship("Task", back_populates="notifications")

    # Indexes
    __table_args__ = (
        Index("idx_notifications_status", "status"),
    )

    def __repr__(self) -> str:
        return f"<Notification(id={self.id}, task_id={self.task_id}, status='{self.status}')>"
