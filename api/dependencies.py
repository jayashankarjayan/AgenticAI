"""
FastAPI dependencies.
"""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from database.db_connection import get_db

# Export get_db for use in routes
__all__ = ["get_db"]
