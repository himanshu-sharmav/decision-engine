"""
Pydantic models for API requests and responses.

This module defines the data models for the REST API endpoints,
including request validation, response formatting, and error handling.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Literal, List
from datetime import datetime
import uuid
import pycountry


class EvaluationRequest(BaseModel):
    """
    Request model for POST /evaluate endpoint.
    
    Represents user attributes to be evaluated against business rules.
    All fields are validated according to business requirements.
    
    Attributes:
        user_id: Unique identifier for the user (non-empty string)
        age: User's age in years (0-150)
        country: ISO 3166-1 alpha-2 country code (e.g., "US", "GB")
        account_age_days: Number of days since account creation (non-negative)
        monthly_volume: Monthly transaction volume in currency units (non-negative)
        kyc_verified: Whether user has completed KYC verification
    
    Validates: Requirements 1.2, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6
    """
    user_id: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Unique identifier for the user"
    )
    age: int = Field(
        ...,
        ge=0,
        le=150,
        description="User's age in years, must be between 0 and 150"
    )
    country: str = Field(
        ...,
        min_length=2,
        max_length=2,
        description="ISO 3166-1 alpha-2 country code (e.g., 'US', 'GB')"
    )
    account_age_days: int = Field(
        ...,
        ge=0,
        description="Number of days since account creation, must be non-negative"
    )
    monthly_volume: float = Field(
        ...,
        ge=0.0,
        description="Monthly transaction volume in currency units, must be non-negative"
    )
    kyc_verified: bool = Field(
        ...,
        description="Whether user has completed KYC verification"
    )
    
    @field_validator('user_id')
    @classmethod
    def validate_user_id_not_empty(cls, v: str) -> str:
        """
        Validate that user_id is not empty or whitespace-only.
        
        Validates: Requirement 8.1
        
        Raises:
            ValueError: If user_id is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError("user_id must not be empty or whitespace-only")
        return v.strip()
    
    @field_validator('country')
    @classmethod
    def validate_country_code(cls, v: str) -> str:
        """
        Validate that country is a valid ISO 3166-1 alpha-2 country code.
        
        Validates: Requirement 8.3
        
        Raises:
            ValueError: If country code is not a valid ISO 3166-1 alpha-2 code
        """
        # Convert to uppercase for consistency
        country_code = v.upper()
        
        # Validate using pycountry library
        try:
            country = pycountry.countries.get(alpha_2=country_code)
            if country is None:
                raise ValueError(
                    f"Invalid country code: '{v}'. Must be a valid ISO 3166-1 alpha-2 code (e.g., 'US', 'GB', 'CA')"
                )
        except (KeyError, AttributeError):
            raise ValueError(
                f"Invalid country code: '{v}'. Must be a valid ISO 3166-1 alpha-2 code (e.g., 'US', 'GB', 'CA')"
            )
        
        return country_code

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "user_id": "user_001",
                    "age": 25,
                    "country": "US",
                    "account_age_days": 365,
                    "monthly_volume": 50000.0,
                    "kyc_verified": True
                },
                {
                    "user_id": "user_002",
                    "age": 17,
                    "country": "GB",
                    "account_age_days": 30,
                    "monthly_volume": 1000.0,
                    "kyc_verified": False
                }
            ]
        }
    }


class EvaluationResponse(BaseModel):
    """
    Response model for POST /evaluate endpoint.
    
    Contains the decision result, score, explanation, and metadata
    for an evaluation request.
    
    Attributes:
        decision: Final decision (APPROVE, REJECT, or REVIEW)
        score: Normalized score between 0.0 and 1.0
        reasons: Human-readable explanations for the decision
        rules_triggered: List of rule IDs that were triggered
        evaluation_id: Unique identifier for this evaluation (UUID)
        timestamp: ISO 8601 timestamp when evaluation was performed
        is_duplicate: Whether this request was a duplicate (deduplicated)
    
    Validates: Requirements 1.3, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6
    """
    decision: Literal["APPROVE", "REJECT", "REVIEW"] = Field(
        ...,
        description="Final decision: APPROVE, REJECT, or REVIEW"
    )
    score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized score between 0.0 and 1.0"
    )
    reasons: List[str] = Field(
        ...,
        description="Human-readable explanations for the decision"
    )
    rules_triggered: List[str] = Field(
        ...,
        description="List of rule IDs that were triggered during evaluation"
    )
    evaluation_id: uuid.UUID = Field(
        ...,
        description="Unique identifier for this evaluation"
    )
    timestamp: datetime = Field(
        ...,
        description="ISO 8601 timestamp when evaluation was performed"
    )
    is_duplicate: bool = Field(
        default=False,
        description="Whether this request was a duplicate (deduplicated)"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "decision": "APPROVE",
                    "score": 0.75,
                    "reasons": [
                        "Account is mature (90+ days)",
                        "High monthly transaction volume",
                        "User from trusted country"
                    ],
                    "rules_triggered": [
                        "account_maturity",
                        "high_volume",
                        "trusted_country"
                    ],
                    "evaluation_id": "550e8400-e29b-41d4-a716-446655440000",
                    "timestamp": "2024-01-15T10:30:00Z",
                    "is_duplicate": False
                },
                {
                    "decision": "REJECT",
                    "score": 0.0,
                    "reasons": [
                        "Hard rejection rule triggered",
                        "KYC verification is required"
                    ],
                    "rules_triggered": ["kyc_required"],
                    "evaluation_id": "550e8400-e29b-41d4-a716-446655440001",
                    "timestamp": "2024-01-15T10:31:00Z",
                    "is_duplicate": False
                }
            ]
        }
    }


class EvaluationDetail(BaseModel):
    """
    Detailed evaluation model for GET /evaluations/{evaluation_id} endpoint.
    
    Contains complete evaluation information including the original input
    attributes and input hash for audit purposes.
    
    Attributes:
        evaluation_id: Unique identifier for this evaluation (UUID)
        decision: Final decision (APPROVE, REJECT, or REVIEW)
        score: Normalized score between 0.0 and 1.0
        reasons: Human-readable explanations for the decision
        rules_triggered: List of rule IDs that were triggered
        timestamp: ISO 8601 timestamp when evaluation was performed
        input_attributes: Original input attributes used for evaluation
        input_hash: SHA-256 hash of input attributes (for deduplication)
    
    Validates: Requirements 2.4, 2.5
    """
    evaluation_id: uuid.UUID = Field(
        ...,
        description="Unique identifier for this evaluation"
    )
    decision: Literal["APPROVE", "REJECT", "REVIEW"] = Field(
        ...,
        description="Final decision: APPROVE, REJECT, or REVIEW"
    )
    score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized score between 0.0 and 1.0"
    )
    reasons: List[str] = Field(
        ...,
        description="Human-readable explanations for the decision"
    )
    rules_triggered: List[str] = Field(
        ...,
        description="List of rule IDs that were triggered during evaluation"
    )
    timestamp: datetime = Field(
        ...,
        description="ISO 8601 timestamp when evaluation was performed"
    )
    input_attributes: EvaluationRequest = Field(
        ...,
        description="Original input attributes used for evaluation"
    )
    input_hash: str = Field(
        ...,
        min_length=64,
        max_length=64,
        description="SHA-256 hash of input attributes (for deduplication)"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "evaluation_id": "550e8400-e29b-41d4-a716-446655440000",
                    "decision": "APPROVE",
                    "score": 0.75,
                    "reasons": [
                        "Account is mature (90+ days)",
                        "High monthly transaction volume",
                        "User from trusted country"
                    ],
                    "rules_triggered": [
                        "account_maturity",
                        "high_volume",
                        "trusted_country"
                    ],
                    "timestamp": "2024-01-15T10:30:00Z",
                    "input_attributes": {
                        "user_id": "user_001",
                        "age": 25,
                        "country": "US",
                        "account_age_days": 365,
                        "monthly_volume": 50000.0,
                        "kyc_verified": True
                    },
                    "input_hash": "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a7b8c9d0e1f2"
                }
            ]
        }
    }


class ErrorDetail(BaseModel):
    """
    Model for individual field validation errors.
    
    Attributes:
        field: Name of the field that failed validation
        error: Description of the validation error
    """
    field: str = Field(
        ...,
        description="Name of the field that failed validation"
    )
    error: str = Field(
        ...,
        description="Description of the validation error"
    )


class ErrorResponse(BaseModel):
    """
    Standard error response model for all API errors.
    
    Provides consistent error formatting across all endpoints.
    
    Attributes:
        error: Error code (e.g., "validation_error", "not_found")
        message: Human-readable error message
        details: Optional list of field-specific error details
        timestamp: ISO 8601 timestamp when error occurred
        correlation_id: Optional correlation ID for request tracing
    
    Validates: Requirements 8.7, 12.5
    """
    error: str = Field(
        ...,
        description="Error code (e.g., 'validation_error', 'not_found', 'internal_error')"
    )
    message: str = Field(
        ...,
        description="Human-readable error message"
    )
    details: List[ErrorDetail] = Field(
        default_factory=list,
        description="List of field-specific error details"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="ISO 8601 timestamp when error occurred"
    )
    correlation_id: str = Field(
        default="",
        description="Correlation ID for request tracing"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "error": "validation_error",
                    "message": "Request validation failed",
                    "details": [
                        {
                            "field": "age",
                            "error": "Input should be less than or equal to 150"
                        },
                        {
                            "field": "country",
                            "error": "Invalid country code: 'XX'. Must be a valid ISO 3166-1 alpha-2 code"
                        }
                    ],
                    "timestamp": "2024-01-15T10:30:00Z",
                    "correlation_id": "550e8400-e29b-41d4-a716-446655440000"
                },
                {
                    "error": "not_found",
                    "message": "Evaluation not found",
                    "details": [],
                    "timestamp": "2024-01-15T10:31:00Z",
                    "correlation_id": "550e8400-e29b-41d4-a716-446655440001"
                }
            ]
        }
    }
