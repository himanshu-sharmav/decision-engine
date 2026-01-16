# Decision Engine API

A rule-based decision engine that evaluates user attributes against configurable business rules.

## Features

- Safe rule evaluation using `simpleeval` (no eval/exec)
- Deterministic decisions - same input always produces same output
- Idempotent requests via payload hashing
- SQLite database for evaluation history
- FastAPI with automatic OpenAPI docs

## Quick Start

### Installation

```bash
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
```

### Run the Server

```bash
python -m decision_engine.main
```

API will be available at http://localhost:8000

Interactive API documentation:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Example Requests

#### Evaluate User (APPROVE)

```bash
curl -X POST "http://localhost:8000/evaluate" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_001",
    "age": 35,
    "country": "US",
    "account_age_days": 400,
    "monthly_volume": 50000.0,
    "kyc_verified": true
  }'
```

**Response:**
```json
{
  "decision": "APPROVE",
  "score": 0.9,
  "reasons": [
    "Account is mature (90+ days)",
    "High monthly transaction volume",
    "User from trusted country",
    "Established user with good history"
  ],
  "rules_triggered": ["account_maturity", "high_volume", "trusted_country", "established_user"],
  "evaluation_id": "123e4567-e89b-12d3-a456-426614174000",
  "timestamp": "2024-01-15T10:30:00Z",
  "is_duplicate": false
}
```

#### Evaluate User (REJECT - Hard Reject)

```bash
curl -X POST "http://localhost:8000/evaluate" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_002",
    "age": 30,
    "country": "US",
    "account_age_days": 500,
    "monthly_volume": 100000.0,
    "kyc_verified": false
  }'
```

**Response:**
```json
{
  "decision": "REJECT",
  "score": 0.0,
  "reasons": [
    "Hard rejection rule triggered",
    "KYC verification is required"
  ],
  "rules_triggered": ["kyc_required"],
  "evaluation_id": "223e4567-e89b-12d3-a456-426614174001",
  "timestamp": "2024-01-15T10:31:00Z",
  "is_duplicate": false
}
```

#### Evaluate User (REVIEW)

```bash
curl -X POST "http://localhost:8000/evaluate" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_003",
    "age": 32,
    "country": "US",
    "account_age_days": 45,
    "monthly_volume": 25000.0,
    "kyc_verified": true
  }'
```

**Response:**
```json
{
  "decision": "REVIEW",
  "score": 0.35,
  "reasons": [
    "High monthly transaction volume",
    "User from trusted country"
  ],
  "rules_triggered": ["high_volume", "trusted_country"],
  "evaluation_id": "323e4567-e89b-12d3-a456-426614174002",
  "timestamp": "2024-01-15T10:32:00Z",
  "is_duplicate": false
}
```

#### Retrieve Past Evaluation

```bash
curl -X GET "http://localhost:8000/evaluations/123e4567-e89b-12d3-a456-426614174000"
```

#### Test with Sample Data

```bash
# Run all sample evaluations
python scripts/test_samples.py

# Test specific sample
python scripts/test_samples.py --sample 1
```

## Configuration

Rules are defined in `config/rules.json`:

```json
{
  "version": "1.0",
  "rules": [
    {
      "rule_id": "kyc_required",
      "description": "KYC verification is required",
      "condition": "kyc_verified == False",
      "weight": 0.0,
      "hard_reject": true,
      "enabled": true
    }
  ],
  "decision_thresholds": {
    "approve_threshold": 0.7,
    "reject_threshold": 0.3,
    "default_score": 0.5
  }
}
```

### Environment Variables

Create a `.env` file:

```bash
DATABASE_URL=sqlite:///./evaluations.db
RULES_CONFIG_PATH=./config/rules.json
LOG_LEVEL=INFO
LOG_FORMAT=json
ENVIRONMENT=development
```

## API Endpoints

### POST /evaluate

Evaluate user attributes and return a decision.

**Request:**
- `user_id` (string): User identifier
- `age` (integer): User age (0-150)
- `country` (string): ISO 3166-1 alpha-2 country code
- `account_age_days` (integer): Account age in days
- `monthly_volume` (number): Monthly transaction volume
- `kyc_verified` (boolean): KYC verification status

**Response:**
- `decision`: APPROVE, REJECT, or REVIEW
- `score`: Normalized score (0-1)
- `reasons`: List of explanations
- `rules_triggered`: List of triggered rule IDs
- `evaluation_id`: UUID for this evaluation
- `timestamp`: ISO 8601 timestamp
- `is_duplicate`: Whether this was a duplicate request

### GET /evaluations/{evaluation_id}

Retrieve a past evaluation by ID.

### GET /health

Health check endpoint.

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=decision_engine

# Run specific tests
pytest tests/unit/test_rule_engine.py -v
```

## Project Structure

```
src/decision_engine/
├── main.py              # Entry point
├── app.py               # FastAPI application
├── rule_engine.py       # Rule evaluation logic
├── scoring_engine.py    # Scoring and decision mapping
├── expression_evaluator.py  # Safe expression evaluation
├── api_models.py        # Pydantic models
├── rule_models.py       # Rule configuration models
├── db_models.py         # Database models
├── evaluation_store.py  # Database operations
├── deduplication_service.py  # Duplicate detection
└── config.py            # Configuration management
```

## How It Works

1. Client sends evaluation request
2. System checks for duplicates using SHA-256 hash
3. If duplicate, return cached result
4. If new:
   - Evaluate rules against user attributes
   - Calculate weighted score
   - Map score to decision (APPROVE/REJECT/REVIEW)
   - Store evaluation in database
   - Return response

## Decision Logic

- **APPROVE**: Score >= 0.7
- **REJECT**: Score <= 0.3 or hard reject rule triggered
- **REVIEW**: 0.3 < Score < 0.7

Hard reject rules override all other rules and force score to 0.0.

## Development

```bash
# Format code
black src/ tests/

# Lint
ruff check src/ tests/

# Run tests
pytest
```

## License

[Add license]
