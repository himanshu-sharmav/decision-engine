"""
Unit tests for RuleLoader class.

Tests cover:
- Loading valid rule configurations from files
- Loading valid rule configurations from dictionaries
- Rejection of invalid configurations (duplicate IDs, invalid weights, malformed conditions)
- Error handling for missing files, invalid JSON, and unsafe expressions
"""

import json
import pytest
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from decision_engine.rule_loader import RuleLoader, RuleConfigurationError
from decision_engine.rule_models import Rule, RuleConfiguration, DecisionThresholds


class TestRuleLoaderValidConfigurations:
    """Test loading valid rule configurations."""
    
    def test_load_valid_configuration_from_file(self, tmp_path):
        """Test loading a valid rule configuration from a JSON file."""
        # Create a valid configuration
        config_data = {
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
        
        # Write to temporary file
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        # Load configuration
        loader = RuleLoader()
        config = loader.load_from_file(config_file)
        
        # Verify configuration
        assert config.version == "1.0"
        assert len(config.rules) == 2
        assert config.rules[0].rule_id == "kyc_required"
        assert config.rules[1].rule_id == "account_maturity"
        assert config.decision_thresholds.approve_threshold == 0.7
    
    def test_load_valid_configuration_from_dict(self):
        """Test loading a valid rule configuration from a dictionary."""
        config_data = {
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
        
        loader = RuleLoader()
        config = loader.load_from_dict(config_data)
        
        assert config.version == "1.0"
        assert len(config.rules) == 1
        assert config.rules[0].rule_id == "test_rule"
    
    def test_load_configuration_with_complex_conditions(self, tmp_path):
        """Test loading configuration with complex boolean expressions."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "complex_rule",
                    "description": "Complex condition",
                    "condition": "age >= 18 and kyc_verified == True and account_age_days >= 90",
                    "weight": 0.5,
                    "hard_reject": False,
                    "enabled": True
                },
                {
                    "rule_id": "membership_rule",
                    "description": "Membership test",
                    "condition": "country in ['US', 'GB', 'CA']",
                    "weight": 0.3,
                    "hard_reject": False,
                    "enabled": True
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        config = loader.load_from_file(config_file)
        
        assert len(config.rules) == 2
        assert config.rules[0].rule_id == "complex_rule"
        assert config.rules[1].rule_id == "membership_rule"


class TestRuleLoaderInvalidConfigurations:
    """Test rejection of invalid rule configurations."""
    
    def test_load_from_nonexistent_file(self):
        """Test that loading from a non-existent file raises an error."""
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_file("nonexistent_file.json")
        
        assert "not found" in str(exc_info.value).lower()
    
    def test_load_from_directory(self, tmp_path):
        """Test that loading from a directory raises an error."""
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_file(tmp_path)
        
        assert "not a file" in str(exc_info.value).lower()
    
    def test_load_invalid_json(self, tmp_path):
        """Test that loading invalid JSON raises an error."""
        config_file = tmp_path / "invalid.json"
        with open(config_file, 'w') as f:
            f.write("{ invalid json }")
        
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_file(config_file)
        
        assert "invalid json" in str(exc_info.value).lower()
    
    def test_load_duplicate_rule_ids(self, tmp_path):
        """Test that duplicate rule IDs are rejected."""
        config_data = {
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
                    "condition": "age >= 21",
                    "weight": 0.3
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_file(config_file)
        
        assert "unique" in str(exc_info.value).lower()
    
    def test_load_invalid_weight(self, tmp_path):
        """Test that invalid weight values are rejected."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "invalid_weight",
                    "description": "Invalid weight",
                    "condition": "age >= 18",
                    "weight": 1.5  # Invalid: > 1.0
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_file(config_file)
        
        assert "weight" in str(exc_info.value).lower() or "less than or equal to 1" in str(exc_info.value).lower()
    
    def test_load_empty_condition(self, tmp_path):
        """Test that empty conditions are rejected."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "empty_condition",
                    "description": "Empty condition",
                    "condition": "",
                    "weight": 0.5
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError):
            loader.load_from_file(config_file)
    
    def test_load_from_non_dict(self):
        """Test that loading from non-dictionary raises an error."""
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_dict("not a dict")
        
        assert "dictionary" in str(exc_info.value).lower()


class TestRuleLoaderExpressionValidation:
    """Test validation of rule expressions for safety."""
    
    def test_reject_unsafe_import_statement(self, tmp_path):
        """Test that import statements are rejected."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "unsafe_import",
                    "description": "Unsafe import",
                    "condition": "import os",
                    "weight": 0.5
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_file(config_file)
        
        assert "import" in str(exc_info.value).lower()
    
    def test_reject_unsafe_attribute_access(self, tmp_path):
        """Test that attribute access is rejected."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "unsafe_attribute",
                    "description": "Unsafe attribute access",
                    "condition": "user.name == 'admin'",
                    "weight": 0.5
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_file(config_file)
        
        assert "attribute" in str(exc_info.value).lower()
    
    def test_reject_unsafe_function_call(self, tmp_path):
        """Test that function calls are rejected."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "unsafe_function",
                    "description": "Unsafe function call",
                    "condition": "eval('1 + 1') == 2",
                    "weight": 0.5
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_file(config_file)
        
        assert "function" in str(exc_info.value).lower()
    
    def test_reject_unsafe_subscript(self, tmp_path):
        """Test that subscript operations are rejected."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "unsafe_subscript",
                    "description": "Unsafe subscript",
                    "condition": "data[0] == 'value'",
                    "weight": 0.5
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.load_from_file(config_file)
        
        assert "subscript" in str(exc_info.value).lower()


class TestRuleLoaderSingleRuleValidation:
    """Test validation of individual rules."""
    
    def test_validate_valid_rule(self):
        """Test that a valid rule passes validation."""
        rule = Rule(
            rule_id="test_rule",
            description="Test rule",
            condition="age >= 18",
            weight=0.5
        )
        
        loader = RuleLoader()
        result = loader.validate_rule(rule)
        
        assert result is True
    
    def test_validate_invalid_rule(self):
        """Test that an invalid rule fails validation."""
        rule = Rule(
            rule_id="invalid_rule",
            description="Invalid rule",
            condition="import os",
            weight=0.5
        )
        
        loader = RuleLoader()
        
        with pytest.raises(RuleConfigurationError) as exc_info:
            loader.validate_rule(rule)
        
        assert "invalid_rule" in str(exc_info.value)


class TestRuleLoaderEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_load_configuration_with_disabled_rules(self, tmp_path):
        """Test loading configuration with disabled rules."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "enabled_rule",
                    "description": "Enabled rule",
                    "condition": "age >= 18",
                    "weight": 0.5,
                    "enabled": True
                },
                {
                    "rule_id": "disabled_rule",
                    "description": "Disabled rule",
                    "condition": "age >= 21",
                    "weight": 0.3,
                    "enabled": False
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        config = loader.load_from_file(config_file)
        
        assert len(config.rules) == 2
        assert config.rules[0].enabled is True
        assert config.rules[1].enabled is False
    
    def test_load_configuration_with_default_thresholds(self, tmp_path):
        """Test loading configuration without explicit thresholds (uses defaults)."""
        config_data = {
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
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        config = loader.load_from_file(config_file)
        
        # Should use default thresholds
        assert config.decision_thresholds.approve_threshold == 0.7
        assert config.decision_thresholds.reject_threshold == 0.3
        assert config.decision_thresholds.default_score == 0.5
    
    def test_load_configuration_with_zero_weight(self, tmp_path):
        """Test loading configuration with zero weight (valid for hard_reject rules)."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "zero_weight",
                    "description": "Zero weight rule",
                    "condition": "age < 18",
                    "weight": 0.0,
                    "hard_reject": True
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        config = loader.load_from_file(config_file)
        
        assert config.rules[0].weight == 0.0
        assert config.rules[0].hard_reject is True
    
    def test_load_configuration_with_max_weight(self, tmp_path):
        """Test loading configuration with maximum weight (1.0)."""
        config_data = {
            "version": "1.0",
            "rules": [
                {
                    "rule_id": "max_weight",
                    "description": "Maximum weight rule",
                    "condition": "kyc_verified == True",
                    "weight": 1.0
                }
            ]
        }
        
        config_file = tmp_path / "rules.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        loader = RuleLoader()
        config = loader.load_from_file(config_file)
        
        assert config.rules[0].weight == 1.0
