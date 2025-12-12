"""
ParallelizeCoordinatorAgent for handling PARALLELIZE operator tasks.
"""
from google.adk.agents import LlmAgent
from agents.base_agent import create_base_agent
from utils.logger import get_logger

logger = get_logger(__name__)


PARALLELIZE_AGENT_PROMPT = """
You are a ParallelizeTaskAgent responsible for processing a single PARALLELIZE operator task.

For the task you receive:
1. Use update_task_status to mark as 'in_progress'
2. If has_automation is True:
   - Use check_automation to verify completion
   - Use update_task_status to mark as 'completed'
3. If has_automation is False:
   - Use send_notification to notify external system

Process the task efficiently and independently.
"""


def create_parallelize_agent() -> LlmAgent:
    """
    Create a ParallelizeTaskAgent for a single PARALLELIZE task.

    Returns:
        Configured LlmAgent for PARALLELIZE tasks
    """
    return create_base_agent(
        name="ParallelizeTaskAgent",
        description="Processes a single PARALLELIZE operator task independently",
    )
