"""
Basic tests for the FastAPI application endpoints.

These tests verify that the API endpoints are working correctly with
proper request/response handling, validation, and error handling.
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime
import uuid
import os
import tempfile

from decision_engine.app import app
from decision_engine.config import get_settings, reset_settings


@pytest.fixture(scope="session")
def test_db():
    """Create a temporary test database."""
    # Create a temporary database file
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)
    
    # Set environment variable for test database
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
    
    yield db_path
    
    # Cleanup
    try:
        os.unlink(db_path)
    except:
        pass


@pytest.fixture
def client(test_db):
    """Create a test client for the FastAPI application."""
    # Reset settings to pick up test database URL
    reset_settings()
    
    # Create test client with lifespan context
    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client):
    """Test the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    assert "status" in data
    assert "database" in data
    assert "rules_loaded" in data
    assert "version" in data


def test_evaluate_valid_request(client):
    """Test POST /evaluate with valid request."""
    request_data = {
        "user_id": "test_user_001",
        "age": 25,
        "country": "US",
        "account_age_days": 365,
        "monthly_volume": 50000.0,
        "kyc_verified": True
    }
    
    response = client.post("/evaluate", json=request_data)
    assert response.status_code == 200
    
    data = response.json()
    assert "decision" in data
    assert data["decision"] in ["APPROVE", "REJECT", "REVIEW"]
    assert "score" in data
    assert 0.0 <= data["score"] <= 1.0
    assert "reasons" in data
    assert isinstance(data["reasons"], list)
    assert "rules_triggered" in data
    assert isinstance(data["rules_triggered"], list)
    assert "evaluation_id" in data
    assert "timestamp" in data
    assert "is_duplicate" in data


def test_evaluate_duplicate_request(client):
    """Test that duplicate requests return cached results."""
    request_data = {
        "user_id": "test_user_duplicate",
        "age": 30,
        "country": "GB",
        "account_age_days": 500,
        "monthly_volume": 75000.0,
        "kyc_verified": True
    }
    
    # First request
    response1 = client.post("/evaluate", json=request_data)
    assert response1.status_code == 200
    data1 = response1.json()
    assert data1["is_duplicate"] is False
    evaluation_id_1 = data1["evaluation_id"]
    
    # Second request (duplicate)
    response2 = client.post("/evaluate", json=request_data)
    assert response2.status_code == 200
    data2 = response2.json()
    assert data2["is_duplicate"] is True
    assert data2["evaluation_id"] == evaluation_id_1


def test_evaluate_invalid_age(client):
    """Test POST /evaluate with invalid age."""
    request_data = {
        "user_id": "test_user_002",
        "age": 200,  # Invalid: > 150
        "country": "US",
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": True
    }
    
    response = client.post("/evaluate", json=request_data)
    # FastAPI returns 422 for Pydantic validation errors
    assert response.status_code == 422
    
    data = response.json()
    # Check that error details are present
    assert "detail" in data


def test_evaluate_invalid_country(client):
    """Test POST /evaluate with invalid country code."""
    request_data = {
        "user_id": "test_user_003",
        "age": 25,
        "country": "USA",  # Invalid: should be 2-letter code
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": True
    }
    
    response = client.post("/evaluate", json=request_data)
    # FastAPI returns 422 for Pydantic validation errors
    assert response.status_code == 422


def test_evaluate_missing_field(client):
    """Test POST /evaluate with missing required field."""
    request_data = {
        "user_id": "test_user_004",
        "age": 25,
        # Missing country
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": True
    }
    
    response = client.post("/evaluate", json=request_data)
    assert response.status_code == 422  # Unprocessable Entity


def test_get_evaluation_valid_id(client):
    """Test GET /evaluations/{evaluation_id} with valid ID."""
    # First create an evaluation
    request_data = {
        "user_id": "test_user_005",
        "age": 25,
        "country": "CA",
        "account_age_days": 200,
        "monthly_volume": 20000.0,
        "kyc_verified": True
    }
    
    create_response = client.post("/evaluate", json=request_data)
    assert create_response.status_code == 200
    evaluation_id = create_response.json()["evaluation_id"]
    
    # Now retrieve it
    get_response = client.get(f"/evaluations/{evaluation_id}")
    assert get_response.status_code == 200
    
    data = get_response.json()
    assert data["evaluation_id"] == evaluation_id
    assert "decision" in data
    assert "score" in data
    assert "reasons" in data
    assert "rules_triggered" in data
    assert "timestamp" in data
    assert "input_attributes" in data
    assert "input_hash" in data


def test_get_evaluation_not_found(client):
    """Test GET /evaluations/{evaluation_id} with non-existent ID."""
    fake_id = str(uuid.uuid4())
    response = client.get(f"/evaluations/{fake_id}")
    assert response.status_code == 404
    
    data = response.json()
    assert "error" in data
    assert "message" in data


def test_get_evaluation_invalid_id_format(client):
    """Test GET /evaluations/{evaluation_id} with invalid UUID format."""
    response = client.get("/evaluations/not-a-uuid")
    assert response.status_code == 400
    
    data = response.json()
    assert "error" in data
    assert "message" in data


def test_hard_reject_rule(client):
    """Test that hard reject rules work correctly."""
    request_data = {
        "user_id": "test_user_006",
        "age": 17,  # Under 18 - should trigger hard reject
        "country": "US",
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": True
    }
    
    response = client.post("/evaluate", json=request_data)
    assert response.status_code == 200
    
    data = response.json()
    assert data["decision"] == "REJECT"
    assert data["score"] == 0.0
    assert "Hard rejection rule triggered" in data["reasons"]


def test_kyc_not_verified_hard_reject(client):
    """Test that KYC not verified triggers hard reject."""
    request_data = {
        "user_id": "test_user_007",
        "age": 25,
        "country": "US",
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": False  # Should trigger hard reject
    }
    
    response = client.post("/evaluate", json=request_data)
    assert response.status_code == 200
    
    data = response.json()
    assert data["decision"] == "REJECT"
    assert data["score"] == 0.0


def test_correlation_id_in_response(client):
    """Test that correlation ID is included in response headers."""
    request_data = {
        "user_id": "test_user_008",
        "age": 25,
        "country": "US",
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": True
    }
    
    response = client.post("/evaluate", json=request_data)
    assert response.status_code == 200
    assert "X-Correlation-ID" in response.headers


def test_custom_correlation_id(client):
    """Test that custom correlation ID is preserved."""
    custom_correlation_id = str(uuid.uuid4())
    request_data = {
        "user_id": "test_user_009",
        "age": 25,
        "country": "US",
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": True
    }
    
    response = client.post(
        "/evaluate",
        json=request_data,
        headers={"X-Correlation-ID": custom_correlation_id}
    )
    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == custom_correlation_id
