"""
Decision Engine - Rule-Based Decision & Scoring Engine API

A REST API service that evaluates user attributes against configurable business rules
to produce deterministic, auditable decisions with explanations.
"""

__version__ = "1.0.0"

from .rule_loader import RuleLoader, RuleConfigurationError
from .rule_models import Rule, RuleConfiguration, DecisionThresholds
from .expression_evaluator import SafeExpressionEvaluator, EvaluationError
from .rule_engine import RuleEngine, EvaluationResult
from .scoring_engine import ScoringEngine
from .deduplication_service import DeduplicationService, IEvaluationStore
from .api_models import (
    EvaluationRequest,
    EvaluationResponse,
    EvaluationDetail,
    ErrorResponse,
    ErrorDetail,
)

__all__ = [
    "RuleLoader",
    "RuleConfigurationError",
    "Rule",
    "RuleConfiguration",
    "DecisionThresholds",
    "SafeExpressionEvaluator",
    "EvaluationError",
    "RuleEngine",
    "EvaluationResult",
    "ScoringEngine",
    "DeduplicationService",
    "IEvaluationStore",
    "EvaluationRequest",
    "EvaluationResponse",
    "EvaluationDetail",
    "ErrorResponse",
    "ErrorDetail",
]
