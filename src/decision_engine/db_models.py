"""
SQLAlchemy database models for evaluation persistence.

This module defines the database schema for storing evaluation results,
including all required fields, constraints, and indexes as specified in
the design document.
"""

from sqlalchemy import Column, String, Float, Text, CheckConstraint, Index
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import uuid

Base = declarative_base()


class EvaluationModel(Base):
    """
    SQLAlchemy model for storing evaluation results.
    
    This model persists complete evaluation history including:
    - Decision outcome (APPROVE/REJECT/REVIEW)
    - Calculated score (0.0 to 1.0)
    - Input attributes and their hash for deduplication
    - Triggered rules and decision reasons
    - Timestamps for auditability
    
    Requirements:
    - 7.1: Persist evaluation with decision, score, input hash, timestamp, evaluation_id
    - 7.2: Store complete input attributes
    - 7.3: Store list of triggered rules
    - 7.4: Store reasons array explaining the decision
    - 7.5: Use appropriate indexes for efficient retrieval
    """
    
    __tablename__ = 'evaluations'
    
    # Primary key - unique identifier for each evaluation
    evaluation_id = Column(
        String(36), 
        primary_key=True, 
        default=lambda: str(uuid.uuid4()),
        comment="Unique UUID for this evaluation"
    )
    
    # Deduplication field - SHA-256 hash of input payload
    input_hash = Column(
        String(64), 
        nullable=False, 
        unique=True, 
        index=True,
        comment="SHA-256 hash of input attributes for deduplication"
    )
    
    # User identification
    user_id = Column(
        String(255), 
        nullable=False, 
        index=True,
        comment="User identifier from input attributes"
    )
    
    # Decision outcome - must be one of APPROVE, REJECT, REVIEW
    decision = Column(
        String(10), 
        nullable=False,
        comment="Final decision: APPROVE, REJECT, or REVIEW"
    )
    
    # Calculated score - must be between 0.0 and 1.0
    score = Column(
        Float, 
        nullable=False,
        comment="Normalized score between 0.0 and 1.0"
    )
    
    # Timestamp of evaluation - ISO 8601 format
    timestamp = Column(
        String(30), 
        nullable=False, 
        index=True,
        comment="ISO 8601 timestamp when evaluation was performed"
    )
    
    # Complete input attributes as JSON string
    input_attributes = Column(
        Text, 
        nullable=False,
        comment="JSON-serialized input attributes (user_id, age, country, etc.)"
    )
    
    # List of triggered rule IDs as JSON array
    rules_triggered = Column(
        Text, 
        nullable=False,
        comment="JSON array of rule IDs that were triggered"
    )
    
    # Human-readable reasons as JSON array
    reasons = Column(
        Text, 
        nullable=False,
        comment="JSON array of human-readable decision explanations"
    )
    
    # Record creation timestamp
    created_at = Column(
        String(30), 
        nullable=False, 
        default=lambda: datetime.utcnow().isoformat(),
        comment="Timestamp when record was created in database"
    )
    
    # Check constraints to ensure data integrity
    __table_args__ = (
        # Ensure decision is one of the valid values
        CheckConstraint(
            "decision IN ('APPROVE', 'REJECT', 'REVIEW')", 
            name='check_decision_values'
        ),
        # Ensure score is within valid range [0.0, 1.0]
        CheckConstraint(
            'score >= 0.0 AND score <= 1.0', 
            name='check_score_range'
        ),
    )
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"<EvaluationModel("
            f"evaluation_id='{self.evaluation_id}', "
            f"user_id='{self.user_id}', "
            f"decision='{self.decision}', "
            f"score={self.score}, "
            f"timestamp='{self.timestamp}'"
            f")>"
        )
