"""
Integration tests for RuleLoader with real configuration files.

Tests the RuleLoader with actual rule configuration files to ensure
end-to-end functionality.
"""

import pytest
from pathlib import Path

from decision_engine.rule_loader import RuleLoader, RuleConfigurationError


class TestRuleLoaderIntegration:
    """Integration tests for RuleLoader with real configuration files."""
    
    def test_load_sample_rules_configuration(self):
        """Test loading the sample rules.json configuration file."""
        # Path to the sample configuration file
        config_path = Path("config/rules.json")
        
        # Skip test if file doesn't exist (e.g., in CI without config)
        if not config_path.exists():
            pytest.skip("Sample rules.json not found")
        
        # Load the configuration
        loader = RuleLoader()
        config = loader.load_from_file(config_path)
        
        # Verify basic structure
        assert config.version == "1.0"
        assert len(config.rules) > 0
        
        # Verify decision thresholds
        assert config.decision_thresholds.approve_threshold == 0.7
        assert config.decision_thresholds.reject_threshold == 0.3
        assert config.decision_thresholds.default_score == 0.5
        
        # Verify all rules have required fields
        for rule in config.rules:
            assert rule.rule_id
            assert rule.description
            assert rule.condition
            assert 0.0 <= rule.weight <= 1.0
            assert isinstance(rule.hard_reject, bool)
            assert isinstance(rule.enabled, bool)
        
        # Verify specific rules exist
        rule_ids = [rule.rule_id for rule in config.rules]
        assert "kyc_required" in rule_ids
        assert "age_minimum" in rule_ids
        assert "account_maturity" in rule_ids
        
        # Verify hard_reject rules
        hard_reject_rules = [rule for rule in config.rules if rule.hard_reject]
        assert len(hard_reject_rules) >= 2  # At least kyc_required and age_minimum
        
        # Verify all hard_reject rules have weight 0.0
        for rule in hard_reject_rules:
            assert rule.weight == 0.0
    
    def test_validate_all_rule_expressions(self):
        """Test that all rule expressions in the sample config are valid."""
        config_path = Path("config/rules.json")
        
        if not config_path.exists():
            pytest.skip("Sample rules.json not found")
        
        loader = RuleLoader()
        
        # This should not raise any exceptions
        config = loader.load_from_file(config_path)
        
        # Verify each rule individually
        for rule in config.rules:
            # This should not raise any exceptions
            assert loader.validate_rule(rule) is True
