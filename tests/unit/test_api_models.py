"""
Unit tests for API models (Pydantic request/response models).

Tests validation logic, field constraints, and error handling
for EvaluationRequest, EvaluationResponse, and EvaluationDetail models.
"""

import pytest
from datetime import datetime
import uuid
from pydantic import ValidationError

from decision_engine.api_models import (
    EvaluationRequest,
    EvaluationResponse,
    EvaluationDetail,
    ErrorResponse,
    ErrorDetail,
)


class TestEvaluationRequest:
    """Test EvaluationRequest model validation."""

    def test_valid_request(self):
        """Test that valid request data is accepted."""
        request = EvaluationRequest(
            user_id="user_001",
            age=25,
            country="US",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=True
        )
        
        assert request.user_id == "user_001"
        assert request.age == 25
        assert request.country == "US"
        assert request.account_age_days == 365
        assert request.monthly_volume == 50000.0
        assert request.kyc_verified is True

    def test_user_id_validation_empty(self):
        """Test that empty user_id is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationRequest(
                user_id="",
                age=25,
                country="US",
                account_age_days=365,
                monthly_volume=50000.0,
                kyc_verified=True
            )
        
        errors = exc_info.value.errors()
        assert any("user_id" in str(error) for error in errors)

    def test_user_id_validation_whitespace(self):
        """Test that whitespace-only user_id is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationRequest(
                user_id="   ",
                age=25,
                country="US",
                account_age_days=365,
                monthly_volume=50000.0,
                kyc_verified=True
            )
        
        errors = exc_info.value.errors()
        assert any("user_id" in str(error) for error in errors)

    def test_user_id_strips_whitespace(self):
        """Test that user_id whitespace is stripped."""
        request = EvaluationRequest(
            user_id="  user_001  ",
            age=25,
            country="US",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=True
        )
        
        assert request.user_id == "user_001"

    def test_age_validation_negative(self):
        """Test that negative age is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationRequest(
                user_id="user_001",
                age=-1,
                country="US",
                account_age_days=365,
                monthly_volume=50000.0,
                kyc_verified=True
            )
        
        errors = exc_info.value.errors()
        assert any("age" in str(error) for error in errors)

    def test_age_validation_too_high(self):
        """Test that age > 150 is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationRequest(
                user_id="user_001",
                age=151,
                country="US",
                account_age_days=365,
                monthly_volume=50000.0,
                kyc_verified=True
            )
        
        errors = exc_info.value.errors()
        assert any("age" in str(error) for error in errors)

    def test_age_boundary_values(self):
        """Test that age boundary values (0, 150) are accepted."""
        # Test age = 0
        request_min = EvaluationRequest(
            user_id="user_001",
            age=0,
            country="US",
            account_age_days=0,
            monthly_volume=0.0,
            kyc_verified=False
        )
        assert request_min.age == 0
        
        # Test age = 150
        request_max = EvaluationRequest(
            user_id="user_002",
            age=150,
            country="US",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=True
        )
        assert request_max.age == 150

    def test_country_validation_invalid_code(self):
        """Test that invalid country code is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationRequest(
                user_id="user_001",
                age=25,
                country="XX",
                account_age_days=365,
                monthly_volume=50000.0,
                kyc_verified=True
            )
        
        errors = exc_info.value.errors()
        assert any("country" in str(error) for error in errors)

    def test_country_validation_three_letter_code(self):
        """Test that three-letter country code is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationRequest(
                user_id="user_001",
                age=25,
                country="USA",
                account_age_days=365,
                monthly_volume=50000.0,
                kyc_verified=True
            )
        
        errors = exc_info.value.errors()
        assert any("country" in str(error) for error in errors)

    def test_country_code_uppercase_conversion(self):
        """Test that country code is converted to uppercase."""
        request = EvaluationRequest(
            user_id="user_001",
            age=25,
            country="us",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=True
        )
        
        assert request.country == "US"

    def test_country_validation_valid_codes(self):
        """Test that various valid country codes are accepted."""
        valid_codes = ["US", "GB", "CA", "AU", "DE", "FR", "JP", "IN"]
        
        for code in valid_codes:
            request = EvaluationRequest(
                user_id="user_001",
                age=25,
                country=code,
                account_age_days=365,
                monthly_volume=50000.0,
                kyc_verified=True
            )
            assert request.country == code

    def test_account_age_days_validation_negative(self):
        """Test that negative account_age_days is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationRequest(
                user_id="user_001",
                age=25,
                country="US",
                account_age_days=-1,
                monthly_volume=50000.0,
                kyc_verified=True
            )
        
        errors = exc_info.value.errors()
        assert any("account_age_days" in str(error) for error in errors)

    def test_account_age_days_zero(self):
        """Test that account_age_days = 0 is accepted."""
        request = EvaluationRequest(
            user_id="user_001",
            age=25,
            country="US",
            account_age_days=0,
            monthly_volume=50000.0,
            kyc_verified=True
        )
        
        assert request.account_age_days == 0

    def test_monthly_volume_validation_negative(self):
        """Test that negative monthly_volume is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationRequest(
                user_id="user_001",
                age=25,
                country="US",
                account_age_days=365,
                monthly_volume=-100.0,
                kyc_verified=True
            )
        
        errors = exc_info.value.errors()
        assert any("monthly_volume" in str(error) for error in errors)

    def test_monthly_volume_zero(self):
        """Test that monthly_volume = 0 is accepted."""
        request = EvaluationRequest(
            user_id="user_001",
            age=25,
            country="US",
            account_age_days=365,
            monthly_volume=0.0,
            kyc_verified=True
        )
        
        assert request.monthly_volume == 0.0

    def test_kyc_verified_boolean(self):
        """Test that kyc_verified accepts boolean values."""
        request_true = EvaluationRequest(
            user_id="user_001",
            age=25,
            country="US",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=True
        )
        assert request_true.kyc_verified is True
        
        request_false = EvaluationRequest(
            user_id="user_002",
            age=25,
            country="US",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=False
        )
        assert request_false.kyc_verified is False

    def test_missing_required_fields(self):
        """Test that missing required fields are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationRequest(
                user_id="user_001",
                age=25,
                country="US"
                # Missing: account_age_days, monthly_volume, kyc_verified
            )
        
        errors = exc_info.value.errors()
        assert len(errors) >= 3  # At least 3 missing fields


class TestEvaluationResponse:
    """Test EvaluationResponse model validation."""

    def test_valid_response(self):
        """Test that valid response data is accepted."""
        response = EvaluationResponse(
            decision="APPROVE",
            score=0.75,
            reasons=["Account is mature", "High volume"],
            rules_triggered=["account_maturity", "high_volume"],
            evaluation_id=uuid.uuid4(),
            timestamp=datetime.utcnow(),
            is_duplicate=False
        )
        
        assert response.decision == "APPROVE"
        assert response.score == 0.75
        assert len(response.reasons) == 2
        assert len(response.rules_triggered) == 2
        assert response.is_duplicate is False

    def test_decision_validation_invalid(self):
        """Test that invalid decision values are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationResponse(
                decision="INVALID",
                score=0.75,
                reasons=["Test"],
                rules_triggered=["test_rule"],
                evaluation_id=uuid.uuid4(),
                timestamp=datetime.utcnow()
            )
        
        errors = exc_info.value.errors()
        assert any("decision" in str(error) for error in errors)

    def test_decision_valid_values(self):
        """Test that all valid decision values are accepted."""
        valid_decisions = ["APPROVE", "REJECT", "REVIEW"]
        
        for decision in valid_decisions:
            response = EvaluationResponse(
                decision=decision,
                score=0.5,
                reasons=["Test"],
                rules_triggered=["test_rule"],
                evaluation_id=uuid.uuid4(),
                timestamp=datetime.utcnow()
            )
            assert response.decision == decision

    def test_score_validation_negative(self):
        """Test that negative score is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationResponse(
                decision="APPROVE",
                score=-0.1,
                reasons=["Test"],
                rules_triggered=["test_rule"],
                evaluation_id=uuid.uuid4(),
                timestamp=datetime.utcnow()
            )
        
        errors = exc_info.value.errors()
        assert any("score" in str(error) for error in errors)

    def test_score_validation_too_high(self):
        """Test that score > 1.0 is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            EvaluationResponse(
                decision="APPROVE",
                score=1.1,
                reasons=["Test"],
                rules_triggered=["test_rule"],
                evaluation_id=uuid.uuid4(),
                timestamp=datetime.utcnow()
            )
        
        errors = exc_info.value.errors()
        assert any("score" in str(error) for error in errors)

    def test_score_boundary_values(self):
        """Test that score boundary values (0.0, 1.0) are accepted."""
        # Test score = 0.0
        response_min = EvaluationResponse(
            decision="REJECT",
            score=0.0,
            reasons=["Hard reject"],
            rules_triggered=["kyc_required"],
            evaluation_id=uuid.uuid4(),
            timestamp=datetime.utcnow()
        )
        assert response_min.score == 0.0
        
        # Test score = 1.0
        response_max = EvaluationResponse(
            decision="APPROVE",
            score=1.0,
            reasons=["All rules passed"],
            rules_triggered=["rule1", "rule2"],
            evaluation_id=uuid.uuid4(),
            timestamp=datetime.utcnow()
        )
        assert response_max.score == 1.0

    def test_is_duplicate_default_false(self):
        """Test that is_duplicate defaults to False."""
        response = EvaluationResponse(
            decision="APPROVE",
            score=0.75,
            reasons=["Test"],
            rules_triggered=["test_rule"],
            evaluation_id=uuid.uuid4(),
            timestamp=datetime.utcnow()
        )
        
        assert response.is_duplicate is False


class TestEvaluationDetail:
    """Test EvaluationDetail model validation."""

    def test_valid_detail(self):
        """Test that valid detail data is accepted."""
        input_attrs = EvaluationRequest(
            user_id="user_001",
            age=25,
            country="US",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=True
        )
        
        detail = EvaluationDetail(
            evaluation_id=uuid.uuid4(),
            decision="APPROVE",
            score=0.75,
            reasons=["Account is mature"],
            rules_triggered=["account_maturity"],
            timestamp=datetime.utcnow(),
            input_attributes=input_attrs,
            input_hash="a" * 64  # 64-character hash
        )
        
        assert detail.decision == "APPROVE"
        assert detail.score == 0.75
        assert detail.input_attributes.user_id == "user_001"
        assert len(detail.input_hash) == 64

    def test_input_hash_validation_too_short(self):
        """Test that input_hash shorter than 64 characters is rejected."""
        input_attrs = EvaluationRequest(
            user_id="user_001",
            age=25,
            country="US",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=True
        )
        
        with pytest.raises(ValidationError) as exc_info:
            EvaluationDetail(
                evaluation_id=uuid.uuid4(),
                decision="APPROVE",
                score=0.75,
                reasons=["Test"],
                rules_triggered=["test_rule"],
                timestamp=datetime.utcnow(),
                input_attributes=input_attrs,
                input_hash="abc123"  # Too short
            )
        
        errors = exc_info.value.errors()
        assert any("input_hash" in str(error) for error in errors)

    def test_input_hash_validation_too_long(self):
        """Test that input_hash longer than 64 characters is rejected."""
        input_attrs = EvaluationRequest(
            user_id="user_001",
            age=25,
            country="US",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=True
        )
        
        with pytest.raises(ValidationError) as exc_info:
            EvaluationDetail(
                evaluation_id=uuid.uuid4(),
                decision="APPROVE",
                score=0.75,
                reasons=["Test"],
                rules_triggered=["test_rule"],
                timestamp=datetime.utcnow(),
                input_attributes=input_attrs,
                input_hash="a" * 65  # Too long
            )
        
        errors = exc_info.value.errors()
        assert any("input_hash" in str(error) for error in errors)


class TestErrorResponse:
    """Test ErrorResponse model validation."""

    def test_valid_error_response(self):
        """Test that valid error response is accepted."""
        error = ErrorResponse(
            error="validation_error",
            message="Request validation failed",
            details=[
                ErrorDetail(field="age", error="Must be between 0 and 150")
            ],
            timestamp=datetime.utcnow(),
            correlation_id="test-123"
        )
        
        assert error.error == "validation_error"
        assert error.message == "Request validation failed"
        assert len(error.details) == 1
        assert error.details[0].field == "age"

    def test_error_response_default_values(self):
        """Test that error response has correct default values."""
        error = ErrorResponse(
            error="not_found",
            message="Resource not found"
        )
        
        assert error.details == []
        assert error.correlation_id == ""
        assert isinstance(error.timestamp, datetime)

    def test_error_detail_model(self):
        """Test ErrorDetail model."""
        detail = ErrorDetail(
            field="country",
            error="Invalid country code"
        )
        
        assert detail.field == "country"
        assert detail.error == "Invalid country code"
