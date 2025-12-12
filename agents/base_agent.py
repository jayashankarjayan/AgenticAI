"""
Base agent configuration and shared settings.
"""
from google.adk.agents import LlmAgent
from config.settings import settings
from tools.task_status_tool import task_status_tool
from tools.notification_tool import notification_tool
from tools.automation_check_tool import automation_check_tool


# Shared tools for all agents
SHARED_TOOLS = [
    task_status_tool,
    notification_tool,
    automation_check_tool,
]


def create_base_agent(
    name: str,
    description: str,
    tools: list = None,
    model: str = None,
) -> LlmAgent:
    """
    Create a base LLM agent with standard configuration.

    Args:
        name: Agent name
        description: Agent description
        tools: List of tools (defaults to shared tools)
        model: Model name (defaults to settings)

    Returns:
        Configured LlmAgent
    """
    return LlmAgent(
        name=name,
        description=description,
        model=model or settings.adk_model,
        tools=tools or SHARED_TOOLS,
    )
