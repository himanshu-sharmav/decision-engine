"""
Unit tests for EvaluationStore class.

Tests database operations including save, retrieve by ID, retrieve by hash,
and error handling for database failures.
"""

import pytest
import uuid
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from decision_engine.evaluation_store import EvaluationStore, StorageError
from decision_engine.api_models import EvaluationDetail, EvaluationRequest
from decision_engine.db_models import Base


@pytest.fixture
def in_memory_db():
    """Create an in-memory SQLite database for testing."""
    from decision_engine.database import get_engine
    from decision_engine.db_models import Base
    
    # Create engine and initialize tables
    database_url = "sqlite:///:memory:"
    engine = get_engine(database_url)
    Base.metadata.create_all(bind=engine)
    
    return database_url, engine


@pytest.fixture
def evaluation_store(in_memory_db):
    """Create an EvaluationStore instance with in-memory database."""
    database_url, engine = in_memory_db
    # Pass the existing engine to EvaluationStore
    store = EvaluationStore(database_url)
    # Replace the engine with the shared one
    store.engine = engine
    store.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return store


@pytest.fixture
def sample_evaluation_detail():
    """Create a sample EvaluationDetail for testing."""
    return EvaluationDetail(
        evaluation_id=uuid.uuid4(),
        decision="APPROVE",
        score=0.75,
        reasons=[
            "Account is mature (90+ days)",
            "High monthly transaction volume",
            "User from trusted country"
        ],
        rules_triggered=["account_maturity", "high_volume", "trusted_country"],
        timestamp=datetime.utcnow(),
        input_attributes=EvaluationRequest(
            user_id="user_001",
            age=25,
            country="US",
            account_age_days=365,
            monthly_volume=50000.0,
            kyc_verified=True
        ),
        input_hash="a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a7b8c9d0e1f2"
    )


class TestEvaluationStoreInitialization:
    """Test EvaluationStore initialization."""
    
    def test_initialization_success(self, in_memory_db):
        """Test successful store initialization."""
        database_url, engine = in_memory_db
        store = EvaluationStore(database_url)
        assert store is not None
        assert store.engine is not None
        assert store.SessionLocal is not None
    
    def test_initialization_with_invalid_url(self):
        """Test initialization with invalid database URL."""
        with pytest.raises(StorageError):
            EvaluationStore("invalid://database/url")


class TestEvaluationStoreSave:
    """Test saving evaluations to database."""
    
    def test_save_evaluation_success(self, evaluation_store, sample_evaluation_detail):
        """
        Test saving a valid evaluation.
        
        Requirements: 7.1, 7.2, 7.3, 7.4
        """
        # Save evaluation
        evaluation_store.save(sample_evaluation_detail)
        
        # Verify it was saved by retrieving it
        retrieved = evaluation_store.get_by_id(str(sample_evaluation_detail.evaluation_id))
        
        assert retrieved is not None
        assert retrieved.evaluation_id == sample_evaluation_detail.evaluation_id
        assert retrieved.decision == sample_evaluation_detail.decision
        assert retrieved.score == sample_evaluation_detail.score
        assert retrieved.reasons == sample_evaluation_detail.reasons
        assert retrieved.rules_triggered == sample_evaluation_detail.rules_triggered
        assert retrieved.input_hash == sample_evaluation_detail.input_hash
        assert retrieved.input_attributes.user_id == sample_evaluation_detail.input_attributes.user_id
    
    def test_save_duplicate_input_hash(self, evaluation_store, sample_evaluation_detail):
        """
        Test that saving evaluation with duplicate input_hash raises error.
        
        Requirements: 6.4 (referential integrity)
        """
        # Save first evaluation
        evaluation_store.save(sample_evaluation_detail)
        
        # Try to save another evaluation with same input_hash but different evaluation_id
        duplicate = EvaluationDetail(
            evaluation_id=uuid.uuid4(),  # Different ID
            decision=sample_evaluation_detail.decision,
            score=sample_evaluation_detail.score,
            reasons=sample_evaluation_detail.reasons,
            rules_triggered=sample_evaluation_detail.rules_triggered,
            timestamp=datetime.utcnow(),
            input_attributes=sample_evaluation_detail.input_attributes,
            input_hash=sample_evaluation_detail.input_hash  # Same hash
        )
        
        # Should raise StorageError due to unique constraint on input_hash
        with pytest.raises(StorageError, match="Duplicate evaluation detected"):
            evaluation_store.save(duplicate)
    
    def test_save_all_decision_types(self, evaluation_store, sample_evaluation_detail):
        """Test saving evaluations with all decision types (APPROVE, REJECT, REVIEW)."""
        decisions = ["APPROVE", "REJECT", "REVIEW"]
        
        for i, decision in enumerate(decisions):
            evaluation = EvaluationDetail(
                evaluation_id=uuid.uuid4(),
                decision=decision,
                score=0.5,
                reasons=[f"Test reason for {decision}"],
                rules_triggered=["test_rule"],
                timestamp=datetime.utcnow(),
                input_attributes=sample_evaluation_detail.input_attributes,
                input_hash=f"{str(i) * 64}"  # Unique 64-character hash for each
            )
            
            evaluation_store.save(evaluation)
            retrieved = evaluation_store.get_by_id(str(evaluation.evaluation_id))
            
            assert retrieved is not None
            assert retrieved.decision == decision


class TestEvaluationStoreGetById:
    """Test retrieving evaluations by evaluation_id."""
    
    def test_get_by_id_success(self, evaluation_store, sample_evaluation_detail):
        """
        Test retrieving an existing evaluation by ID.
        
        Requirements: 2.1
        """
        # Save evaluation
        evaluation_store.save(sample_evaluation_detail)
        
        # Retrieve by ID
        retrieved = evaluation_store.get_by_id(str(sample_evaluation_detail.evaluation_id))
        
        assert retrieved is not None
        assert retrieved.evaluation_id == sample_evaluation_detail.evaluation_id
        assert retrieved.decision == sample_evaluation_detail.decision
        assert retrieved.score == sample_evaluation_detail.score
    
    def test_get_by_id_not_found(self, evaluation_store):
        """
        Test retrieving non-existent evaluation returns None.
        
        Requirements: 2.2
        """
        non_existent_id = str(uuid.uuid4())
        retrieved = evaluation_store.get_by_id(non_existent_id)
        
        assert retrieved is None
    
    def test_get_by_id_preserves_all_fields(self, evaluation_store, sample_evaluation_detail):
        """
        Test that all fields are preserved in round-trip save/retrieve.
        
        Requirements: 2.4, 2.5, 7.1, 7.2, 7.3, 7.4
        """
        # Save evaluation
        evaluation_store.save(sample_evaluation_detail)
        
        # Retrieve by ID
        retrieved = evaluation_store.get_by_id(str(sample_evaluation_detail.evaluation_id))
        
        # Verify all fields
        assert retrieved.evaluation_id == sample_evaluation_detail.evaluation_id
        assert retrieved.decision == sample_evaluation_detail.decision
        assert retrieved.score == sample_evaluation_detail.score
        assert retrieved.reasons == sample_evaluation_detail.reasons
        assert retrieved.rules_triggered == sample_evaluation_detail.rules_triggered
        assert retrieved.input_hash == sample_evaluation_detail.input_hash
        
        # Verify input attributes
        assert retrieved.input_attributes.user_id == sample_evaluation_detail.input_attributes.user_id
        assert retrieved.input_attributes.age == sample_evaluation_detail.input_attributes.age
        assert retrieved.input_attributes.country == sample_evaluation_detail.input_attributes.country
        assert retrieved.input_attributes.account_age_days == sample_evaluation_detail.input_attributes.account_age_days
        assert retrieved.input_attributes.monthly_volume == sample_evaluation_detail.input_attributes.monthly_volume
        assert retrieved.input_attributes.kyc_verified == sample_evaluation_detail.input_attributes.kyc_verified


class TestEvaluationStoreGetByInputHash:
    """Test retrieving evaluations by input hash (for deduplication)."""
    
    def test_get_by_input_hash_success(self, evaluation_store, sample_evaluation_detail):
        """
        Test retrieving an existing evaluation by input hash.
        
        Requirements: 6.2
        """
        # Save evaluation
        evaluation_store.save(sample_evaluation_detail)
        
        # Retrieve by input hash
        retrieved = evaluation_store.get_by_input_hash(sample_evaluation_detail.input_hash)
        
        assert retrieved is not None
        assert retrieved.evaluation_id == sample_evaluation_detail.evaluation_id
        assert retrieved.input_hash == sample_evaluation_detail.input_hash
    
    def test_get_by_input_hash_not_found(self, evaluation_store):
        """Test retrieving non-existent hash returns None."""
        non_existent_hash = "0" * 64
        retrieved = evaluation_store.get_by_input_hash(non_existent_hash)
        
        assert retrieved is None
    
    def test_get_by_input_hash_for_deduplication(self, evaluation_store, sample_evaluation_detail):
        """
        Test that input hash can be used for deduplication.
        
        Requirements: 6.1, 6.3
        """
        # Save evaluation
        evaluation_store.save(sample_evaluation_detail)
        
        # Simulate duplicate request with same input hash
        retrieved = evaluation_store.get_by_input_hash(sample_evaluation_detail.input_hash)
        
        # Should retrieve the existing evaluation
        assert retrieved is not None
        assert retrieved.evaluation_id == sample_evaluation_detail.evaluation_id
        assert retrieved.decision == sample_evaluation_detail.decision


class TestEvaluationStoreEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_save_evaluation_with_empty_rules_triggered(self, evaluation_store, sample_evaluation_detail):
        """Test saving evaluation with no rules triggered."""
        sample_evaluation_detail.rules_triggered = []
        sample_evaluation_detail.reasons = ["No rules matched, default decision applied"]
        sample_evaluation_detail.score = 0.5
        sample_evaluation_detail.decision = "REVIEW"
        
        evaluation_store.save(sample_evaluation_detail)
        retrieved = evaluation_store.get_by_id(str(sample_evaluation_detail.evaluation_id))
        
        assert retrieved is not None
        assert retrieved.rules_triggered == []
        assert len(retrieved.reasons) == 1
    
    def test_save_evaluation_with_score_boundaries(self, evaluation_store, sample_evaluation_detail):
        """Test saving evaluations with boundary score values (0.0, 1.0)."""
        # Test score = 0.0
        sample_evaluation_detail.score = 0.0
        sample_evaluation_detail.decision = "REJECT"
        evaluation_store.save(sample_evaluation_detail)
        
        retrieved = evaluation_store.get_by_id(str(sample_evaluation_detail.evaluation_id))
        assert retrieved.score == 0.0
        
        # Test score = 1.0
        sample_evaluation_detail.evaluation_id = uuid.uuid4()
        sample_evaluation_detail.input_hash = "1" * 64  # Valid 64-character hash
        sample_evaluation_detail.score = 1.0
        sample_evaluation_detail.decision = "APPROVE"
        evaluation_store.save(sample_evaluation_detail)
        
        retrieved = evaluation_store.get_by_id(str(sample_evaluation_detail.evaluation_id))
        assert retrieved.score == 1.0
    
    def test_save_evaluation_with_special_characters_in_user_id(self, evaluation_store, sample_evaluation_detail):
        """Test saving evaluation with special characters in user_id."""
        sample_evaluation_detail.input_attributes.user_id = "user@example.com"
        sample_evaluation_detail.input_hash = "2" * 64  # Valid 64-character hash
        
        evaluation_store.save(sample_evaluation_detail)
        retrieved = evaluation_store.get_by_id(str(sample_evaluation_detail.evaluation_id))
        
        assert retrieved is not None
        assert retrieved.input_attributes.user_id == "user@example.com"


class TestEvaluationStoreHealthCheck:
    """Test database health check functionality."""
    
    def test_health_check_success(self, evaluation_store):
        """Test health check returns True for healthy database."""
        assert evaluation_store.health_check() is True
    
    def test_health_check_with_closed_connection(self):
        """Test health check with invalid database."""
        # Create store with invalid database
        try:
            store = EvaluationStore("sqlite:///nonexistent/path/db.sqlite")
            # Health check should fail
            assert store.health_check() is False
        except StorageError:
            # If initialization fails, that's also acceptable
            pass


class TestEvaluationStoreErrorHandling:
    """Test error handling for database failures."""
    
    def test_save_with_invalid_data_type(self, evaluation_store, sample_evaluation_detail):
        """Test that invalid data types are caught."""
        # This should be caught by Pydantic validation before reaching the store,
        # but we test the store's robustness
        sample_evaluation_detail.score = "invalid"  # Should be float
        
        with pytest.raises((StorageError, ValueError, TypeError)):
            evaluation_store.save(sample_evaluation_detail)
    
    def test_get_by_id_with_invalid_uuid_format(self, evaluation_store):
        """Test retrieving with invalid UUID format."""
        # The store should handle this gracefully
        try:
            result = evaluation_store.get_by_id("not-a-valid-uuid")
            # Should return None or raise StorageError
            assert result is None or isinstance(result, type(None))
        except StorageError:
            # Also acceptable to raise StorageError
            pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
