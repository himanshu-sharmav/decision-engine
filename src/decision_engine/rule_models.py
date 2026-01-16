"""
Pydantic models for rule configuration.

This module defines the data models for configuring business rules,
decision thresholds, and rule validation logic.
"""

from pydantic import BaseModel, Field, field_validator
from typing import List


class Rule(BaseModel):
    """
    Represents a single business rule for decision evaluation.
    
    Attributes:
        rule_id: Unique identifier for the rule (snake_case format)
        description: Human-readable description of what the rule checks
        condition: Boolean expression to evaluate (e.g., "age >= 18")
        weight: Contribution to final score, must be in range [0, 1]
        hard_reject: If True, triggers immediate REJECT decision
        enabled: If False, rule is skipped during evaluation
    """
    rule_id: str = Field(
        ...,
        pattern=r'^[a-z_][a-z0-9_]*$',
        description="Unique rule identifier in snake_case format"
    )
    description: str = Field(
        ...,
        min_length=1,
        description="Human-readable description of the rule"
    )
    condition: str = Field(
        ...,
        min_length=1,
        description="Boolean expression to evaluate against user attributes"
    )
    weight: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Weight contribution to final score, range [0, 1]"
    )
    hard_reject: bool = Field(
        default=False,
        description="If True, triggers immediate REJECT decision when rule matches"
    )
    enabled: bool = Field(
        default=True,
        description="If False, rule is skipped during evaluation"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "rule_id": "kyc_required",
                    "description": "KYC verification is required",
                    "condition": "kyc_verified == False",
                    "weight": 0.0,
                    "hard_reject": True,
                    "enabled": True
                }
            ]
        }
    }


class DecisionThresholds(BaseModel):
    """
    Thresholds for mapping scores to decisions.
    
    Attributes:
        approve_threshold: Score >= this value results in APPROVE decision
        reject_threshold: Score <= this value results in REJECT decision
        default_score: Score to use when no rules are triggered
    
    Decision Logic:
        - score >= approve_threshold: APPROVE
        - score <= reject_threshold: REJECT
        - otherwise: REVIEW
    """
    approve_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Minimum score for APPROVE decision"
    )
    reject_threshold: float = Field(
        default=0.3,
        ge=0.0,
        le=1.0,
        description="Maximum score for REJECT decision"
    )
    default_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Score when no rules are triggered"
    )

    @field_validator('reject_threshold')
    @classmethod
    def validate_threshold_order(cls, v: float, info) -> float:
        """
        Validate that reject_threshold <= approve_threshold.
        
        This ensures there's a valid REVIEW range between thresholds.
        """
        # Get approve_threshold from the data being validated
        if 'approve_threshold' in info.data:
            approve_threshold = info.data['approve_threshold']
            if v > approve_threshold:
                raise ValueError(
                    f"reject_threshold ({v}) must be <= approve_threshold ({approve_threshold})"
                )
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "approve_threshold": 0.7,
                    "reject_threshold": 0.3,
                    "default_score": 0.5
                }
            ]
        }
    }


class RuleConfiguration(BaseModel):
    """
    Complete rule configuration including rules and decision thresholds.
    
    Attributes:
        version: Configuration version identifier (e.g., "1.0", "2.1")
        rules: List of business rules to evaluate
        decision_thresholds: Thresholds for mapping scores to decisions
    """
    version: str = Field(
        ...,
        min_length=1,
        description="Configuration version identifier"
    )
    rules: List[Rule] = Field(
        ...,
        min_length=1,
        description="List of business rules to evaluate"
    )
    decision_thresholds: DecisionThresholds = Field(
        default_factory=DecisionThresholds,
        description="Thresholds for decision mapping"
    )

    @field_validator('rules')
    @classmethod
    def validate_unique_rule_ids(cls, v: List[Rule]) -> List[Rule]:
        """
        Validate that all rule_ids are unique within the configuration.
        
        Raises:
            ValueError: If duplicate rule_ids are found
        """
        rule_ids = [rule.rule_id for rule in v]
        unique_ids = set(rule_ids)
        
        if len(rule_ids) != len(unique_ids):
            # Find duplicates for error message
            seen = set()
            duplicates = set()
            for rule_id in rule_ids:
                if rule_id in seen:
                    duplicates.add(rule_id)
                seen.add(rule_id)
            
            raise ValueError(
                f"Rule IDs must be unique. Found duplicates: {sorted(duplicates)}"
            )
        
        return v

    @field_validator('rules')
    @classmethod
    def validate_rule_conditions(cls, v: List[Rule]) -> List[Rule]:
        """
        Validate that all rule conditions are non-empty strings.
        
        This is a basic syntax check. Full validation of expression safety
        is performed by the SafeExpressionEvaluator at runtime.
        
        Raises:
            ValueError: If any rule has an empty or whitespace-only condition
        """
        for rule in v:
            if not rule.condition.strip():
                raise ValueError(
                    f"Rule '{rule.rule_id}' has empty condition"
                )
        
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "version": "1.0",
                    "rules": [
                        {
                            "rule_id": "kyc_required",
                            "description": "KYC verification is required",
                            "condition": "kyc_verified == False",
                            "weight": 0.0,
                            "hard_reject": True,
                            "enabled": True
                        },
                        {
                            "rule_id": "account_maturity",
                            "description": "Account is mature (90+ days)",
                            "condition": "account_age_days >= 90",
                            "weight": 0.3,
                            "hard_reject": False,
                            "enabled": True
                        }
                    ],
                    "decision_thresholds": {
                        "approve_threshold": 0.7,
                        "reject_threshold": 0.3,
                        "default_score": 0.5
                    }
                }
            ]
        }
    }
