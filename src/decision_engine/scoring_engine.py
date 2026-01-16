"""
Scoring engine for calculating weighted scores and mapping to decisions.

This module provides the scoring logic that:
- Calculates weighted scores from triggered rules
- Normalizes scores to [0, 1] range
- Handles hard_reject cases (score = 0.0)
- Handles no rules triggered cases (score = default_score)
- Maps scores to decisions (APPROVE/REJECT/REVIEW)
"""

from typing import List, Literal

from .rule_models import Rule, DecisionThresholds


class ScoringEngine:
    """
    Calculates scores and maps them to decisions based on triggered rules.
    
    The ScoringEngine implements the scoring algorithm:
    1. If hard_reject rule triggered, return score = 0.0
    2. If no rules triggered, return default_score (0.5)
    3. Sum weights of triggered rules
    4. Normalize to [0, 1] range
    
    Decision mapping:
    - score >= approve_threshold (0.7): APPROVE
    - score <= reject_threshold (0.3): REJECT
    - otherwise: REVIEW
    
    Example:
        thresholds = DecisionThresholds(
            approve_threshold=0.7,
            reject_threshold=0.3,
            default_score=0.5
        )
        scorer = ScoringEngine(thresholds)
        
        score = scorer.calculate_score(triggered_rules, hard_reject_triggered=False)
        decision = scorer.map_score_to_decision(score)
    """
    
    def __init__(self, thresholds: DecisionThresholds):
        """
        Initialize the scoring engine with decision thresholds.
        
        Args:
            thresholds: Decision thresholds configuration containing
                       approve_threshold, reject_threshold, and default_score
        """
        self.thresholds = thresholds
    
    def calculate_score(
        self,
        triggered_rules: List[Rule],
        hard_reject_triggered: bool
    ) -> float:
        """
        Calculate final score based on triggered rules.
        
        Algorithm:
        1. If hard_reject rule triggered, return 0.0
        2. If no rules triggered, return default_score (0.5)
        3. Sum weights of triggered rules
        4. Normalize to [0, 1] range (cap at 1.0)
        
        Args:
            triggered_rules: List of rules that were triggered
            hard_reject_triggered: Whether any hard_reject rule was triggered
        
        Returns:
            Normalized score in range [0.0, 1.0]
        
        Example:
            # Hard reject case
            score = scorer.calculate_score(rules, hard_reject_triggered=True)
            # Returns: 0.0
            
            # No rules triggered
            score = scorer.calculate_score([], hard_reject_triggered=False)
            # Returns: 0.5 (default_score)
            
            # Normal case with triggered rules
            rules = [
                Rule(weight=0.3, ...),
                Rule(weight=0.2, ...),
                Rule(weight=0.15, ...)
            ]
            score = scorer.calculate_score(rules, hard_reject_triggered=False)
            # Returns: 0.65 (0.3 + 0.2 + 0.15)
        """
        # Hard reject overrides everything - score is 0.0
        if hard_reject_triggered:
            return 0.0
        
        # No rules triggered - use default score
        if not triggered_rules:
            return self.thresholds.default_score
        
        # Sum weights of triggered rules
        total_weight = sum(rule.weight for rule in triggered_rules)
        
        # Normalize to [0, 1] range
        # Assume max possible score is 1.0 (all positive rules triggered)
        normalized_score = min(total_weight, 1.0)
        
        return normalized_score
    
    def map_score_to_decision(self, score: float) -> Literal["APPROVE", "REJECT", "REVIEW"]:
        """
        Map score to decision based on thresholds.
        
        Decision Logic:
        - score >= approve_threshold (0.7): APPROVE
        - score <= reject_threshold (0.3): REJECT
        - otherwise: REVIEW
        
        Args:
            score: The normalized score in range [0.0, 1.0]
        
        Returns:
            Decision string: "APPROVE", "REJECT", or "REVIEW"
        
        Example:
            decision = scorer.map_score_to_decision(0.8)
            # Returns: "APPROVE"
            
            decision = scorer.map_score_to_decision(0.2)
            # Returns: "REJECT"
            
            decision = scorer.map_score_to_decision(0.5)
            # Returns: "REVIEW"
        """
        if score >= self.thresholds.approve_threshold:
            return "APPROVE"
        elif score <= self.thresholds.reject_threshold:
            return "REJECT"
        else:
            return "REVIEW"
