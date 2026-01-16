"""Rule engine for evaluating user attributes against business rules."""

from dataclasses import dataclass
from typing import Dict, List, Any

from .rule_models import RuleConfiguration, Rule
from .expression_evaluator import SafeExpressionEvaluator, EvaluationError


@dataclass
class EvaluationResult:
    """Result of rule evaluation."""
    triggered_rules: List[Rule]
    hard_reject_triggered: bool
    reasons: List[str]
    rules_triggered_ids: List[str]


class RuleEngine:
    """Evaluates user attributes against configured business rules."""
    
    def __init__(self, config: RuleConfiguration):
        """Initialize with rule configuration."""
        self.config = config
        self.evaluator = SafeExpressionEvaluator()
        
        # Sort rules by ID for deterministic evaluation
        self.rules = sorted(
            [rule for rule in config.rules if rule.enabled],
            key=lambda r: r.rule_id
        )
    
    def evaluate(self, attributes: Dict[str, Any]) -> EvaluationResult:
        """Evaluate attributes against all enabled rules."""
        if not isinstance(attributes, dict):
            raise EvaluationError("Attributes must be a dictionary")
        
        triggered_rules: List[Rule] = []
        hard_reject_triggered = False
        
        for rule in self.rules:
            try:
                is_triggered = self.evaluator.evaluate(rule.condition, attributes)
                
                if is_triggered:
                    triggered_rules.append(rule)
                    if rule.hard_reject:
                        hard_reject_triggered = True
                        
            except EvaluationError as e:
                raise EvaluationError(
                    f"Failed to evaluate rule '{rule.rule_id}': {e}"
                )
        
        reasons = self._build_reasons(triggered_rules, hard_reject_triggered)
        rules_triggered_ids = [rule.rule_id for rule in triggered_rules]
        
        return EvaluationResult(
            triggered_rules=triggered_rules,
            hard_reject_triggered=hard_reject_triggered,
            reasons=reasons,
            rules_triggered_ids=rules_triggered_ids
        )
    
    def _build_reasons(
        self,
        triggered_rules: List[Rule],
        hard_reject_triggered: bool
    ) -> List[str]:
        """Build human-readable reasons from triggered rules."""
        reasons: List[str] = []
        
        if hard_reject_triggered:
            reasons.append("Hard rejection rule triggered")
        
        for rule in triggered_rules:
            reasons.append(rule.description)
        
        if not triggered_rules:
            reasons.append("No rules matched, default decision applied")
        
        return reasons
    
    def get_rule_by_id(self, rule_id: str) -> Rule | None:
        """Get a rule by its ID."""
        for rule in self.rules:
            if rule.rule_id == rule_id:
                return rule
        return None
    
    def get_enabled_rules_count(self) -> int:
        """Get count of enabled rules."""
        return len(self.rules)
    
    def get_rule_version(self) -> str:
        """Get rule configuration version."""
        return self.config.version
