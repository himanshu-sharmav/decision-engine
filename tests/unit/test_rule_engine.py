"""
Unit tests for the RuleEngine class.

Tests rule evaluation, triggered rule tracking, hard reject detection,
and reason generation.
"""

import pytest
from decision_engine import (
    RuleEngine,
    RuleConfiguration,
    Rule,
    DecisionThresholds,
    EvaluationError
)


@pytest.fixture
def sample_rules():
    """Create a sample rule configuration for testing."""
    return RuleConfiguration(
        version="1.0",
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
                rule_id="trusted_country",
                description="User from trusted country",
                condition="country in ['US', 'GB', 'CA', 'AU', 'DE', 'FR']",
                weight=0.15,
                hard_reject=False,
                enabled=True
            ),
        ],
        decision_thresholds=DecisionThresholds(
            approve_threshold=0.7,
            reject_threshold=0.3,
            default_score=0.5
        )
    )


@pytest.fixture
def rule_engine(sample_rules):
    """Create a RuleEngine instance with sample rules."""
    return RuleEngine(sample_rules)


class TestRuleEngineInitialization:
    """Tests for RuleEngine initialization."""
    
    def test_initialization_with_valid_config(self, sample_rules):
        """Test that RuleEngine initializes correctly with valid configuration."""
        engine = RuleEngine(sample_rules)
        
        assert engine.config == sample_rules
        assert len(engine.rules) == 5  # All rules are enabled
        assert engine.evaluator is not None
    
    def test_rules_sorted_by_id(self, sample_rules):
        """Test that rules are sorted by rule_id for deterministic evaluation."""
        engine = RuleEngine(sample_rules)
        
        rule_ids = [rule.rule_id for rule in engine.rules]
        assert rule_ids == sorted(rule_ids)
    
    def test_disabled_rules_excluded(self):
        """Test that disabled rules are excluded from evaluation."""
        config = RuleConfiguration(
            version="1.0",
            rules=[
                Rule(
                    rule_id="enabled_rule",
                    description="This rule is enabled",
                    condition="age >= 18",
                    weight=0.5,
                    enabled=True
                ),
                Rule(
                    rule_id="disabled_rule",
                    description="This rule is disabled",
                    condition="age < 18",
                    weight=0.5,
                    enabled=False
                ),
            ],
            decision_thresholds=DecisionThresholds()
        )
        
        engine = RuleEngine(config)
        assert len(engine.rules) == 1
        assert engine.rules[0].rule_id == "enabled_rule"


class TestRuleEvaluation:
    """Tests for rule evaluation logic."""
    
    def test_evaluate_with_no_rules_triggered(self, rule_engine):
        """Test evaluation when no rules are triggered."""
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 30,
            "monthly_volume": 1000.0,
            "kyc_verified": True
        }
        
        result = rule_engine.evaluate(attributes)
        
        assert len(result.triggered_rules) == 1  # Only trusted_country
        assert result.hard_reject_triggered is False
        assert "User from trusted country" in result.reasons
    
    def test_evaluate_with_multiple_rules_triggered(self, rule_engine):
        """Test evaluation when multiple rules are triggered."""
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        result = rule_engine.evaluate(attributes)
        
        # Should trigger: account_maturity, high_volume, trusted_country
        assert len(result.triggered_rules) == 3
        assert result.hard_reject_triggered is False
        assert "Account is mature (90+ days)" in result.reasons
        assert "High monthly transaction volume" in result.reasons
        assert "User from trusted country" in result.reasons
    
    def test_evaluate_with_hard_reject_triggered(self, rule_engine):
        """Test evaluation when a hard reject rule is triggered."""
        attributes = {
            "user_id": "user_002",
            "age": 17,  # Triggers age_minimum hard reject
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        result = rule_engine.evaluate(attributes)
        
        assert result.hard_reject_triggered is True
        assert "Hard rejection rule triggered" in result.reasons
        assert "User must be at least 18 years old" in result.reasons
    
    def test_evaluate_with_kyc_hard_reject(self, rule_engine):
        """Test evaluation when KYC hard reject rule is triggered."""
        attributes = {
            "user_id": "user_003",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": False  # Triggers kyc_required hard reject
        }
        
        result = rule_engine.evaluate(attributes)
        
        assert result.hard_reject_triggered is True
        assert "Hard rejection rule triggered" in result.reasons
        assert "KYC verification is required" in result.reasons
    
    def test_evaluate_with_no_matching_rules(self):
        """Test evaluation when no rules match."""
        config = RuleConfiguration(
            version="1.0",
            rules=[
                Rule(
                    rule_id="impossible_rule",
                    description="This rule never matches",
                    condition="age > 200",
                    weight=0.5,
                    enabled=True
                ),
            ],
            decision_thresholds=DecisionThresholds()
        )
        
        engine = RuleEngine(config)
        attributes = {"age": 25}
        
        result = engine.evaluate(attributes)
        
        assert len(result.triggered_rules) == 0
        assert result.hard_reject_triggered is False
        assert "No rules matched, default decision applied" in result.reasons


class TestRuleEvaluationErrors:
    """Tests for error handling during rule evaluation."""
    
    def test_evaluate_with_missing_attribute(self, rule_engine):
        """Test that evaluation fails gracefully when required attribute is missing."""
        attributes = {
            "user_id": "user_001",
            "age": 25,
            # Missing: country, account_age_days, monthly_volume, kyc_verified
        }
        
        with pytest.raises(EvaluationError) as exc_info:
            rule_engine.evaluate(attributes)
        
        assert "Failed to evaluate rule" in str(exc_info.value)
    
    def test_evaluate_with_invalid_attributes_type(self, rule_engine):
        """Test that evaluation fails when attributes is not a dictionary."""
        with pytest.raises(EvaluationError) as exc_info:
            rule_engine.evaluate("not a dict")
        
        assert "Attributes must be a dictionary" in str(exc_info.value)
    
    def test_evaluate_with_wrong_attribute_type(self, rule_engine):
        """Test evaluation with wrong attribute type."""
        attributes = {
            "user_id": "user_001",
            "age": "twenty-five",  # Should be int
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        # The comparison should fail due to type mismatch
        with pytest.raises(EvaluationError):
            rule_engine.evaluate(attributes)


class TestRuleEngineHelperMethods:
    """Tests for helper methods."""
    
    def test_get_rule_by_id_existing(self, rule_engine):
        """Test getting a rule by ID when it exists."""
        rule = rule_engine.get_rule_by_id("account_maturity")
        
        assert rule is not None
        assert rule.rule_id == "account_maturity"
        assert rule.description == "Account is mature (90+ days)"
    
    def test_get_rule_by_id_nonexistent(self, rule_engine):
        """Test getting a rule by ID when it doesn't exist."""
        rule = rule_engine.get_rule_by_id("nonexistent_rule")
        
        assert rule is None
    
    def test_get_enabled_rules_count(self, rule_engine):
        """Test getting the count of enabled rules."""
        count = rule_engine.get_enabled_rules_count()
        
        assert count == 5
    
    def test_get_rule_version(self, rule_engine):
        """Test getting the rule configuration version."""
        version = rule_engine.get_rule_version()
        
        assert version == "1.0"


class TestDeterministicEvaluation:
    """Tests for deterministic evaluation behavior."""
    
    def test_same_input_produces_same_output(self, rule_engine):
        """Test that evaluating the same input multiple times produces identical results."""
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        # Evaluate multiple times
        result1 = rule_engine.evaluate(attributes)
        result2 = rule_engine.evaluate(attributes)
        result3 = rule_engine.evaluate(attributes)
        
        # All results should be identical
        assert result1.rules_triggered_ids == result2.rules_triggered_ids
        assert result2.rules_triggered_ids == result3.rules_triggered_ids
        assert result1.hard_reject_triggered == result2.hard_reject_triggered
        assert result2.hard_reject_triggered == result3.hard_reject_triggered
        assert result1.reasons == result2.reasons
        assert result2.reasons == result3.reasons
    
    def test_rule_evaluation_order_is_deterministic(self, rule_engine):
        """Test that rules are always evaluated in the same order."""
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        # Evaluate multiple times and check order
        results = [rule_engine.evaluate(attributes) for _ in range(5)]
        
        # All results should have rules in the same order
        first_order = results[0].rules_triggered_ids
        for result in results[1:]:
            assert result.rules_triggered_ids == first_order


class TestEvaluationResult:
    """Tests for EvaluationResult structure."""
    
    def test_evaluation_result_contains_all_fields(self, rule_engine):
        """Test that EvaluationResult contains all required fields."""
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        result = rule_engine.evaluate(attributes)
        
        assert hasattr(result, 'triggered_rules')
        assert hasattr(result, 'hard_reject_triggered')
        assert hasattr(result, 'reasons')
        assert hasattr(result, 'rules_triggered_ids')
        
        assert isinstance(result.triggered_rules, list)
        assert isinstance(result.hard_reject_triggered, bool)
        assert isinstance(result.reasons, list)
        assert isinstance(result.rules_triggered_ids, list)
    
    def test_rules_triggered_ids_matches_triggered_rules(self, rule_engine):
        """Test that rules_triggered_ids matches the IDs of triggered_rules."""
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        result = rule_engine.evaluate(attributes)
        
        expected_ids = [rule.rule_id for rule in result.triggered_rules]
        assert result.rules_triggered_ids == expected_ids
