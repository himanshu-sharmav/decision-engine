"""
Unit tests for the ScoringEngine class.

Tests cover:
- Weighted score calculation from triggered rules
- Score normalization to [0, 1] range
- Hard reject case (score = 0.0)
- No rules triggered case (score = default_score)
- Decision threshold mapping
"""

import pytest
from src.decision_engine.scoring_engine import ScoringEngine
from src.decision_engine.rule_models import Rule, DecisionThresholds


class TestScoringEngine:
    """Test suite for ScoringEngine class."""
    
    @pytest.fixture
    def default_thresholds(self):
        """Default decision thresholds for testing."""
        return DecisionThresholds(
            approve_threshold=0.7,
            reject_threshold=0.3,
            default_score=0.5
        )
    
    @pytest.fixture
    def scorer(self, default_thresholds):
        """ScoringEngine instance with default thresholds."""
        return ScoringEngine(default_thresholds)
    
    @pytest.fixture
    def sample_rules(self):
        """Sample rules for testing."""
        return [
            Rule(
                rule_id="rule_1",
                description="Rule 1",
                condition="age >= 18",
                weight=0.3,
                hard_reject=False,
                enabled=True
            ),
            Rule(
                rule_id="rule_2",
                description="Rule 2",
                condition="kyc_verified == True",
                weight=0.2,
                hard_reject=False,
                enabled=True
            ),
            Rule(
                rule_id="rule_3",
                description="Rule 3",
                condition="account_age_days >= 90",
                weight=0.15,
                hard_reject=False,
                enabled=True
            ),
        ]
    
    @pytest.fixture
    def hard_reject_rule(self):
        """Hard reject rule for testing."""
        return Rule(
            rule_id="hard_reject",
            description="Hard rejection rule",
            condition="kyc_verified == False",
            weight=0.0,
            hard_reject=True,
            enabled=True
        )
    
    # Test calculate_score method
    
    def test_calculate_score_hard_reject_returns_zero(self, scorer, sample_rules):
        """Test that hard_reject always returns score of 0.0."""
        score = scorer.calculate_score(sample_rules, hard_reject_triggered=True)
        assert score == 0.0
    
    def test_calculate_score_hard_reject_overrides_other_rules(self, scorer, sample_rules):
        """Test that hard_reject overrides positive rule weights."""
        # Even with rules that would give high score, hard_reject forces 0.0
        score = scorer.calculate_score(sample_rules, hard_reject_triggered=True)
        assert score == 0.0
    
    def test_calculate_score_no_rules_returns_default(self, scorer):
        """Test that no triggered rules returns default_score."""
        score = scorer.calculate_score([], hard_reject_triggered=False)
        assert score == 0.5  # default_score
    
    def test_calculate_score_sums_weights(self, scorer, sample_rules):
        """Test that score is sum of triggered rule weights."""
        score = scorer.calculate_score(sample_rules, hard_reject_triggered=False)
        expected = 0.3 + 0.2 + 0.15  # 0.65
        assert score == expected
    
    def test_calculate_score_normalizes_to_one(self, scorer):
        """Test that score is capped at 1.0 even if weights sum > 1.0."""
        rules = [
            Rule(
                rule_id="rule_1",
                description="Rule 1",
                condition="age >= 18",
                weight=0.6,
                hard_reject=False,
                enabled=True
            ),
            Rule(
                rule_id="rule_2",
                description="Rule 2",
                condition="kyc_verified == True",
                weight=0.7,
                hard_reject=False,
                enabled=True
            ),
        ]
        score = scorer.calculate_score(rules, hard_reject_triggered=False)
        assert score == 1.0  # Capped at 1.0, not 1.3
    
    def test_calculate_score_single_rule(self, scorer):
        """Test score calculation with single triggered rule."""
        rule = Rule(
            rule_id="single",
            description="Single rule",
            condition="age >= 18",
            weight=0.4,
            hard_reject=False,
            enabled=True
        )
        score = scorer.calculate_score([rule], hard_reject_triggered=False)
        assert score == 0.4
    
    def test_calculate_score_zero_weight_rules(self, scorer):
        """Test that rules with zero weight contribute nothing to score."""
        rules = [
            Rule(
                rule_id="zero_weight",
                description="Zero weight rule",
                condition="age >= 18",
                weight=0.0,
                hard_reject=False,
                enabled=True
            ),
        ]
        score = scorer.calculate_score(rules, hard_reject_triggered=False)
        assert score == 0.0
    
    def test_calculate_score_mixed_weights(self, scorer):
        """Test score calculation with various weight values."""
        rules = [
            Rule(rule_id="r1", description="R1", condition="x", weight=0.1, hard_reject=False, enabled=True),
            Rule(rule_id="r2", description="R2", condition="x", weight=0.25, hard_reject=False, enabled=True),
            Rule(rule_id="r3", description="R3", condition="x", weight=0.05, hard_reject=False, enabled=True),
            Rule(rule_id="r4", description="R4", condition="x", weight=0.3, hard_reject=False, enabled=True),
        ]
        score = scorer.calculate_score(rules, hard_reject_triggered=False)
        expected = 0.1 + 0.25 + 0.05 + 0.3  # 0.7
        assert score == expected
    
    # Test map_score_to_decision method
    
    def test_map_score_to_decision_approve_at_threshold(self, scorer):
        """Test that score exactly at approve_threshold returns APPROVE."""
        decision = scorer.map_score_to_decision(0.7)
        assert decision == "APPROVE"
    
    def test_map_score_to_decision_approve_above_threshold(self, scorer):
        """Test that score above approve_threshold returns APPROVE."""
        decision = scorer.map_score_to_decision(0.8)
        assert decision == "APPROVE"
    
    def test_map_score_to_decision_approve_at_max(self, scorer):
        """Test that maximum score (1.0) returns APPROVE."""
        decision = scorer.map_score_to_decision(1.0)
        assert decision == "APPROVE"
    
    def test_map_score_to_decision_reject_at_threshold(self, scorer):
        """Test that score exactly at reject_threshold returns REJECT."""
        decision = scorer.map_score_to_decision(0.3)
        assert decision == "REJECT"
    
    def test_map_score_to_decision_reject_below_threshold(self, scorer):
        """Test that score below reject_threshold returns REJECT."""
        decision = scorer.map_score_to_decision(0.2)
        assert decision == "REJECT"
    
    def test_map_score_to_decision_reject_at_min(self, scorer):
        """Test that minimum score (0.0) returns REJECT."""
        decision = scorer.map_score_to_decision(0.0)
        assert decision == "REJECT"
    
    def test_map_score_to_decision_review_between_thresholds(self, scorer):
        """Test that score between thresholds returns REVIEW."""
        decision = scorer.map_score_to_decision(0.5)
        assert decision == "REVIEW"
    
    def test_map_score_to_decision_review_just_above_reject(self, scorer):
        """Test that score just above reject_threshold returns REVIEW."""
        decision = scorer.map_score_to_decision(0.31)
        assert decision == "REVIEW"
    
    def test_map_score_to_decision_review_just_below_approve(self, scorer):
        """Test that score just below approve_threshold returns REVIEW."""
        decision = scorer.map_score_to_decision(0.69)
        assert decision == "REVIEW"
    
    # Test with custom thresholds
    
    def test_custom_thresholds_approve(self):
        """Test decision mapping with custom thresholds."""
        thresholds = DecisionThresholds(
            approve_threshold=0.8,
            reject_threshold=0.2,
            default_score=0.5
        )
        scorer = ScoringEngine(thresholds)
        
        assert scorer.map_score_to_decision(0.8) == "APPROVE"
        assert scorer.map_score_to_decision(0.79) == "REVIEW"
        assert scorer.map_score_to_decision(0.2) == "REJECT"
        assert scorer.map_score_to_decision(0.21) == "REVIEW"
    
    def test_custom_default_score(self):
        """Test that custom default_score is used when no rules triggered."""
        thresholds = DecisionThresholds(
            approve_threshold=0.7,
            reject_threshold=0.3,
            default_score=0.6
        )
        scorer = ScoringEngine(thresholds)
        
        score = scorer.calculate_score([], hard_reject_triggered=False)
        assert score == 0.6
    
    # Edge cases
    
    def test_boundary_score_values(self, scorer):
        """Test decision mapping at exact boundary values."""
        # Test exact boundaries
        assert scorer.map_score_to_decision(0.7) == "APPROVE"  # At approve threshold
        assert scorer.map_score_to_decision(0.3) == "REJECT"   # At reject threshold
        
        # Test just inside boundaries
        assert scorer.map_score_to_decision(0.700001) == "APPROVE"
        assert scorer.map_score_to_decision(0.299999) == "REJECT"
    
    def test_score_with_empty_rules_list(self, scorer):
        """Test that empty rules list returns default score."""
        score = scorer.calculate_score([], hard_reject_triggered=False)
        assert score == scorer.thresholds.default_score
    
    def test_hard_reject_with_empty_rules(self, scorer):
        """Test that hard_reject works even with no rules."""
        score = scorer.calculate_score([], hard_reject_triggered=True)
        assert score == 0.0
    
    # Integration tests
    
    def test_full_scoring_flow_approve(self, scorer, sample_rules):
        """Test complete flow from rules to APPROVE decision."""
        score = scorer.calculate_score(sample_rules, hard_reject_triggered=False)
        decision = scorer.map_score_to_decision(score)
        
        assert score == 0.65  # 0.3 + 0.2 + 0.15
        assert decision == "REVIEW"  # 0.65 is between 0.3 and 0.7
    
    def test_full_scoring_flow_reject(self, scorer, hard_reject_rule):
        """Test complete flow from hard_reject to REJECT decision."""
        score = scorer.calculate_score([hard_reject_rule], hard_reject_triggered=True)
        decision = scorer.map_score_to_decision(score)
        
        assert score == 0.0
        assert decision == "REJECT"
    
    def test_full_scoring_flow_default(self, scorer):
        """Test complete flow with no rules to default decision."""
        score = scorer.calculate_score([], hard_reject_triggered=False)
        decision = scorer.map_score_to_decision(score)
        
        assert score == 0.5
        assert decision == "REVIEW"  # 0.5 is between 0.3 and 0.7
    
    def test_scoring_determinism(self, scorer, sample_rules):
        """Test that same rules produce same score consistently."""
        score1 = scorer.calculate_score(sample_rules, hard_reject_triggered=False)
        score2 = scorer.calculate_score(sample_rules, hard_reject_triggered=False)
        score3 = scorer.calculate_score(sample_rules, hard_reject_triggered=False)
        
        assert score1 == score2 == score3
    
    def test_decision_mapping_determinism(self, scorer):
        """Test that same score produces same decision consistently."""
        decision1 = scorer.map_score_to_decision(0.65)
        decision2 = scorer.map_score_to_decision(0.65)
        decision3 = scorer.map_score_to_decision(0.65)
        
        assert decision1 == decision2 == decision3 == "REVIEW"
