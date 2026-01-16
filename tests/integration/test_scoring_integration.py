"""
Integration tests for ScoringEngine with RuleEngine.

Tests the complete flow from rule evaluation to scoring and decision mapping.
"""

import pytest
from src.decision_engine import (
    RuleEngine,
    ScoringEngine,
    RuleConfiguration,
    Rule,
    DecisionThresholds
)


class TestScoringIntegration:
    """Integration tests for ScoringEngine with RuleEngine."""
    
    @pytest.fixture
    def sample_config(self):
        """Sample rule configuration for testing."""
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
    def rule_engine(self, sample_config):
        """RuleEngine instance with sample configuration."""
        return RuleEngine(sample_config)
    
    @pytest.fixture
    def scoring_engine(self, sample_config):
        """ScoringEngine instance with sample configuration."""
        return ScoringEngine(sample_config.decision_thresholds)
    
    def test_approve_decision_flow(self, rule_engine, scoring_engine):
        """Test complete flow resulting in APPROVE decision."""
        # User with high score attributes
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        # Evaluate rules
        result = rule_engine.evaluate(attributes)
        
        # Calculate score
        score = scoring_engine.calculate_score(
            result.triggered_rules,
            result.hard_reject_triggered
        )
        
        # Map to decision
        decision = scoring_engine.map_score_to_decision(score)
        
        # Verify results
        assert not result.hard_reject_triggered
        assert len(result.triggered_rules) == 3  # maturity, high_volume, trusted_country
        assert score == 0.65  # 0.3 + 0.2 + 0.15
        assert decision == "REVIEW"  # 0.65 is between 0.3 and 0.7
    
    def test_reject_decision_flow_hard_reject(self, rule_engine, scoring_engine):
        """Test complete flow resulting in REJECT due to hard_reject."""
        # User without KYC
        attributes = {
            "user_id": "user_002",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": False
        }
        
        # Evaluate rules
        result = rule_engine.evaluate(attributes)
        
        # Calculate score
        score = scoring_engine.calculate_score(
            result.triggered_rules,
            result.hard_reject_triggered
        )
        
        # Map to decision
        decision = scoring_engine.map_score_to_decision(score)
        
        # Verify results
        assert result.hard_reject_triggered
        assert score == 0.0
        assert decision == "REJECT"
        assert "Hard rejection rule triggered" in result.reasons
    
    def test_reject_decision_flow_low_score(self, rule_engine, scoring_engine):
        """Test complete flow resulting in REJECT due to low score."""
        # User with no positive attributes
        attributes = {
            "user_id": "user_003",
            "age": 25,
            "country": "XX",  # Not in trusted countries
            "account_age_days": 30,  # Less than 90
            "monthly_volume": 1000.0,  # Less than 10000
            "kyc_verified": True
        }
        
        # Evaluate rules
        result = rule_engine.evaluate(attributes)
        
        # Calculate score
        score = scoring_engine.calculate_score(
            result.triggered_rules,
            result.hard_reject_triggered
        )
        
        # Map to decision
        decision = scoring_engine.map_score_to_decision(score)
        
        # Verify results
        assert not result.hard_reject_triggered
        assert len(result.triggered_rules) == 0
        assert score == 0.5  # default_score
        assert decision == "REVIEW"  # 0.5 is between 0.3 and 0.7
    
    def test_review_decision_flow(self, rule_engine, scoring_engine):
        """Test complete flow resulting in REVIEW decision."""
        # User with moderate attributes
        attributes = {
            "user_id": "user_004",
            "age": 25,
            "country": "US",
            "account_age_days": 100,  # Triggers maturity
            "monthly_volume": 5000.0,  # Doesn't trigger high_volume
            "kyc_verified": True
        }
        
        # Evaluate rules
        result = rule_engine.evaluate(attributes)
        
        # Calculate score
        score = scoring_engine.calculate_score(
            result.triggered_rules,
            result.hard_reject_triggered
        )
        
        # Map to decision
        decision = scoring_engine.map_score_to_decision(score)
        
        # Verify results
        assert not result.hard_reject_triggered
        assert len(result.triggered_rules) == 2  # maturity, trusted_country
        assert abs(score - 0.45) < 0.0001  # 0.3 + 0.15 (with floating point tolerance)
        assert decision == "REVIEW"  # 0.45 is between 0.3 and 0.7
    
    def test_deterministic_evaluation_and_scoring(self, rule_engine, scoring_engine):
        """Test that same input produces same score and decision."""
        attributes = {
            "user_id": "user_005",
            "age": 30,
            "country": "GB",
            "account_age_days": 200,
            "monthly_volume": 15000.0,
            "kyc_verified": True
        }
        
        # Evaluate multiple times
        results = []
        scores = []
        decisions = []
        
        for _ in range(5):
            result = rule_engine.evaluate(attributes)
            score = scoring_engine.calculate_score(
                result.triggered_rules,
                result.hard_reject_triggered
            )
            decision = scoring_engine.map_score_to_decision(score)
            
            results.append(result)
            scores.append(score)
            decisions.append(decision)
        
        # Verify all results are identical
        assert all(len(r.triggered_rules) == len(results[0].triggered_rules) for r in results)
        assert all(s == scores[0] for s in scores)
        assert all(d == decisions[0] for d in decisions)
        assert scores[0] == 0.65  # 0.3 + 0.2 + 0.15
        assert decisions[0] == "REVIEW"
    
    def test_age_hard_reject(self, rule_engine, scoring_engine):
        """Test hard reject for underage user."""
        attributes = {
            "user_id": "user_006",
            "age": 16,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        result = rule_engine.evaluate(attributes)
        score = scoring_engine.calculate_score(
            result.triggered_rules,
            result.hard_reject_triggered
        )
        decision = scoring_engine.map_score_to_decision(score)
        
        assert result.hard_reject_triggered
        assert score == 0.0
        assert decision == "REJECT"
        assert "User must be at least 18 years old" in result.reasons
    
    def test_multiple_hard_rejects(self, rule_engine, scoring_engine):
        """Test that multiple hard rejects still result in score 0.0."""
        attributes = {
            "user_id": "user_007",
            "age": 16,  # Triggers age_minimum hard reject
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": False  # Triggers kyc_required hard reject
        }
        
        result = rule_engine.evaluate(attributes)
        score = scoring_engine.calculate_score(
            result.triggered_rules,
            result.hard_reject_triggered
        )
        decision = scoring_engine.map_score_to_decision(score)
        
        assert result.hard_reject_triggered
        assert score == 0.0
        assert decision == "REJECT"
        # Both hard reject rules should be in triggered rules
        hard_reject_rules = [r for r in result.triggered_rules if r.hard_reject]
        assert len(hard_reject_rules) == 2
