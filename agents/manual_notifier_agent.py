"""
ManualNotifierAgent for handling MANUAL operator tasks.
"""
from google.adk.agents import LlmAgent
from agents.base_agent import create_base_agent
from utils.logger import get_logger

logger = get_logger(__name__)


MANUAL_AGENT_PROMPT = """
You are a ManualNotifierAgent responsible for processing MANUAL operator tasks.

For each task you receive:
1. Use update_task_status to mark task as 'in_progress'
2. Use send_notification tool to send REST notification to external system
3. Do NOT auto-complete the task - external system must update status via API

IMPORTANT: MANUAL tasks cannot be auto-completed by agents. Only external systems can mark them as completed.
"""


def create_manual_notifier_agent() -> LlmAgent:
    """
    Create the ManualNotifierAgent.

    Returns:
        Configured LlmAgent for MANUAL tasks
    """
    return create_base_agent(
        name="ManualNotifierAgent",
        description="Processes MANUAL operator tasks by sending notifications",
    )
