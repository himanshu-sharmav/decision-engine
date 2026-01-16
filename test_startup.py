"""
Test script to verify application startup sequence.

This script tests that:
1. Database connection can be initialized
2. Rule configuration can be loaded
3. Rules are validated at startup
4. All services are properly initialized
"""

import sys
import os
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from decision_engine.config import get_settings
from decision_engine.database import init_database
from decision_engine.rule_loader import RuleLoader
from decision_engine.rule_engine import RuleEngine
from decision_engine.scoring_engine import ScoringEngine
from decision_engine.evaluation_store import EvaluationStore
from decision_engine.deduplication_service import DeduplicationService

def test_startup():
    """Test the complete startup sequence."""
    print("=" * 60)
    print("Testing Decision Engine Startup Sequence")
    print("=" * 60)
    
    # Step 1: Load settings
    print("\n1. Loading settings...")
    settings = get_settings()
    print(f"   ✓ Environment: {settings.environment}")
    print(f"   ✓ Database URL: {settings.database_url}")
    print(f"   ✓ Rules config: {settings.rules_config_path}")
    print(f"   ✓ Log level: {settings.log_level}")
    
    # Step 2: Initialize database
    print("\n2. Initializing database...")
    try:
        init_database(settings.database_url)
        print(f"   ✓ Database initialized successfully")
    except Exception as e:
        print(f"   ✗ Database initialization failed: {e}")
        return False
    
    # Step 3: Load rule configuration
    print("\n3. Loading rule configuration...")
    try:
        rule_loader = RuleLoader()
        rule_config = rule_loader.load_from_file(settings.rules_config_path)
        print(f"   ✓ Loaded {len(rule_config.rules)} rules")
        print(f"   ✓ Rule version: {rule_config.version}")
        
        # List rules
        enabled_rules = [r for r in rule_config.rules if r.enabled]
        print(f"   ✓ Enabled rules: {len(enabled_rules)}")
        for rule in enabled_rules:
            hard_reject_marker = " [HARD REJECT]" if rule.hard_reject else ""
            print(f"     - {rule.rule_id}: {rule.description}{hard_reject_marker}")
    except Exception as e:
        print(f"   ✗ Rule loading failed: {e}")
        return False
    
    # Step 4: Validate rules
    print("\n4. Validating rules...")
    try:
        # Rules are already validated during load_from_file
        print(f"   ✓ All rules validated successfully")
        print(f"   ✓ Decision thresholds:")
        print(f"     - Approve: >= {rule_config.decision_thresholds.approve_threshold}")
        print(f"     - Reject: <= {rule_config.decision_thresholds.reject_threshold}")
        print(f"     - Default score: {rule_config.decision_thresholds.default_score}")
    except Exception as e:
        print(f"   ✗ Rule validation failed: {e}")
        return False
    
    # Step 5: Initialize rule engine
    print("\n5. Initializing rule engine...")
    try:
        rule_engine = RuleEngine(rule_config)
        print(f"   ✓ Rule engine initialized")
        print(f"   ✓ Enabled rules count: {rule_engine.get_enabled_rules_count()}")
    except Exception as e:
        print(f"   ✗ Rule engine initialization failed: {e}")
        return False
    
    # Step 6: Initialize scoring engine
    print("\n6. Initializing scoring engine...")
    try:
        scoring_engine = ScoringEngine(rule_config.decision_thresholds)
        print(f"   ✓ Scoring engine initialized")
    except Exception as e:
        print(f"   ✗ Scoring engine initialization failed: {e}")
        return False
    
    # Step 7: Initialize evaluation store
    print("\n7. Initializing evaluation store...")
    try:
        evaluation_store = EvaluationStore(settings.database_url)
        print(f"   ✓ Evaluation store initialized")
        
        # Test database connection
        if evaluation_store.health_check():
            print(f"   ✓ Database connection healthy")
        else:
            print(f"   ✗ Database connection unhealthy")
            return False
    except Exception as e:
        print(f"   ✗ Evaluation store initialization failed: {e}")
        return False
    
    # Step 8: Initialize deduplication service
    print("\n8. Initializing deduplication service...")
    try:
        deduplication_service = DeduplicationService(evaluation_store)
        print(f"   ✓ Deduplication service initialized")
    except Exception as e:
        print(f"   ✗ Deduplication service initialization failed: {e}")
        return False
    
    # Step 9: Test a simple evaluation
    print("\n9. Testing evaluation flow...")
    try:
        test_attributes = {
            "user_id": "test_user_001",
            "age": 25,
            "country": "US",
            "account_age_days": 365,
            "monthly_volume": 50000.0,
            "kyc_verified": True
        }
        
        # Evaluate
        result = rule_engine.evaluate(test_attributes)
        score = scoring_engine.calculate_score(
            result.triggered_rules,
            result.hard_reject_triggered
        )
        decision = scoring_engine.map_score_to_decision(score)
        
        print(f"   ✓ Test evaluation completed")
        print(f"     - Decision: {decision}")
        print(f"     - Score: {score:.2f}")
        print(f"     - Rules triggered: {', '.join(result.rules_triggered_ids) if result.rules_triggered_ids else 'none'}")
    except Exception as e:
        print(f"   ✗ Evaluation test failed: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("✓ All startup checks passed!")
    print("=" * 60)
    print("\nThe application is ready to start.")
    print("Run: python -m decision_engine.main")
    print("Or:  uvicorn decision_engine.main:app --reload")
    
    return True

if __name__ == "__main__":
    success = test_startup()
    sys.exit(0 if success else 1)
