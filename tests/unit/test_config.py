"""
Unit tests for configuration management.

Tests the Settings class and configuration loading.
"""

import os
import pytest
from pathlib import Path

from decision_engine.config import Settings, get_settings, reset_settings


class TestSettings:
    """Test suite for Settings class."""
    
    def test_default_settings(self, monkeypatch):
        """Test that default settings are loaded correctly."""
        # Clear any environment variables that might interfere
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.delenv("RULES_CONFIG_PATH", raising=False)
        monkeypatch.delenv("LOG_LEVEL", raising=False)
        monkeypatch.delenv("LOG_FORMAT", raising=False)
        monkeypatch.delenv("ENVIRONMENT", raising=False)
        
        settings = Settings()
        
        assert settings.database_url == "sqlite:///./evaluations.db"
        assert settings.rules_config_path == "./config/rules.json"
        assert settings.log_level == "INFO"
        assert settings.log_format == "json"
        assert settings.cors_origins == ["http://localhost:3000"]
        assert settings.max_concurrent_requests == 100
        assert settings.app_name == "Decision Engine API"
        assert settings.app_version == "1.0.0"
        assert settings.environment == "development"
    
    def test_environment_override(self, monkeypatch):
        """Test that environment variables override defaults."""
        monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/test")
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")
        monkeypatch.setenv("ENVIRONMENT", "production")
        
        settings = Settings()
        
        assert settings.database_url == "postgresql://localhost/test"
        assert settings.log_level == "DEBUG"
        assert settings.environment == "production"
    
    def test_get_rules_config_path(self):
        """Test getting absolute path to rules configuration."""
        settings = Settings()
        path = settings.get_rules_config_path()
        
        assert isinstance(path, Path)
        assert path.is_absolute()
    
    def test_is_production(self):
        """Test production environment detection."""
        settings = Settings(environment="production")
        assert settings.is_production() is True
        
        settings = Settings(environment="development")
        assert settings.is_production() is False
    
    def test_is_development(self):
        """Test development environment detection."""
        settings = Settings(environment="development")
        assert settings.is_development() is True
        
        settings = Settings(environment="production")
        assert settings.is_development() is False


class TestGetSettings:
    """Test suite for get_settings function."""
    
    def test_get_settings_singleton(self):
        """Test that get_settings returns the same instance."""
        reset_settings()
        
        settings1 = get_settings()
        settings2 = get_settings()
        
        assert settings1 is settings2
    
    def test_reset_settings(self):
        """Test that reset_settings clears the cached instance."""
        settings1 = get_settings()
        reset_settings()
        settings2 = get_settings()
        
        assert settings1 is not settings2
