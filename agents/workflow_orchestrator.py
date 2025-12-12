"""
Workflow orchestrator using SequentialAgent, LoopAgent, and ParallelAgent.
"""
from typing import List, Dict, Any
from google.adk.agents import LlmAgent, SequentialAgent, LoopAgent, ParallelAgent, InvocationContext, Agent
from database.db_connection import AsyncSessionLocal
from services.task_service import TaskService
from utils.enums import TaskOperator
from agents.systemize_agent import create_systemize_agent
from agents.manual_notifier_agent import create_manual_notifier_agent
from agents.parallelize_coordinator_agent import create_parallelize_agent
from agents.base_agent import create_base_agent
from utils.logger import get_logger

logger = get_logger(__name__)


class WorkflowOrchestrator:
    """Orchestrates task workflow using ADK multi-agent patterns."""

    def __init__(self, parent_ticket: str, notification_endpoint: str = None):
        self.parent_ticket = parent_ticket
        self.notification_endpoint = notification_endpoint

    async def prepare_tasks(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Fetch and group tasks by operator.

        Returns:
            Dictionary of tasks grouped by operator
        """
        async with AsyncSessionLocal() as db:
            task_service = TaskService(db)
            all_tasks = await task_service.get_tasks_by_parent_ticket(self.parent_ticket)

            tasks_by_operator = {
                TaskOperator.PARALLELIZE.value: [],
                TaskOperator.SYSTEMIZE.value: [],
                TaskOperator.MANUAL.value: [],
            }

            for task in all_tasks:
                task_dict = {
                    "id": task.id,
                    "task_name": task.task_name,
                    "operator": task.operator,
                    "has_automation": task.has_automation,
                    "order_index": task.order_index,
                    "status": task.status,
                    "parent_ticket": task.parent_ticket,
                }
                tasks_by_operator[task.operator].append(task_dict)

            logger.info(
                "Tasks prepared",
                parent_ticket=self.parent_ticket,
                parallelize=len(tasks_by_operator[TaskOperator.PARALLELIZE.value]),
                systemize=len(tasks_by_operator[TaskOperator.SYSTEMIZE.value]),
                manual=len(tasks_by_operator[TaskOperator.MANUAL.value]),
            )

            return tasks_by_operator

    def create_parallel_agents(self, tasks: List[Dict[str, Any]]) -> List[Agent]:
        """Create agents for parallel execution."""
        agents = []
        for task in tasks:
            agent = create_parallelize_agent()
            agents.append(agent)
        return agents

    def create_workflow_agent(self) -> SequentialAgent:
        """
        Create the master workflow agent.

        Returns:
            Configured SequentialAgent for workflow orchestration
        """
        # For simplicity, we'll execute phases sequentially
        # In production, you'd customize based on actual task data

        # Phase 1: Parallelize tasks
        parallelize_phase = create_base_agent(
            name="ParallelizePhase",
            description="Handles all PARALLELIZE operator tasks concurrently",
        )

        # Phase 2: Systemize tasks (loop)
        systemize_phase = create_systemize_agent()

        # Phase 3: Manual tasks
        manual_phase = create_manual_notifier_agent()

        # Create sequential workflow
        master_agent = SequentialAgent(
            name="MasterWorkflowAgent",
            description=f"Orchestrates workflow for {self.parent_ticket}",
            sub_agents=[
                parallelize_phase,
                systemize_phase,
                manual_phase,
            ],
        )

        return master_agent

    async def execute(self) -> Dict[str, Any]:
        """
        Execute the workflow.

        Returns:
            Execution result
        """
        logger.info("Starting workflow execution", parent_ticket=self.parent_ticket)

        try:
            # Prepare tasks
            tasks_by_operator = await self.prepare_tasks()

            # Create context
            context = InvocationContext(
                session_id=f"session_{self.parent_ticket}",
                user_id=self.parent_ticket,
            )

            # Store in context state
            context.state["parent_ticket"] = self.parent_ticket
            context.state["tasks_by_operator"] = tasks_by_operator
            context.state["notification_endpoint"] = self.notification_endpoint

            # Create and execute workflow
            workflow_agent = self.create_workflow_agent()

            # Execute workflow
            result = await workflow_agent.run_async(
                f"Process all tasks for {self.parent_ticket}. "
                f"Handle PARALLELIZE tasks first, then SYSTEMIZE tasks, then MANUAL tasks.",
                context=context,
            )

            logger.info(
                "Workflow execution completed",
                parent_ticket=self.parent_ticket,
                result=str(result)[:200],
            )

            return {
                "success": True,
                "parent_ticket": self.parent_ticket,
                "result": str(result),
                "tasks_processed": sum(len(v) for v in tasks_by_operator.values()),
            }

        except Exception as e:
            logger.error(
                "Workflow execution failed",
                parent_ticket=self.parent_ticket,
                error=str(e),
            )
            return {
                "success": False,
                "parent_ticket": self.parent_ticket,
                "error": str(e),
            }
