"""
Quick test script to verify setup.
"""
import asyncio
from database.db_connection import init_db, AsyncSessionLocal
from database.models import ParentTicket, Task
from utils.enums import TaskStatus, TaskOperator, ParentTicketStatus


async def test_setup():
    """Test database setup and basic operations."""
    print("Testing database setup...")

    # Initialize database
    await init_db()
    print("✓ Database initialized")

    # Test creating a parent ticket
    async with AsyncSessionLocal() as db:
        parent = ParentTicket(
            parent_ticket="TEST-001",
            session_id="session_TEST-001",
            status=ParentTicketStatus.ACTIVE.value,
        )
        db.add(parent)
        await db.commit()
        print("✓ Parent ticket created")

        # Test creating a task
        task = Task(
            parent_ticket="TEST-001",
            task_name="Test Task",
            status=TaskStatus.TO_DO.value,
            operator=TaskOperator.SYSTEMIZE.value,
            has_automation=True,
            order_index=1,
        )
        db.add(task)
        await db.commit()
        print("✓ Task created")

    print("\n✅ All tests passed! Setup is complete.")
    print("\nNext steps:")
    print("1. Copy .env.template to .env")
    print("2. Add your GOOGLE_API_KEY to .env")
    print("3. Run: uvicorn main:app --reload")
    print("4. Visit: http://localhost:8000/docs")


if __name__ == "__main__":
    asyncio.run(test_setup())
