# Design Decisions & Implementation Notes

## Overview

I built this as a layered system - API layer (FastAPI) handles requests, business logic does the rule evaluation and scoring, and SQLite stores everything. Rules are configured in JSON so they can be changed without touching code.

The main goal was to make it deterministic and secure. Same input should always give the same output, and we can't use eval() because that's a security nightmare.

## Why simpleeval Instead of eval()

This was the most important security decision. Python's eval() can execute arbitrary code - someone could pass in `__import__('os').system('rm -rf /')` and wreck everything. 

I used the simpleeval library instead. It only allows safe operations like comparisons, arithmetic, and boolean logic. No function calls, no imports, no file access. This lets us have flexible rule conditions like `age >= 18 and country in ['US', 'CA']` without the security risk.

## Determinism

Business decisions need to be reproducible. If you evaluate the same user twice, you should get the same answer. To guarantee this:

- Rules are sorted alphabetically by ID before evaluation
- SHA-256 hashing for payload fingerprints (deterministic)
- No random numbers or timestamps in the decision logic

This is critical for auditing and debugging. If a user complains about a decision, we can reproduce exactly what happened.

## Idempotency

Network issues cause duplicate requests all the time. Without idempotency, the same user could get different decisions if rules changed between requests, or we'd have duplicate records in the database.

I hash the request payload (SHA-256) and check if we've seen it before. If yes, return the cached result with `is_duplicate: true`. This way the user always gets the same answer for the same input, even if they retry.

## Scoring System

Different rules have different importance, so I used weighted scoring. Each rule has a weight (0.0 to 1.0), and we sum up the weights of triggered rules to get a final score.

Hard reject rules (like KYC verification or age minimum) override everything by forcing the score to 0.0. These are regulatory requirements that can't be bypassed no matter what other positive signals exist.

The three-tier decision model (APPROVE/REJECT/REVIEW) came from the realization that not everything is black and white. The REVIEW category catches borderline cases that need human judgment. This reduces false positives and false negatives.

Thresholds:
- APPROVE: score >= 0.7
- REJECT: score <= 0.3  
- REVIEW: 0.3 < score < 0.7

## Database Design

I store everything about each evaluation: input attributes, hash, timestamp, decision, score, reasons, and which rules triggered. This gives us a complete audit trail.

The hash column enables deduplication. Input attributes let us reproduce the evaluation. Timestamp tracks when it happened. This is all stuff you'd need for compliance or debugging.

SQLite is fine for now, but the SQLAlchemy ORM makes it easy to switch to PostgreSQL later if needed.

## Configuration-Driven Rules

Rules are in JSON instead of hardcoded in Python. This means:
- Business people can modify rules without deploying code
- Rules can be version controlled separately
- Easy to A/B test different rule sets
- Clear separation between business logic and code

The RuleLoader validates everything at startup, so bad rules get caught before they cause problems in production.

## Error Handling

API errors return structured responses with field-level details. Validation errors tell you exactly which field failed and why. HTTP status codes follow REST conventions (400 for bad request, 404 for not found, 500 for server error, 503 for database issues).

Correlation IDs in every request/response make it easy to trace a request through the logs. Internal errors don't expose sensitive details to the client.

## Technology Choices

**FastAPI** - Modern, fast, automatic OpenAPI docs, great type validation with Pydantic

**SQLAlchemy** - Standard ORM, works with multiple databases, easy to migrate from SQLite to PostgreSQL

**Pydantic v2** - Robust validation, clear error messages, automatic JSON serialization

**simpleeval** - Lightweight, secure, no dependencies

These are all battle-tested libraries that prioritize developer productivity and type safety.

## Trade-offs and Limitations

**Current limitations:**

1. Rules are evaluated sequentially. For really high throughput, you'd want parallel evaluation or caching.

2. Rules are loaded at startup. If you change them, you need to restart the server. Could add hot-reload but didn't seem necessary yet.

3. SQLite is fine for moderate load but you'd want PostgreSQL with connection pooling for production scale.

4. No rule versioning - all evaluations use the current rules. Ideally you'd store which rule version was used with each evaluation for historical accuracy.

**Design trade-offs:**

Simplicity vs flexibility - I favored simplicity. More complex scenarios (rule dependencies, conditional weights) would need architectural changes.

Performance vs auditability - Storing complete evaluation details uses more storage but gives you a full audit trail. I chose auditability.

Configuration vs code - JSON rules are less powerful than Python code but much safer and easier to manage.

## What I'd Add Next

If I had more time:

1. Rule versioning - track which rules were used for each evaluation
2. Rule dependencies - let rules depend on other rules  
3. Dynamic thresholds - vary thresholds by user segment
4. Caching layer - for frequently evaluated attributes
5. Metrics - track rule trigger rates, decision distribution, latency

## Testing

I wrote tests at multiple levels:

- Unit tests for individual components (rule engine, scoring, validation)
- Integration tests for component interactions (API + database, rule loading)
- Property-based tests with Hypothesis to verify invariants
- API tests for the complete request/response cycle

This catches bugs at every level while keeping tests fast.
