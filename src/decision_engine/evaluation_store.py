"""
Evaluation store for persisting and retrieving evaluation results.

This module provides the EvaluationStore class that handles all database
operations for evaluation persistence, including saving new evaluations,
retrieving by ID, and deduplication support.
"""

from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from datetime import datetime
import json
import uuid
import logging

from .db_models import Base, EvaluationModel
from .api_models import EvaluationDetail, EvaluationRequest

logger = logging.getLogger(__name__)


class StorageError(Exception):
    """Exception raised when database operations fail."""
    pass


class EvaluationStore:
    """
    Store for persisting and retrieving evaluation results.
    
    This class provides methods to:
    - Save evaluation results to the database
    - Retrieve evaluations by evaluation_id
    - Retrieve evaluations by input_hash (for deduplication)
    - Handle database connection failures gracefully
    
    Requirements:
    - 7.1: Persist evaluation with decision, score, input hash, timestamp, evaluation_id
    - 7.2: Store complete input attributes
    - 7.3: Store list of triggered rules
    - 7.4: Store reasons array explaining the decision
    - 7.6: Handle database connection failures gracefully
    """
    
    def __init__(self, database_url: str):
        """
        Initialize the evaluation store with a database connection.
        
        Args:
            database_url: SQLAlchemy database URL (e.g., "sqlite:///./evaluations.db")
        
        Raises:
            StorageError: If database connection cannot be established
        """
        try:
            # Configure engine based on database type
            # SQLite uses SingletonThreadPool which doesn't support pool_size/max_overflow
            if database_url.startswith("sqlite"):
                self.engine = create_engine(
                    database_url,
                    pool_pre_ping=True,  # Verify connections before using
                    echo=False  # Set to True for SQL debugging
                )
            else:
                # For PostgreSQL and other databases, use QueuePool with connection pooling
                self.engine = create_engine(
                    database_url,
                    pool_size=10,
                    max_overflow=20,
                    pool_pre_ping=True,
                    pool_recycle=3600,
                    echo=False
                )
            
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            logger.info(f"Database connection established: {database_url}")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise StorageError(f"Failed to connect to database: {e}")
    
    def _get_session(self) -> Session:
        """
        Get a new database session.
        
        Returns:
            SQLAlchemy session
        """
        return self.SessionLocal()
    
    def save(self, evaluation_detail: EvaluationDetail) -> None:
        """
        Save an evaluation result to the database.
        
        Args:
            evaluation_detail: Complete evaluation result to persist
        
        Raises:
            StorageError: If database operation fails
        
        Requirements:
        - 7.1: Persist evaluation with all required fields
        - 7.2: Store complete input attributes
        - 7.3: Store list of triggered rules
        - 7.4: Store reasons array
        - 7.6: Handle database failures gracefully
        """
        session = self._get_session()
        try:
            # Create database model from evaluation detail
            evaluation_model = EvaluationModel(
                evaluation_id=str(evaluation_detail.evaluation_id),
                input_hash=evaluation_detail.input_hash,
                user_id=evaluation_detail.input_attributes.user_id,
                decision=evaluation_detail.decision,
                score=evaluation_detail.score,
                timestamp=evaluation_detail.timestamp.isoformat(),
                input_attributes=json.dumps(evaluation_detail.input_attributes.model_dump()),
                rules_triggered=json.dumps(evaluation_detail.rules_triggered),
                reasons=json.dumps(evaluation_detail.reasons),
                created_at=datetime.utcnow().isoformat()
            )
            
            session.add(evaluation_model)
            session.commit()
            
            logger.info(
                f"Saved evaluation: evaluation_id={evaluation_detail.evaluation_id}, "
                f"user_id={evaluation_detail.input_attributes.user_id}, "
                f"decision={evaluation_detail.decision}"
            )
        except IntegrityError as e:
            session.rollback()
            logger.warning(
                f"Integrity error saving evaluation (likely duplicate): {e}"
            )
            # This is expected for duplicate input_hash, not necessarily an error
            raise StorageError(f"Duplicate evaluation detected: {e}")
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f"Database error saving evaluation: {e}")
            raise StorageError(f"Failed to save evaluation: {e}")
        except Exception as e:
            session.rollback()
            logger.error(f"Unexpected error saving evaluation: {e}")
            raise StorageError(f"Failed to save evaluation: {e}")
        finally:
            session.close()
    
    def get_by_id(self, evaluation_id: str) -> Optional[EvaluationDetail]:
        """
        Retrieve an evaluation by its evaluation_id.
        
        Args:
            evaluation_id: UUID string of the evaluation to retrieve
        
        Returns:
            EvaluationDetail if found, None otherwise
        
        Raises:
            StorageError: If database operation fails
        
        Requirements:
        - 2.1: Retrieve complete evaluation result by evaluation_id
        - 7.6: Handle database failures gracefully
        """
        session = self._get_session()
        try:
            evaluation_model = session.query(EvaluationModel).filter(
                EvaluationModel.evaluation_id == evaluation_id
            ).first()
            
            if evaluation_model is None:
                logger.debug(f"Evaluation not found: evaluation_id={evaluation_id}")
                return None
            
            # Convert database model to API model
            evaluation_detail = self._model_to_detail(evaluation_model)
            
            logger.debug(f"Retrieved evaluation: evaluation_id={evaluation_id}")
            return evaluation_detail
            
        except SQLAlchemyError as e:
            logger.error(f"Database error retrieving evaluation by ID: {e}")
            raise StorageError(f"Failed to retrieve evaluation: {e}")
        except Exception as e:
            logger.error(f"Unexpected error retrieving evaluation by ID: {e}")
            raise StorageError(f"Failed to retrieve evaluation: {e}")
        finally:
            session.close()
    
    def get_by_input_hash(self, input_hash: str) -> Optional[EvaluationDetail]:
        """
        Retrieve an evaluation by its input hash (for deduplication).
        
        Args:
            input_hash: SHA-256 hash of input attributes
        
        Returns:
            EvaluationDetail if found, None otherwise
        
        Raises:
            StorageError: If database operation fails
        
        Requirements:
        - 6.2: Support deduplication using input hash
        - 7.6: Handle database failures gracefully
        """
        session = self._get_session()
        try:
            evaluation_model = session.query(EvaluationModel).filter(
                EvaluationModel.input_hash == input_hash
            ).first()
            
            if evaluation_model is None:
                logger.debug(f"No evaluation found for input_hash={input_hash[:16]}...")
                return None
            
            # Convert database model to API model
            evaluation_detail = self._model_to_detail(evaluation_model)
            
            logger.debug(
                f"Retrieved evaluation by hash: evaluation_id={evaluation_detail.evaluation_id}, "
                f"input_hash={input_hash[:16]}..."
            )
            return evaluation_detail
            
        except SQLAlchemyError as e:
            logger.error(f"Database error retrieving evaluation by hash: {e}")
            raise StorageError(f"Failed to retrieve evaluation: {e}")
        except Exception as e:
            logger.error(f"Unexpected error retrieving evaluation by hash: {e}")
            raise StorageError(f"Failed to retrieve evaluation: {e}")
        finally:
            session.close()
    
    def _model_to_detail(self, model: EvaluationModel) -> EvaluationDetail:
        """
        Convert database model to API model.
        
        Args:
            model: SQLAlchemy EvaluationModel instance
        
        Returns:
            EvaluationDetail API model
        """
        # Parse JSON fields
        input_attributes_dict = json.loads(model.input_attributes)
        rules_triggered = json.loads(model.rules_triggered)
        reasons = json.loads(model.reasons)
        
        # Create EvaluationRequest from stored attributes
        input_attributes = EvaluationRequest(**input_attributes_dict)
        
        # Parse timestamp
        timestamp = datetime.fromisoformat(model.timestamp)
        
        # Create EvaluationDetail
        return EvaluationDetail(
            evaluation_id=uuid.UUID(model.evaluation_id),
            decision=model.decision,
            score=model.score,
            reasons=reasons,
            rules_triggered=rules_triggered,
            timestamp=timestamp,
            input_attributes=input_attributes,
            input_hash=model.input_hash
        )
    
    def health_check(self) -> bool:
        """
        Check if database connection is healthy.
        
        Returns:
            True if database is accessible, False otherwise
        """
        from sqlalchemy import text
        session = self._get_session()
        try:
            # Simple query to test connection
            session.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
        finally:
            session.close()
