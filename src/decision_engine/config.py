"""
Configuration management module for the Decision Engine.

Handles loading and validation of environment variables and application settings.
"""

import os
from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All settings can be overridden via environment variables or .env file.
    """
    
    # Database configuration
    database_url: str = Field(
        default="sqlite:///./evaluations.db",
        description="Database connection URL"
    )
    
    # Rule configuration
    rules_config_path: str = Field(
        default="./config/rules.json",
        description="Path to rules configuration file"
    )
    
    # Logging configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)"
    )
    
    log_format: str = Field(
        default="json",
        description="Log format (json or text)"
    )
    
    # API configuration
    cors_origins: list[str] = Field(
        default=["http://localhost:3000"],
        description="Allowed CORS origins"
    )
    
    max_concurrent_requests: int = Field(
        default=100,
        description="Maximum number of concurrent requests"
    )
    
    # Application metadata
    app_name: str = Field(
        default="Decision Engine API",
        description="Application name"
    )
    
    app_version: str = Field(
        default="1.0.0",
        description="Application version"
    )
    
    # Environment
    environment: str = Field(
        default="development",
        description="Environment (development, staging, production)"
    )
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    def get_rules_config_path(self) -> Path:
        """Get the absolute path to the rules configuration file."""
        return Path(self.rules_config_path).resolve()
    
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"
    
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment.lower() == "development"


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get the global settings instance.
    
    Creates a new instance on first call, then returns the cached instance.
    This ensures settings are loaded once and reused throughout the application.
    
    Returns:
        Settings: The application settings instance
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """
    Reset the global settings instance.
    
    Useful for testing to ensure a clean state between tests.
    """
    global _settings
    _settings = None
