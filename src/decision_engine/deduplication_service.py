"""
Deduplication service for detecting duplicate evaluation requests.

This module provides functionality to compute deterministic hashes of input
payloads and detect duplicate evaluation requests using those hashes.

The deduplication strategy uses SHA-256 hashing of sorted JSON payloads to
ensure identical inputs always produce identical hashes, enabling idempotent
request handling.

Validates: Requirements 6.2
"""

import hashlib
import json
from typing import Optional, Protocol
from .api_models import EvaluationDetail


class IEvaluationStore(Protocol):
    """
    Protocol defining the interface for evaluation storage.
    
    This protocol allows the DeduplicationService to query for existing
    evaluations without depending on a concrete implementation.
    """
    
    def get_by_input_hash(self, input_hash: str) -> Optional[EvaluationDetail]:
        """
        Retrieve evaluation by input hash.
        
        Args:
            input_hash: SHA-256 hash of input attributes
            
        Returns:
            EvaluationDetail if found, None otherwise
        """
        ...


class DeduplicationService:
    """
    Service for detecting duplicate evaluation requests.
    
    This service computes deterministic SHA-256 hashes of input attributes
    and checks for existing evaluations with the same hash to implement
    idempotent request handling.
    
    The hashing process:
    1. Sort dictionary keys for deterministic ordering
    2. Serialize to JSON with sorted keys
    3. Compute SHA-256 hash of the serialized JSON
    
    This ensures that identical inputs always produce identical hashes,
    regardless of the order in which fields are provided.
    
    Attributes:
        store: Evaluation storage interface for querying existing evaluations
    
    Validates: Requirements 6.2
    """
    
    def __init__(self, store: IEvaluationStore):
        """
        Initialize the deduplication service.
        
        Args:
            store: Evaluation storage interface for querying existing evaluations
        """
        self.store = store
    
    def compute_hash(self, attributes: dict) -> str:
        """
        Compute deterministic SHA-256 hash of input attributes.
        
        The hash is computed by:
        1. Sorting dictionary keys alphabetically for deterministic ordering
        2. Serializing to JSON with sorted keys and no whitespace
        3. Encoding to UTF-8 bytes
        4. Computing SHA-256 hash
        5. Returning hexadecimal digest
        
        This ensures that:
        - Identical inputs always produce identical hashes
        - Key order doesn't affect the hash
        - The hash is deterministic and reproducible
        
        Args:
            attributes: Dictionary of user attributes to hash
            
        Returns:
            64-character hexadecimal SHA-256 hash string
            
        Example:
            >>> service = DeduplicationService(store)
            >>> attrs = {"user_id": "user_001", "age": 25, "country": "US"}
            >>> hash1 = service.compute_hash(attrs)
            >>> hash2 = service.compute_hash(attrs)
            >>> hash1 == hash2
            True
            >>> len(hash1)
            64
        
        Validates: Requirements 6.2
        """
        # Sort keys for deterministic serialization
        # Use separators to minimize whitespace for consistent hashing
        sorted_json = json.dumps(
            attributes,
            sort_keys=True,
            separators=(',', ':'),
            ensure_ascii=True
        )
        
        # Encode to UTF-8 bytes and compute SHA-256 hash
        hash_obj = hashlib.sha256(sorted_json.encode('utf-8'))
        
        # Return hexadecimal digest (64 characters)
        return hash_obj.hexdigest()
    
    def check_duplicate(self, input_hash: str) -> Optional[EvaluationDetail]:
        """
        Check if evaluation with this input hash already exists.
        
        Queries the evaluation store to find an existing evaluation with
        the same input hash. If found, this indicates a duplicate request.
        
        Args:
            input_hash: SHA-256 hash of input attributes
            
        Returns:
            EvaluationDetail if duplicate found, None if new request
            
        Example:
            >>> service = DeduplicationService(store)
            >>> hash_value = "a1b2c3..."
            >>> existing = service.check_duplicate(hash_value)
            >>> if existing:
            ...     print(f"Duplicate found: {existing.evaluation_id}")
            ... else:
            ...     print("New request")
        
        Validates: Requirements 6.1, 6.3
        """
        return self.store.get_by_input_hash(input_hash)
    
    def handle_request(
        self,
        attributes: dict
    ) -> tuple[Optional[EvaluationDetail], str]:
        """
        Handle deduplication check for incoming request.
        
        This is the main entry point for deduplication logic. It:
        1. Computes the hash of the input attributes
        2. Checks if an evaluation with this hash already exists
        3. Returns the existing evaluation (if duplicate) or None (if new)
        
        The returned tuple contains:
        - existing_evaluation: EvaluationDetail if duplicate, None if new
        - input_hash: The computed hash (needed for storing new evaluations)
        
        Args:
            attributes: Dictionary of user attributes to evaluate
            
        Returns:
            Tuple of (existing_evaluation, input_hash)
            - existing_evaluation: EvaluationDetail if duplicate found, None otherwise
            - input_hash: SHA-256 hash of the input attributes
            
        Example:
            >>> service = DeduplicationService(store)
            >>> attrs = {"user_id": "user_001", "age": 25, "country": "US"}
            >>> existing, hash_value = service.handle_request(attrs)
            >>> if existing:
            ...     # Return cached result
            ...     return existing
            ... else:
            ...     # Proceed with new evaluation
            ...     result = evaluate(attrs)
            ...     store.save(result, hash_value)
        
        Validates: Requirements 6.1, 6.2, 6.3
        """
        # Compute deterministic hash of input attributes
        input_hash = self.compute_hash(attributes)
        
        # Check if evaluation with this hash already exists
        existing = self.check_duplicate(input_hash)
        
        return existing, input_hash
