"""FastAPI application for the Decision Engine API."""

import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError as PydanticValidationError

from .api_models import (
    EvaluationRequest,
    EvaluationResponse,
    EvaluationDetail,
    ErrorResponse,
    ErrorDetail,
)
from .config import get_settings
from .database import init_database
from .deduplication_service import DeduplicationService
from .evaluation_store import EvaluationStore, StorageError
from .logging_config import (
    setup_logging,
    get_logger,
    set_correlation_id,
    clear_correlation_id,
    get_correlation_id,
)
from .rule_engine import RuleEngine, EvaluationResult
from .rule_loader import RuleLoader
from .scoring_engine import ScoringEngine

setup_logging()
logger = get_logger(__name__)

# Global instances
rule_engine: Optional[RuleEngine] = None
scoring_engine: Optional[ScoringEngine] = None
evaluation_store: Optional[EvaluationStore] = None
deduplication_service: Optional[DeduplicationService] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown."""
    logger.info("Starting Decision Engine API...")
    settings = get_settings()
    
    try:
        logger.info(f"Initializing database: {settings.database_url}")
        init_database(settings.database_url)
        
        global evaluation_store
        evaluation_store = EvaluationStore(settings.database_url)
        logger.info("Evaluation store initialized")
        
        logger.info(f"Loading rules from: {settings.rules_config_path}")
        rule_loader = RuleLoader()
        rule_config = rule_loader.load_from_file(settings.rules_config_path)
        logger.info(f"Loaded {len(rule_config.rules)} rules (version {rule_config.version})")
        
        # Initialize rule engine
        global rule_engine
        rule_engine = RuleEngine(rule_config)
        logger.info(f"Rule engine initialized with {rule_engine.get_enabled_rules_count()} enabled rules")
        
        # Initialize scoring engine
        global scoring_engine
        scoring_engine = ScoringEngine(rule_config.decision_thresholds)
        logger.info("Scoring engine initialized")
        
        # Initialize deduplication service
        global deduplication_service
        deduplication_service = DeduplicationService(evaluation_store)
        logger.info("Deduplication service initialized")
        
        logger.info("Decision Engine API started successfully")
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}", exc_info=True)
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Decision Engine API...")


# Create FastAPI application
app = FastAPI(
    title="Decision Engine API",
    description="Rule-Based Decision & Scoring Engine for risk assessment and eligibility determination",
    version="1.0.0",
    lifespan=lifespan,
)

# Get settings
settings = get_settings()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """
    Request logging middleware with correlation IDs.
    
    Logs all incoming requests with:
    - Correlation ID for request tracing
    - Request method and path
    - Response status code
    - Request duration
    
    Requirements: 15.6
    """
    # Generate or extract correlation ID
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    set_correlation_id(correlation_id)
    
    # Log request
    logger.info(
        f"Request started: {request.method} {request.url.path}",
        extra={
            "method": request.method,
            "path": request.url.path,
            "correlation_id": correlation_id,
        }
    )
    
    # Process request
    try:
        response = await call_next(request)
        
        # Log response
        logger.info(
            f"Request completed: {request.method} {request.url.path} - {response.status_code}",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "correlation_id": correlation_id,
            }
        )
        
        # Add correlation ID to response headers
        response.headers["X-Correlation-ID"] = correlation_id
        
        return response
        
    except Exception as e:
        logger.error(
            f"Request failed: {request.method} {request.url.path} - {str(e)}",
            exc_info=True,
            extra={
                "method": request.method,
                "path": request.url.path,
                "correlation_id": correlation_id,
            }
        )
        raise
    finally:
        # Clear correlation ID from context
        clear_correlation_id()


@app.exception_handler(PydanticValidationError)
async def validation_exception_handler(request: Request, exc: PydanticValidationError):
    """
    Handle Pydantic validation errors.
    
    Returns HTTP 400 with field-specific error details.
    
    Requirements: 8.7, 12.5
    """
    # Extract field-specific errors
    details = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
        details.append(
            ErrorDetail(
                field=field,
                error=error["msg"]
            )
        )
    
    error_response = ErrorResponse(
        error="validation_error",
        message="Request validation failed",
        details=details,
        timestamp=datetime.utcnow(),
        correlation_id=get_correlation_id()
    )
    
    logger.warning(
        f"Validation error: {len(details)} field(s) failed validation",
        extra={
            "error_count": len(details),
            "fields": [d.field for d in details],
        }
    )
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=error_response.model_dump(mode="json")
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    Handle HTTP exceptions.
    
    Returns consistent error response structure.
    
    Requirements: 12.4, 12.5
    """
    error_response = ErrorResponse(
        error="http_error",
        message=exc.detail,
        details=[],
        timestamp=datetime.utcnow(),
        correlation_id=get_correlation_id()
    )
    
    logger.warning(
        f"HTTP error: {exc.status_code} - {exc.detail}",
        extra={
            "status_code": exc.status_code,
            "detail": exc.detail,
        }
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.model_dump(mode="json")
    )


@app.exception_handler(StorageError)
async def storage_exception_handler(request: Request, exc: StorageError):
    """
    Handle database storage errors.
    
    Returns HTTP 503 when database is unavailable.
    
    Requirements: 7.6, 15.4
    """
    error_response = ErrorResponse(
        error="storage_error",
        message="Database operation failed",
        details=[],
        timestamp=datetime.utcnow(),
        correlation_id=get_correlation_id()
    )
    
    logger.error(
        f"Storage error: {str(exc)}",
        exc_info=True,
        extra={
            "error": str(exc),
        }
    )
    
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content=error_response.model_dump(mode="json")
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Handle all other exceptions.
    
    Returns HTTP 500 with generic error message (no internal details exposed).
    
    Requirements: 8.8, 15.4
    """
    error_response = ErrorResponse(
        error="internal_error",
        message="An internal error occurred",
        details=[],
        timestamp=datetime.utcnow(),
        correlation_id=get_correlation_id()
    )
    
    logger.error(
        f"Internal error: {str(exc)}",
        exc_info=True,
        extra={
            "error_type": type(exc).__name__,
            "error": str(exc),
        }
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response.model_dump(mode="json")
    )


@app.post(
    "/evaluate",
    response_model=EvaluationResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate user attributes",
    description="Evaluate user attributes against business rules and return decision with score and explanation",
    responses={
        200: {
            "description": "Evaluation completed successfully",
            "model": EvaluationResponse,
        },
        400: {
            "description": "Invalid request (validation error)",
            "model": ErrorResponse,
        },
        500: {
            "description": "Internal server error",
            "model": ErrorResponse,
        },
        503: {
            "description": "Service unavailable (database error)",
            "model": ErrorResponse,
        },
    },
)
async def evaluate(request: EvaluationRequest) -> EvaluationResponse:
    """
    Evaluate user attributes against business rules.
    
    This endpoint:
    1. Validates input attributes
    2. Checks for duplicate requests using payload hashing
    3. If duplicate, returns cached result with is_duplicate=true
    4. If new, evaluates using RuleEngine and ScoringEngine
    5. Saves evaluation to database
    6. Returns evaluation response
    
    Requirements:
    - 1.1: POST /evaluate endpoint
    - 1.2: Accept user attributes
    - 1.3: Return decision response
    - 1.4, 1.5: Validation errors return HTTP 400
    - 6.1, 6.3: Idempotent request handling
    """
    logger.info(
        f"Evaluation request received: user_id={request.user_id}",
        extra={
            "user_id": request.user_id,
            "age": request.age,
            "country": request.country,
        }
    )
    
    # Convert request to dictionary for processing
    attributes = request.model_dump()
    
    # Check for duplicate request
    existing_evaluation, input_hash = deduplication_service.handle_request(attributes)
    
    if existing_evaluation:
        # Duplicate request - return cached result
        logger.info(
            f"Duplicate request detected: evaluation_id={existing_evaluation.evaluation_id}",
            extra={
                "evaluation_id": str(existing_evaluation.evaluation_id),
                "user_id": request.user_id,
                "is_duplicate": True,
            }
        )
        
        return EvaluationResponse(
            decision=existing_evaluation.decision,
            score=existing_evaluation.score,
            reasons=existing_evaluation.reasons,
            rules_triggered=existing_evaluation.rules_triggered,
            evaluation_id=existing_evaluation.evaluation_id,
            timestamp=existing_evaluation.timestamp,
            is_duplicate=True,
        )
    
    # New request - perform evaluation
    try:
        # Evaluate rules
        evaluation_result: EvaluationResult = rule_engine.evaluate(attributes)
        
        # Calculate score
        score = scoring_engine.calculate_score(
            evaluation_result.triggered_rules,
            evaluation_result.hard_reject_triggered
        )
        
        # Map score to decision
        decision = scoring_engine.map_score_to_decision(score)
        
        # Create evaluation detail for storage
        evaluation_id = uuid.uuid4()
        timestamp = datetime.utcnow()
        
        evaluation_detail = EvaluationDetail(
            evaluation_id=evaluation_id,
            decision=decision,
            score=score,
            reasons=evaluation_result.reasons,
            rules_triggered=evaluation_result.rules_triggered_ids,
            timestamp=timestamp,
            input_attributes=request,
            input_hash=input_hash,
        )
        
        # Save to database
        evaluation_store.save(evaluation_detail)
        
        logger.info(
            f"Evaluation completed: evaluation_id={evaluation_id}, decision={decision}, score={score:.2f}",
            extra={
                "evaluation_id": str(evaluation_id),
                "user_id": request.user_id,
                "decision": decision,
                "score": score,
                "rules_triggered": evaluation_result.rules_triggered_ids,
                "is_duplicate": False,
            }
        )
        
        # Log triggered rules
        logger.info(
            f"Rules triggered: {', '.join(evaluation_result.rules_triggered_ids) if evaluation_result.rules_triggered_ids else 'none'}",
            extra={
                "evaluation_id": str(evaluation_id),
                "rules_triggered": evaluation_result.rules_triggered_ids,
            }
        )
        
        return EvaluationResponse(
            decision=decision,
            score=score,
            reasons=evaluation_result.reasons,
            rules_triggered=evaluation_result.rules_triggered_ids,
            evaluation_id=evaluation_id,
            timestamp=timestamp,
            is_duplicate=False,
        )
        
    except Exception as e:
        logger.error(
            f"Evaluation failed: {str(e)}",
            exc_info=True,
            extra={
                "user_id": request.user_id,
                "error": str(e),
            }
        )
        raise


@app.get(
    "/evaluations/{evaluation_id}",
    response_model=EvaluationDetail,
    status_code=status.HTTP_200_OK,
    summary="Retrieve evaluation by ID",
    description="Retrieve a past evaluation result by its evaluation_id",
    responses={
        200: {
            "description": "Evaluation found",
            "model": EvaluationDetail,
        },
        400: {
            "description": "Invalid evaluation_id format",
            "model": ErrorResponse,
        },
        404: {
            "description": "Evaluation not found",
            "model": ErrorResponse,
        },
        500: {
            "description": "Internal server error",
            "model": ErrorResponse,
        },
        503: {
            "description": "Service unavailable (database error)",
            "model": ErrorResponse,
        },
    },
)
async def get_evaluation(evaluation_id: str) -> EvaluationDetail:
    """
    Retrieve a past evaluation result by evaluation_id.
    
    This endpoint:
    1. Validates evaluation_id format (UUID)
    2. Retrieves evaluation from database
    3. Returns 404 if not found
    4. Returns EvaluationDetail if found
    
    Requirements:
    - 2.1: GET /evaluations/{evaluation_id} endpoint
    - 2.2: Return 404 if not found
    - 2.3: Validate evaluation_id format
    - 2.4, 2.5: Return complete evaluation result
    """
    logger.info(
        f"Evaluation retrieval request: evaluation_id={evaluation_id}",
        extra={
            "evaluation_id": evaluation_id,
        }
    )
    
    # Validate evaluation_id format (UUID)
    try:
        uuid.UUID(evaluation_id)
    except ValueError:
        logger.warning(
            f"Invalid evaluation_id format: {evaluation_id}",
            extra={
                "evaluation_id": evaluation_id,
            }
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid evaluation_id format: '{evaluation_id}'. Must be a valid UUID."
        )
    
    # Retrieve evaluation from database
    evaluation = evaluation_store.get_by_id(evaluation_id)
    
    if evaluation is None:
        logger.warning(
            f"Evaluation not found: evaluation_id={evaluation_id}",
            extra={
                "evaluation_id": evaluation_id,
            }
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation not found: {evaluation_id}"
        )
    
    logger.info(
        f"Evaluation retrieved: evaluation_id={evaluation_id}, decision={evaluation.decision}",
        extra={
            "evaluation_id": evaluation_id,
            "decision": evaluation.decision,
            "user_id": evaluation.input_attributes.user_id,
        }
    )
    
    return evaluation


@app.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Check if the API and database are healthy",
)
async def health_check():
    """
    Health check endpoint.
    
    Returns:
    - status: "healthy" if all systems operational
    - database: Database connection status
    - rules_loaded: Number of loaded rules
    - version: API version
    """
    # Check database connection
    db_healthy = evaluation_store.health_check() if evaluation_store else False
    
    # Get rules count
    rules_count = rule_engine.get_enabled_rules_count() if rule_engine else 0
    
    # Get rule version
    rule_version = rule_engine.get_rule_version() if rule_engine else "unknown"
    
    health_status = {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected",
        "rules_loaded": rules_count,
        "rule_version": rule_version,
        "version": "1.0.0",
    }
    
    logger.debug(
        f"Health check: {health_status['status']}",
        extra=health_status
    )
    
    if not db_healthy:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=health_status
        )
    
    return health_status
