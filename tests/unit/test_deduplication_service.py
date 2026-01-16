"""
Unit tests for DeduplicationService.

Tests the deduplication service's ability to compute deterministic hashes
and detect duplicate evaluation requests.

Validates: Requirements 6.2
"""

import pytest
from typing import Optional
from decision_engine.deduplication_service import DeduplicationService, IEvaluationStore
from decision_engine.api_models import EvaluationDetail, EvaluationRequest
from datetime import datetime
import uuid


class MockEvaluationStore:
    """Mock evaluation store for testing."""
    
    def __init__(self):
        self.evaluations = {}
    
    def get_by_input_hash(self, input_hash: str) -> Optional[EvaluationDetail]:
        """Retrieve evaluation by input hash."""
        return self.evaluations.get(input_hash)
    
    def add_evaluation(self, input_hash: str, evaluation: EvaluationDetail):
        """Add evaluation to mock store."""
        self.evaluations[input_hash] = evaluation


class TestDeduplicationService:
    """Test suite for DeduplicationService."""
    
    def test_compute_hash_deterministic(self):
        """
        Test that computing hash multiple times produces same result.
        
        Validates: Requirement 6.2
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        # Compute hash multiple times
        hash1 = service.compute_hash(attributes)
        hash2 = service.compute_hash(attributes)
        hash3 = service.compute_hash(attributes)
        
        # All hashes should be identical
        assert hash1 == hash2
        assert hash2 == hash3
        
        # Hash should be 64 characters (SHA-256 hex digest)
        assert len(hash1) == 64
        assert all(c in '0123456789abcdef' for c in hash1)
    
    def test_compute_hash_key_order_independence(self):
        """
        Test that key order doesn't affect hash computation.
        
        Validates: Requirement 6.2
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        # Same attributes in different order
        attributes1 = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        attributes2 = {
            "kyc_verified": True,
            "monthly_volume": 50000.0,
            "account_age_days": 365,
            "country": "US",
            "age": 25,
            "user_id": "user_001"
        }
        
        hash1 = service.compute_hash(attributes1)
        hash2 = service.compute_hash(attributes2)
        
        # Hashes should be identical despite different key order
        assert hash1 == hash2
    
    def test_compute_hash_different_values_produce_different_hashes(self):
        """
        Test that different input values produce different hashes.
        
        Validates: Requirement 6.2
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        attributes1 = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        attributes2 = {
            "user_id": "user_002",  # Different user_id
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        attributes3 = {
            "user_id": "user_001",
            "age": 26,  # Different age
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        hash1 = service.compute_hash(attributes1)
        hash2 = service.compute_hash(attributes2)
        hash3 = service.compute_hash(attributes3)
        
        # All hashes should be different
        assert hash1 != hash2
        assert hash1 != hash3
        assert hash2 != hash3
    
    def test_compute_hash_with_boolean_values(self):
        """
        Test that boolean values are handled correctly in hash computation.
        
        Validates: Requirement 6.2
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        attributes_true = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        attributes_false = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": False
        }
        
        hash_true = service.compute_hash(attributes_true)
        hash_false = service.compute_hash(attributes_false)
        
        # Different boolean values should produce different hashes
        assert hash_true != hash_false
    
    def test_compute_hash_with_float_values(self):
        """
        Test that float values are handled correctly in hash computation.
        
        Validates: Requirement 6.2
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        attributes1 = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        attributes2 = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.01,  # Slightly different float
            "kyc_verified": True
        }
        
        hash1 = service.compute_hash(attributes1)
        hash2 = service.compute_hash(attributes2)
        
        # Different float values should produce different hashes
        assert hash1 != hash2
    
    def test_check_duplicate_returns_none_when_not_found(self):
        """
        Test that check_duplicate returns None when no duplicate exists.
        
        Validates: Requirements 6.1, 6.3
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        input_hash = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a7b8c9d0e1f2"
        
        result = service.check_duplicate(input_hash)
        
        assert result is None
    
    def test_check_duplicate_returns_evaluation_when_found(self):
        """
        Test that check_duplicate returns existing evaluation when duplicate found.
        
        Validates: Requirements 6.1, 6.3
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        # Create a mock evaluation
        input_hash = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a7b8c9d0e1f2"
        evaluation = EvaluationDetail(
            evaluation_id=uuid.uuid4(),
            decision="APPROVE",
            score=0.75,
            reasons=["Account is mature (90+ days)"],
            rules_triggered=["account_maturity"],
            timestamp=datetime.utcnow(),
            input_attributes=EvaluationRequest(
                user_id="user_001",
                age=25,
                country="US",
                account_age_days=365,
                monthly_volume=50000.0,
                kyc_verified=True
            ),
            input_hash=input_hash
        )
        
        # Add evaluation to store
        store.add_evaluation(input_hash, evaluation)
        
        # Check for duplicate
        result = service.check_duplicate(input_hash)
        
        assert result is not None
        assert result.evaluation_id == evaluation.evaluation_id
        assert result.decision == "APPROVE"
        assert result.input_hash == input_hash
    
    def test_handle_request_returns_none_for_new_request(self):
        """
        Test that handle_request returns None for new (non-duplicate) request.
        
        Validates: Requirements 6.1, 6.2, 6.3
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        existing, input_hash = service.handle_request(attributes)
        
        # Should return None for new request
        assert existing is None
        
        # Should return valid hash
        assert input_hash is not None
        assert len(input_hash) == 64
        assert all(c in '0123456789abcdef' for c in input_hash)
    
    def test_handle_request_returns_existing_for_duplicate(self):
        """
        Test that handle_request returns existing evaluation for duplicate request.
        
        Validates: Requirements 6.1, 6.2, 6.3
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        attributes = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        # Compute hash and create evaluation
        input_hash = service.compute_hash(attributes)
        evaluation = EvaluationDetail(
            evaluation_id=uuid.uuid4(),
            decision="APPROVE",
            score=0.75,
            reasons=["Account is mature (90+ days)"],
            rules_triggered=["account_maturity"],
            timestamp=datetime.utcnow(),
            input_attributes=EvaluationRequest(**attributes),
            input_hash=input_hash
        )
        
        # Add evaluation to store
        store.add_evaluation(input_hash, evaluation)
        
        # Handle duplicate request
        existing, returned_hash = service.handle_request(attributes)
        
        # Should return existing evaluation
        assert existing is not None
        assert existing.evaluation_id == evaluation.evaluation_id
        assert existing.decision == "APPROVE"
        
        # Should return same hash
        assert returned_hash == input_hash
    
    def test_handle_request_with_different_key_order(self):
        """
        Test that handle_request detects duplicates regardless of key order.
        
        Validates: Requirements 6.1, 6.2, 6.3
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        # First request with specific key order
        attributes1 = {
            "user_id": "user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        # Compute hash and create evaluation
        input_hash = service.compute_hash(attributes1)
        evaluation = EvaluationDetail(
            evaluation_id=uuid.uuid4(),
            decision="APPROVE",
            score=0.75,
            reasons=["Account is mature (90+ days)"],
            rules_triggered=["account_maturity"],
            timestamp=datetime.utcnow(),
            input_attributes=EvaluationRequest(**attributes1),
            input_hash=input_hash
        )
        
        # Add evaluation to store
        store.add_evaluation(input_hash, evaluation)
        
        # Second request with different key order but same values
        attributes2 = {
            "kyc_verified": True,
            "monthly_volume": 50000.0,
            "account_age_days": 365,
            "country": "US",
            "age": 25,
            "user_id": "user_001"
        }
        
        # Handle request with different key order
        existing, returned_hash = service.handle_request(attributes2)
        
        # Should detect as duplicate
        assert existing is not None
        assert existing.evaluation_id == evaluation.evaluation_id
        assert returned_hash == input_hash
    
    def test_compute_hash_with_zero_values(self):
        """
        Test that zero values are handled correctly in hash computation.
        
        Validates: Requirement 6.2
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        attributes = {
            "user_id": "user_001",
            "age": 0,
            "country": "US",
            "account_age_days": 0,
            "monthly_volume": 0.0,
            "kyc_verified": False
        }
        
        hash1 = service.compute_hash(attributes)
        hash2 = service.compute_hash(attributes)
        
        # Should produce consistent hash
        assert hash1 == hash2
        assert len(hash1) == 64
    
    def test_compute_hash_with_large_values(self):
        """
        Test that large values are handled correctly in hash computation.
        
        Validates: Requirement 6.2
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        attributes = {
            "user_id": "user_001",
            "age": 150,
            "country": "US",
            "account_age_days": 10000,
            "monthly_volume": 999999999.99,
            "kyc_verified": True
        }
        
        hash1 = service.compute_hash(attributes)
        hash2 = service.compute_hash(attributes)
        
        # Should produce consistent hash
        assert hash1 == hash2
        assert len(hash1) == 64
    
    def test_compute_hash_with_special_characters_in_user_id(self):
        """
        Test that special characters in user_id are handled correctly.
        
        Validates: Requirement 6.2
        """
        store = MockEvaluationStore()
        service = DeduplicationService(store)
        
        attributes = {
            "user_id": "user@example.com",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        hash1 = service.compute_hash(attributes)
        hash2 = service.compute_hash(attributes)
        
        # Should produce consistent hash
        assert hash1 == hash2
        assert len(hash1) == 64
