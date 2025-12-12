"""
Application configuration settings.
"""
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application Configuration
    app_name: str = Field(default="adk-task-management", alias="APP_NAME")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    debug: bool = Field(default=False, alias="DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Database Configuration
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/tasks.db",
        alias="DATABASE_URL"
    )

    # API Configuration
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_base_url: str = Field(default="http://localhost:8000", alias="API_BASE_URL")

    # Google ADK Configuration
    adk_model: str = Field(default="gemini-2.0-flash-exp", alias="ADK_MODEL")
    google_api_key: Optional[str] = Field(default=None, alias="GOOGLE_API_KEY")
    google_project_id: Optional[str] = Field(default=None, alias="GOOGLE_PROJECT_ID")

    # Notification Settings
    default_notification_endpoint: str = Field(
        default="http://localhost:9000/webhook",
        alias="DEFAULT_NOTIFICATION_ENDPOINT"
    )
    notification_timeout: int = Field(default=30, alias="NOTIFICATION_TIMEOUT")
    notification_max_retries: int = Field(default=3, alias="NOTIFICATION_MAX_RETRIES")

    # Session Management
    session_storage: str = Field(default="database", alias="SESSION_STORAGE")
    session_cleanup_days: int = Field(default=30, alias="SESSION_CLEANUP_DAYS")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Global settings instance
settings = Settings()
