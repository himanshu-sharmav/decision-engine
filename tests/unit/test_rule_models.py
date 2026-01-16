"""
Unit tests for rule configuration Pydantic models.

Tests validation logic for Rule, DecisionThresholds, and RuleConfiguration models.
"""

import pytest
from pydantic import ValidationError

from decision_engine.rule_models import Rule, DecisionThresholds, RuleConfiguration


class TestRuleModel:
    """Tests for the Rule Pydantic model."""

    def test_valid_rule_creation(self):
        """Test creating a valid rule with all required fields."""
        rule = Rule(
            rule_id="test_rule",
            description="Test rule description",
            condition="age >= 18",
            weight=0.5,
            hard_reject=False,
            enabled=True
        )
        
        assert rule.rule_id == "test_rule"
        assert rule.description == "Test rule description"
        assert rule.condition == "age >= 18"
        assert rule.weight == 0.5
        assert rule.hard_reject is False
        assert rule.enabled is True

    def test_rule_with_defaults(self):
        """Test that hard_reject and enabled have correct default values."""
        rule = Rule(
            rule_id="test_rule",
            description="Test rule",
            condition="age >= 18",
            weight=0.5
        )
        
        assert rule.hard_reject is False
        assert rule.enabled is True

    def test_rule_id_pattern_validation(self):
        """Test that rule_id must follow snake_case pattern."""
        # Valid patterns
        valid_ids = ["test_rule", "rule_123", "a", "_private", "long_rule_name_123"]
        for rule_id in valid_ids:
            rule = Rule(
                rule_id=rule_id,
                description="Test",
                condition="age >= 18",
                weight=0.5
            )
            assert rule.rule_id == rule_id

        # Invalid patterns
        invalid_ids = ["TestRule", "test-rule", "123rule", "test rule", "test.rule", ""]
        for rule_id in invalid_ids:
            with pytest.raises(ValidationError) as exc_info:
                Rule(
                    rule_id=rule_id,
                    description="Test",
                    condition="age >= 18",
                    weight=0.5
                )
            assert "rule_id" in str(exc_info.value).lower()

    def test_description_min_length(self):
        """Test that description must be non-empty."""
        with pytest.raises(ValidationError) as exc_info:
            Rule(
                rule_id="test_rule",
                description="",
                condition="age >= 18",
                weight=0.5
            )
        assert "description" in str(exc_info.value).lower()

    def test_condition_min_length(self):
        """Test that condition must be non-empty."""
        with pytest.raises(ValidationError) as exc_info:
            Rule(
                rule_id="test_rule",
                description="Test rule",
                condition="",
                weight=0.5
            )
        assert "condition" in str(exc_info.value).lower()

    def test_weight_range_validation(self):
        """Test that weight must be in range [0, 1]."""
        # Valid weights
        valid_weights = [0.0, 0.5, 1.0, 0.001, 0.999]
        for weight in valid_weights:
            rule = Rule(
                rule_id="test_rule",
                description="Test",
                condition="age >= 18",
                weight=weight
            )
            assert rule.weight == weight

        # Invalid weights
        invalid_weights = [-0.1, -1.0, 1.1, 2.0, 100.0]
        for weight in invalid_weights:
            with pytest.raises(ValidationError) as exc_info:
                Rule(
                    rule_id="test_rule",
                    description="Test",
                    condition="age >= 18",
                    weight=weight
                )
            assert "weight" in str(exc_info.value).lower()

    def test_hard_reject_boolean(self):
        """Test that hard_reject accepts boolean values."""
        rule_true = Rule(
            rule_id="test_rule",
            description="Test",
            condition="age >= 18",
            weight=0.0,
            hard_reject=True
        )
        assert rule_true.hard_reject is True

        rule_false = Rule(
            rule_id="test_rule",
            description="Test",
            condition="age >= 18",
            weight=0.0,
            hard_reject=False
        )
        assert rule_false.hard_reject is False

    def test_enabled_boolean(self):
        """Test that enabled accepts boolean values."""
        rule_enabled = Rule(
            rule_id="test_rule",
            description="Test",
            condition="age >= 18",
            weight=0.5,
            enabled=True
        )
        assert rule_enabled.enabled is True

        rule_disabled = Rule(
            rule_id="test_rule",
            description="Test",
            condition="age >= 18",
            weight=0.5,
            enabled=False
        )
        assert rule_disabled.enabled is False

    def test_missing_required_fields(self):
        """Test that missing required fields raise validation errors."""
        # Missing rule_id
        with pytest.raises(ValidationError) as exc_info:
            Rule(
                description="Test",
                condition="age >= 18",
                weight=0.5
            )
        assert "rule_id" in str(exc_info.value).lower()

        # Missing description
        with pytest.raises(ValidationError) as exc_info:
            Rule(
                rule_id="test_rule",
                condition="age >= 18",
                weight=0.5
            )
        assert "description" in str(exc_info.value).lower()

        # Missing condition
        with pytest.raises(ValidationError) as exc_info:
            Rule(
                rule_id="test_rule",
                description="Test",
                weight=0.5
            )
        assert "condition" in str(exc_info.value).lower()

        # Missing weight
        with pytest.raises(ValidationError) as exc_info:
            Rule(
                rule_id="test_rule",
                description="Test",
                condition="age >= 18"
            )
        assert "weight" in str(exc_info.value).lower()


class TestDecisionThresholdsModel:
    """Tests for the DecisionThresholds Pydantic model."""

    def test_valid_thresholds_creation(self):
        """Test creating valid decision thresholds."""
        thresholds = DecisionThresholds(
            approve_threshold=0.7,
            reject_threshold=0.3,
            default_score=0.5
        )
        
        assert thresholds.approve_threshold == 0.7
        assert thresholds.reject_threshold == 0.3
        assert thresholds.default_score == 0.5

    def test_default_values(self):
        """Test that thresholds have correct default values."""
        thresholds = DecisionThresholds()
        
        assert thresholds.approve_threshold == 0.7
        assert thresholds.reject_threshold == 0.3
        assert thresholds.default_score == 0.5

    def test_threshold_range_validation(self):
        """Test that all thresholds must be in range [0, 1]."""
        # Valid values
        valid_values = [0.0, 0.5, 1.0]
        for value in valid_values:
            thresholds = DecisionThresholds(
                approve_threshold=value,
                reject_threshold=value,
                default_score=value
            )
            assert thresholds.approve_threshold == value

        # Invalid values
        invalid_values = [-0.1, 1.1, 2.0]
        for value in invalid_values:
            with pytest.raises(ValidationError):
                DecisionThresholds(approve_threshold=value)
            
            with pytest.raises(ValidationError):
                DecisionThresholds(reject_threshold=value)
            
            with pytest.raises(ValidationError):
                DecisionThresholds(default_score=value)

    def test_threshold_order_validation(self):
        """Test that reject_threshold must be <= approve_threshold."""
        # Valid: reject < approve
        thresholds = DecisionThresholds(
            approve_threshold=0.7,
            reject_threshold=0.3
        )
        assert thresholds.approve_threshold == 0.7
        assert thresholds.reject_threshold == 0.3

        # Valid: reject == approve (edge case)
        thresholds = DecisionThresholds(
            approve_threshold=0.5,
            reject_threshold=0.5
        )
        assert thresholds.approve_threshold == 0.5
        assert thresholds.reject_threshold == 0.5

        # Invalid: reject > approve
        with pytest.raises(ValidationError) as exc_info:
            DecisionThresholds(
                approve_threshold=0.3,
                reject_threshold=0.7
            )
        assert "reject_threshold" in str(exc_info.value).lower()
        assert "approve_threshold" in str(exc_info.value).lower()

    def test_boundary_values(self):
        """Test boundary values for thresholds."""
        # Minimum values
        thresholds = DecisionThresholds(
            approve_threshold=0.0,
            reject_threshold=0.0,
            default_score=0.0
        )
        assert thresholds.approve_threshold == 0.0

        # Maximum values
        thresholds = DecisionThresholds(
            approve_threshold=1.0,
            reject_threshold=1.0,
            default_score=1.0
        )
        assert thresholds.approve_threshold == 1.0


class TestRuleConfigurationModel:
    """Tests for the RuleConfiguration Pydantic model."""

    def test_valid_configuration_creation(self):
        """Test creating a valid rule configuration."""
        config = RuleConfiguration(
            version="1.0",
            rules=[
                Rule(
                    rule_id="rule_1",
                    description="First rule",
                    condition="age >= 18",
                    weight=0.5
                ),
                Rule(
                    rule_id="rule_2",
                    description="Second rule",
                    condition="country == 'US'",
                    weight=0.3
                )
            ],
            decision_thresholds=DecisionThresholds(
                approve_threshold=0.7,
                reject_threshold=0.3,
                default_score=0.5
            )
        )
        
        assert config.version == "1.0"
        assert len(config.rules) == 2
        assert config.rules[0].rule_id == "rule_1"
        assert config.rules[1].rule_id == "rule_2"
        assert config.decision_thresholds.approve_threshold == 0.7

    def test_default_decision_thresholds(self):
        """Test that decision_thresholds uses default values if not provided."""
        config = RuleConfiguration(
            version="1.0",
            rules=[
                Rule(
                    rule_id="rule_1",
                    description="Test rule",
                    condition="age >= 18",
                    weight=0.5
                )
            ]
        )
        
        assert config.decision_thresholds.approve_threshold == 0.7
        assert config.decision_thresholds.reject_threshold == 0.3
        assert config.decision_thresholds.default_score == 0.5

    def test_version_required(self):
        """Test that version is required."""
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(
                rules=[
                    Rule(
                        rule_id="rule_1",
                        description="Test",
                        condition="age >= 18",
                        weight=0.5
                    )
                ]
            )
        assert "version" in str(exc_info.value).lower()

    def test_version_non_empty(self):
        """Test that version must be non-empty."""
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(
                version="",
                rules=[
                    Rule(
                        rule_id="rule_1",
                        description="Test",
                        condition="age >= 18",
                        weight=0.5
                    )
                ]
            )
        assert "version" in str(exc_info.value).lower()

    def test_rules_required(self):
        """Test that rules list is required."""
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(version="1.0")
        assert "rules" in str(exc_info.value).lower()

    def test_rules_non_empty(self):
        """Test that rules list must contain at least one rule."""
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(
                version="1.0",
                rules=[]
            )
        assert "rules" in str(exc_info.value).lower()

    def test_unique_rule_ids_validation(self):
        """Test that rule_ids must be unique within configuration."""
        # Valid: unique rule_ids
        config = RuleConfiguration(
            version="1.0",
            rules=[
                Rule(
                    rule_id="rule_1",
                    description="First rule",
                    condition="age >= 18",
                    weight=0.5
                ),
                Rule(
                    rule_id="rule_2",
                    description="Second rule",
                    condition="country == 'US'",
                    weight=0.3
                )
            ]
        )
        assert len(config.rules) == 2

        # Invalid: duplicate rule_ids
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(
                version="1.0",
                rules=[
                    Rule(
                        rule_id="duplicate_rule",
                        description="First rule",
                        condition="age >= 18",
                        weight=0.5
                    ),
                    Rule(
                        rule_id="duplicate_rule",
                        description="Second rule",
                        condition="country == 'US'",
                        weight=0.3
                    )
                ]
            )
        error_msg = str(exc_info.value).lower()
        assert "unique" in error_msg or "duplicate" in error_msg
        assert "duplicate_rule" in str(exc_info.value)

    def test_multiple_duplicate_rule_ids(self):
        """Test error message when multiple rule_ids are duplicated."""
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(
                version="1.0",
                rules=[
                    Rule(rule_id="dup1", description="A", condition="age >= 18", weight=0.5),
                    Rule(rule_id="dup1", description="B", condition="age >= 21", weight=0.3),
                    Rule(rule_id="dup2", description="C", condition="country == 'US'", weight=0.2),
                    Rule(rule_id="dup2", description="D", condition="country == 'GB'", weight=0.1),
                ]
            )
        error_msg = str(exc_info.value)
        assert "dup1" in error_msg
        assert "dup2" in error_msg

    def test_rule_condition_validation(self):
        """Test that rule conditions must be non-empty strings."""
        # Valid: non-empty condition
        config = RuleConfiguration(
            version="1.0",
            rules=[
                Rule(
                    rule_id="rule_1",
                    description="Test rule",
                    condition="age >= 18",
                    weight=0.5
                )
            ]
        )
        assert config.rules[0].condition == "age >= 18"

        # Invalid: whitespace-only condition
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(
                version="1.0",
                rules=[
                    Rule(
                        rule_id="rule_1",
                        description="Test rule",
                        condition="   ",
                        weight=0.5
                    )
                ]
            )
        error_msg = str(exc_info.value).lower()
        assert "condition" in error_msg or "empty" in error_msg

    def test_complex_configuration(self):
        """Test a complex configuration with multiple rules and custom thresholds."""
        config = RuleConfiguration(
            version="2.1.0",
            rules=[
                Rule(
                    rule_id="kyc_required",
                    description="KYC verification is required",
                    condition="kyc_verified == False",
                    weight=0.0,
                    hard_reject=True,
                    enabled=True
                ),
                Rule(
                    rule_id="age_minimum",
                    description="User must be at least 18 years old",
                    condition="age < 18",
                    weight=0.0,
                    hard_reject=True,
                    enabled=True
                ),
                Rule(
                    rule_id="account_maturity",
                    description="Account is mature (90+ days)",
                    condition="account_age_days >= 90",
                    weight=0.3,
                    hard_reject=False,
                    enabled=True
                ),
                Rule(
                    rule_id="high_volume",
                    description="High monthly transaction volume",
                    condition="monthly_volume >= 10000",
                    weight=0.2,
                    hard_reject=False,
                    enabled=True
                ),
                Rule(
                    rule_id="disabled_rule",
                    description="This rule is disabled",
                    condition="always_false == True",
                    weight=0.1,
                    hard_reject=False,
                    enabled=False
                )
            ],
            decision_thresholds=DecisionThresholds(
                approve_threshold=0.8,
                reject_threshold=0.2,
                default_score=0.4
            )
        )
        
        assert config.version == "2.1.0"
        assert len(config.rules) == 5
        assert config.decision_thresholds.approve_threshold == 0.8
        assert config.decision_thresholds.reject_threshold == 0.2
        assert config.decision_thresholds.default_score == 0.4
        
        # Verify hard_reject rules
        hard_reject_rules = [r for r in config.rules if r.hard_reject]
        assert len(hard_reject_rules) == 2
        assert hard_reject_rules[0].rule_id == "kyc_required"
        assert hard_reject_rules[1].rule_id == "age_minimum"
        
        # Verify disabled rule
        disabled_rules = [r for r in config.rules if not r.enabled]
        assert len(disabled_rules) == 1
        assert disabled_rules[0].rule_id == "disabled_rule"

    def test_json_serialization(self):
        """Test that configuration can be serialized to JSON."""
        config = RuleConfiguration(
            version="1.0",
            rules=[
                Rule(
                    rule_id="test_rule",
                    description="Test rule",
                    condition="age >= 18",
                    weight=0.5
                )
            ]
        )
        
        json_data = config.model_dump()
        assert json_data["version"] == "1.0"
        assert len(json_data["rules"]) == 1
        assert json_data["rules"][0]["rule_id"] == "test_rule"
        assert "decision_thresholds" in json_data

    def test_json_deserialization(self):
        """Test that configuration can be deserialized from JSON."""
        json_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "test_rule",
                    "description": "Test rule",
                    "condition": "age >= 18",
                    "weight": 0.5,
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
        
        config = RuleConfiguration(**json_data)
        assert config.version == "1.0"
        assert len(config.rules) == 1
        assert config.rules[0].rule_id == "test_rule"
        assert config.decision_thresholds.approve_threshold == 0.7
