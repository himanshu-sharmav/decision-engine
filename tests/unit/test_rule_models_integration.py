"""
Integration tests for rule configuration models with JSON loading.

Tests that the Pydantic models can correctly load and validate
rule configurations from JSON data.
"""

import json
import pytest
from pydantic import ValidationError

from decision_engine.rule_models import RuleConfiguration


class TestRuleConfigurationJSONIntegration:
    """Tests for loading rule configurations from JSON."""

    def test_load_valid_json_configuration(self):
        """Test loading a valid rule configuration from JSON."""
        json_str = """
        {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "kyc_required",
                    "description": "KYC verification is required",
                    "condition": "kyc_verified == False",
                    "weight": 0.0,
                    "hard_reject": true,
                    "enabled": true
                },
                {
                    "rule_id": "age_minimum",
                    "description": "User must be at least 18 years old",
                    "condition": "age < 18",
                    "weight": 0.0,
                    "hard_reject": true,
                    "enabled": true
                },
                {
                    "rule_id": "account_maturity",
                    "description": "Account is mature (90+ days)",
                    "condition": "account_age_days >= 90",
                    "weight": 0.3,
                    "hard_reject": false,
                    "enabled": true
                },
                {
                    "rule_id": "high_volume",
                    "description": "High monthly transaction volume",
                    "condition": "monthly_volume >= 10000",
                    "weight": 0.2,
                    "hard_reject": false,
                    "enabled": true
                },
                {
                    "rule_id": "trusted_country",
                    "description": "User from trusted country",
                    "condition": "country in ['US', 'GB', 'CA', 'AU', 'DE', 'FR']",
                    "weight": 0.15,
                    "hard_reject": false,
                    "enabled": true
                },
                {
                    "rule_id": "established_user",
                    "description": "Established user with good history",
                    "condition": "account_age_days >= 365 and kyc_verified == True",
                    "weight": 0.25,
                    "hard_reject": false,
                    "enabled": true
                }
            ],
            "decision_thresholds": {
                "approve_threshold": 0.7,
                "reject_threshold": 0.3,
                "default_score": 0.5
            }
        }
        """
        
        json_data = json.loads(json_str)
        config = RuleConfiguration(**json_data)
        
        assert config.version == "1.0"
        assert len(config.rules) == 6
        assert config.decision_thresholds.approve_threshold == 0.7
        
        # Verify hard reject rules
        hard_reject_rules = [r for r in config.rules if r.hard_reject]
        assert len(hard_reject_rules) == 2
        assert set(r.rule_id for r in hard_reject_rules) == {"kyc_required", "age_minimum"}
        
        # Verify weighted rules
        weighted_rules = [r for r in config.rules if not r.hard_reject and r.weight > 0]
        assert len(weighted_rules) == 4
        
        # Verify total possible weight
        total_weight = sum(r.weight for r in weighted_rules)
        assert total_weight == pytest.approx(0.9)  # 0.3 + 0.2 + 0.15 + 0.25

    def test_load_json_with_duplicate_rule_ids(self):
        """Test that loading JSON with duplicate rule_ids raises validation error."""
        json_str = """
        {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "duplicate_rule",
                    "description": "First rule",
                    "condition": "age >= 18",
                    "weight": 0.5
                },
                {
                    "rule_id": "duplicate_rule",
                    "description": "Second rule",
                    "condition": "country == 'US'",
                    "weight": 0.3
                }
            ]
        }
        """
        
        json_data = json.loads(json_str)
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(**json_data)
        
        error_msg = str(exc_info.value)
        assert "duplicate_rule" in error_msg
        assert "unique" in error_msg.lower() or "duplicate" in error_msg.lower()

    def test_load_json_with_invalid_weight(self):
        """Test that loading JSON with invalid weight raises validation error."""
        json_str = """
        {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "invalid_weight_rule",
                    "description": "Rule with invalid weight",
                    "condition": "age >= 18",
                    "weight": 1.5
                }
            ]
        }
        """
        
        json_data = json.loads(json_str)
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(**json_data)
        
        error_msg = str(exc_info.value).lower()
        assert "weight" in error_msg

    def test_load_json_with_invalid_rule_id_pattern(self):
        """Test that loading JSON with invalid rule_id pattern raises validation error."""
        json_str = """
        {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "Invalid-Rule-ID",
                    "description": "Rule with invalid ID",
                    "condition": "age >= 18",
                    "weight": 0.5
                }
            ]
        }
        """
        
        json_data = json.loads(json_str)
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(**json_data)
        
        error_msg = str(exc_info.value).lower()
        assert "rule_id" in error_msg

    def test_load_json_with_invalid_thresholds(self):
        """Test that loading JSON with invalid thresholds raises validation error."""
        json_str = """
        {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "test_rule",
                    "description": "Test rule",
                    "condition": "age >= 18",
                    "weight": 0.5
                }
            ],
            "decision_thresholds": {
                "approve_threshold": 0.3,
                "reject_threshold": 0.7,
                "default_score": 0.5
            }
        }
        """
        
        json_data = json.loads(json_str)
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(**json_data)
        
        error_msg = str(exc_info.value).lower()
        assert "reject_threshold" in error_msg or "approve_threshold" in error_msg

    def test_load_json_with_missing_decision_thresholds(self):
        """Test that decision_thresholds can be omitted and defaults are used."""
        json_str = """
        {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "test_rule",
                    "description": "Test rule",
                    "condition": "age >= 18",
                    "weight": 0.5
                }
            ]
        }
        """
        
        json_data = json.loads(json_str)
        config = RuleConfiguration(**json_data)
        
        # Should use default values
        assert config.decision_thresholds.approve_threshold == 0.7
        assert config.decision_thresholds.reject_threshold == 0.3
        assert config.decision_thresholds.default_score == 0.5

    def test_load_json_with_empty_condition(self):
        """Test that loading JSON with empty condition raises validation error."""
        json_str = """
        {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "empty_condition",
                    "description": "Rule with empty condition",
                    "condition": "   ",
                    "weight": 0.5
                }
            ]
        }
        """
        
        json_data = json.loads(json_str)
        with pytest.raises(ValidationError) as exc_info:
            RuleConfiguration(**json_data)
        
        error_msg = str(exc_info.value).lower()
        assert "condition" in error_msg or "empty" in error_msg

    def test_roundtrip_json_serialization(self):
        """Test that configuration can be serialized and deserialized without loss."""
        original_config = RuleConfiguration(
            version="1.0",
            rules=[
                {
                    "rule_id": "test_rule",
                    "description": "Test rule",
                    "condition": "age >= 18",
                    "weight": 0.5,
                    "hard_reject": False,
                    "enabled": True
                }
            ],
            decision_thresholds={
                "approve_threshold": 0.8,
                "reject_threshold": 0.2,
                "default_score": 0.6
            }
        )
        
        # Serialize to JSON
        json_data = original_config.model_dump()
        json_str = json.dumps(json_data)
        
        # Deserialize back
        loaded_data = json.loads(json_str)
        loaded_config = RuleConfiguration(**loaded_data)
        
        # Verify equality
        assert loaded_config.version == original_config.version
        assert len(loaded_config.rules) == len(original_config.rules)
        assert loaded_config.rules[0].rule_id == original_config.rules[0].rule_id
        assert loaded_config.rules[0].weight == original_config.rules[0].weight
        assert loaded_config.decision_thresholds.approve_threshold == original_config.decision_thresholds.approve_threshold

    def test_load_minimal_valid_configuration(self):
        """Test loading a minimal valid configuration."""
        json_str = """
        {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "single_rule",
                    "description": "Single rule",
                    "condition": "age >= 18",
                    "weight": 0.5
                }
            ]
        }
        """
        
        json_data = json.loads(json_str)
        config = RuleConfiguration(**json_data)
        
        assert config.version == "1.0"
        assert len(config.rules) == 1
        assert config.rules[0].rule_id == "single_rule"
        assert config.rules[0].hard_reject is False  # default
        assert config.rules[0].enabled is True  # default
        assert config.decision_thresholds.approve_threshold == 0.7  # default

    def test_load_configuration_with_complex_conditions(self):
        """Test loading configuration with complex boolean expressions."""
        json_str = """
        {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "complex_and",
                    "description": "Complex AND condition",
                    "condition": "age >= 18 and kyc_verified == True and account_age_days >= 90",
                    "weight": 0.5
                },
                {
                    "rule_id": "complex_or",
                    "description": "Complex OR condition",
                    "condition": "country == 'US' or country == 'GB' or country == 'CA'",
                    "weight": 0.3
                },
                {
                    "rule_id": "complex_in",
                    "description": "Complex IN condition",
                    "condition": "country in ['US', 'GB', 'CA', 'AU']",
                    "weight": 0.2
                },
                {
                    "rule_id": "complex_comparison",
                    "description": "Complex comparison",
                    "condition": "monthly_volume >= 10000 and monthly_volume <= 100000",
                    "weight": 0.15
                }
            ]
        }
        """
        
        json_data = json.loads(json_str)
        config = RuleConfiguration(**json_data)
        
        assert len(config.rules) == 4
        assert all(len(rule.condition) > 0 for rule in config.rules)
        
        # Verify conditions are stored correctly
        assert "and" in config.rules[0].condition
        assert "or" in config.rules[1].condition
        assert "in" in config.rules[2].condition
        assert ">=" in config.rules[3].condition and "<=" in config.rules[3].condition
