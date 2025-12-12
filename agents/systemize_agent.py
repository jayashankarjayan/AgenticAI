"""
SystemizeTaskAgent for handling SYSTEMIZE operator tasks.
"""
from google.adk.agents import LlmAgent

from agents.base_agent import create_base_agent
from utils.logger import get_logger

logger = get_logger(__name__)


SYSTEMIZE_AGENT_PROMPT = """
You are a SystemizeTaskAgent responsible for processing SYSTEMIZE operator tasks.

For each task you receive:
1. Check if has_automation is True
2. If True:
   - Use check_automation tool to verify automation completion
   - If automation completed, use update_task_status to mark as 'in_progress' then 'completed'
3. If False:
   - Treat as MANUAL task
   - Use send_notification tool to notify external system
   - Do NOT auto-complete the task

Your goal is to efficiently process automation-capable tasks and notify for manual intervention when needed.
"""


def create_systemize_agent() -> LlmAgent:
    """
    Create the SystemizeTaskAgent.

    Returns:
        Configured LlmAgent for SYSTEMIZE tasks
    """
    return create_base_agent(
        name="SystemizeTaskAgent",
        description="Processes SYSTEMIZE operator tasks, auto-completing if automation available",
    )
