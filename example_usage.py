"""
Example usage of the ADK Task Management System API.

This script demonstrates how to:
1. Create tasks for a parent ticket
2. Execute a workflow
3. Check workflow status
4. Update task status (for MANUAL tasks)
"""
import asyncio
import httpx


API_BASE = "http://localhost:8000/api/v1"


async def main():
    """Run example workflow."""
    async with httpx.AsyncClient() as client:
        print("=" * 60)
        print("ADK Task Management System - Example Usage")
        print("=" * 60)

        # 1. Create tasks
        print("\n1. Creating tasks for TICKET-12345...")
        create_response = await client.post(
            f"{API_BASE}/tasks/create",
            json={
                "parent_ticket": "TICKET-12345",
                "tasks": [
                    {
                        "task_name": "Initialize database",
                        "operator": "SYSTEMIZE",
                        "has_automation": True,
                        "order": 1,
                        "worknotes": "Setup database schema",
                    },
                    {
                        "task_name": "Deploy to staging",
                        "operator": "SYSTEMIZE",
                        "has_automation": True,
                        "order": 2,
                        "worknotes": "Automated deployment",
                    },
                    {
                        "task_name": "Process batch A",
                        "operator": "PARALLELIZE",
                        "has_automation": True,
                        "order": 3,
                    },
                    {
                        "task_name": "Process batch B",
                        "operator": "PARALLELIZE",
                        "has_automation": True,
                        "order": 4,
                    },
                    {
                        "task_name": "Manager approval",
                        "operator": "MANUAL",
                        "has_automation": False,
                        "order": 5,
                        "worknotes": "Requires manager sign-off",
                    },
                    {
                        "task_name": "Final deployment",
                        "operator": "SYSTEMIZE",
                        "has_automation": False,
                        "order": 6,
                        "worknotes": "Requires manual trigger",
                    },
                ],
            },
        )

        if create_response.status_code == 200:
            data = create_response.json()
            print(f"✓ Created {data['created_tasks']} tasks")
            print(f"  Session ID: {data['session_id']}")
            print(f"  Task IDs: {data['task_ids']}")
        else:
            print(f"✗ Failed to create tasks: {create_response.text}")
            return

        # 2. View tasks
        print("\n2. Viewing all tasks...")
        tasks_response = await client.get(f"{API_BASE}/tasks/TICKET-12345")

        if tasks_response.status_code == 200:
            data = tasks_response.json()
            print(f"✓ Found {len(data['tasks'])} tasks:")
            for task in data["tasks"]:
                print(
                    f"  [{task['id']}] {task['task_name']} - "
                    f"{task['operator']} - {task['status']}"
                )
        else:
            print(f"✗ Failed to get tasks: {tasks_response.text}")

        # 3. Execute workflow
        print("\n3. Executing workflow...")
        workflow_response = await client.post(
            f"{API_BASE}/workflows/execute",
            json={
                "parent_ticket": "TICKET-12345",
                "notification_endpoint": "http://localhost:9000/webhook",
                "async_mode": False,
            },
        )

        if workflow_response.status_code == 200:
            data = workflow_response.json()
            print(f"✓ Workflow execution started")
            print(f"  Status: {data['status']}")
            print(f"  Execution ID: {data['execution_id']}")
        else:
            print(f"✗ Failed to execute workflow: {workflow_response.text}")

        # 4. Check workflow status
        print("\n4. Checking workflow status...")
        status_response = await client.get(f"{API_BASE}/workflows/TICKET-12345/status")

        if status_response.status_code == 200:
            data = status_response.json()
            print(f"✓ Workflow Status:")
            print(f"  Current Phase: {data['current_phase']}")
            print(
                f"  Progress: {data['completed_tasks']}/{data['total_tasks']} tasks completed"
            )
            print(f"  Failed Tasks: {data['failed_tasks']}")
        else:
            print(f"✗ Failed to get status: {status_response.text}")

        # 5. Simulate MANUAL task completion (two-step process)
        print("\n5. Simulating MANUAL task completion...")
        # Find a MANUAL task
        tasks_response = await client.get(f"{API_BASE}/tasks/TICKET-12345")
        if tasks_response.status_code == 200:
            tasks = tasks_response.json()["tasks"]
            manual_tasks = [t for t in tasks if t["operator"] == "MANUAL"]

            if manual_tasks:
                task_id = manual_tasks[0]["id"]

                # Step 1: Move to in_progress
                print(f"  Step 1: Moving task {task_id} to in_progress...")
                update_response = await client.post(
                    f"{API_BASE}/tasks/{task_id}/status",
                    json={
                        "status": "in_progress",
                        "worknotes": "Manager reviewing",
                        "changed_by": "manager@example.com",
                    },
                )

                if update_response.status_code == 200:
                    data = update_response.json()
                    print(f"  ✓ {data['previous_status']} → {data['current_status']}")
                else:
                    print(f"  ✗ Failed to update task: {update_response.text}")

                # Step 2: Move to completed
                print(f"  Step 2: Moving task {task_id} to completed...")
                update_response = await client.post(
                    f"{API_BASE}/tasks/{task_id}/status",
                    json={
                        "status": "completed",
                        "worknotes": "Approved by manager",
                        "changed_by": "manager@example.com",
                    },
                )

                if update_response.status_code == 200:
                    data = update_response.json()
                    print(f"  ✓ {data['previous_status']} → {data['current_status']}")
                else:
                    print(f"  ✗ Failed to update task: {update_response.text}")

        # 6. Get session details
        print("\n6. Getting session details...")
        session_response = await client.get(f"{API_BASE}/sessions/TICKET-12345")

        if session_response.status_code == 200:
            data = session_response.json()
            print(f"✓ Session Details:")
            print(f"  Session ID: {data['session_id']}")
            print(f"  Status: {data['status']}")
            print(f"  Created: {data['created_at']}")
            print(f"  State: {data['state_summary']}")
        else:
            print(f"✗ Failed to get session: {session_response.text}")

        print("\n" + "=" * 60)
        print("Example completed!")
        print("=" * 60)


if __name__ == "__main__":
    print("\n⚠️  Make sure the API server is running:")
    print("   uvicorn main:app --reload\n")
    asyncio.run(main())
