"""
Pytest configuration and shared fixtures.

Provides common fixtures and configuration for all tests.
"""

import pytest
from pathlib import Path
import tempfile
import os

from decision_engine.config import reset_settings, get_settings


@pytest.fixture(autouse=True)
def reset_config():
    """
    Reset configuration before each test.
    
    Ensures tests start with a clean configuration state.
    """
    reset_settings()
    yield
    reset_settings()


@pytest.fixture
def temp_db():
    """
    Create a temporary database for testing.
    
    Yields:
        str: Path to temporary database file
    """
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    
    yield db_path
    
    # Cleanup
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def temp_rules_file():
    """
    Create a temporary rules configuration file for testing.
    
    Yields:
        Path: Path to temporary rules file
    """
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        rules_path = Path(f.name)
    
    yield rules_path
    
    # Cleanup
    if rules_path.exists():
        rules_path.unlink()


@pytest.fixture
def sample_user_attributes():
    """
    Sample user attributes for testing.
    
    Returns:
        dict: Valid user attributes
    """
    return {
        "user_id": "test_user_001",
        "age": 25,
        "country": "US",
        "account_age_days": 365,
        "monthly_volume": 50000.0,
        "kyc_verified": True
    }
