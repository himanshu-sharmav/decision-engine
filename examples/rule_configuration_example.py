"""
Example demonstrating the use of rule configuration Pydantic models.

This example shows how to:
1. Create rule configurations programmatically
2. Load configurations from JSON
3. Validate configurations
4. Handle validation errors
"""

import json
from pydantic import ValidationError

from decision_engine.rule_models import Rule, DecisionThresholds, RuleConfiguration


def example_1_create_rule_programmatically():
    """Example 1: Create a rule programmatically."""
    print("=" * 60)
    print("Example 1: Creating a rule programmatically")
    print("=" * 60)
    
    rule = Rule(
        rule_id="kyc_required",
        description="KYC verification is required",
        condition="kyc_verified == False",
        weight=0.0,
        hard_reject=True,
        enabled=True
    )
    
    print(f"Rule ID: {rule.rule_id}")
    print(f"Description: {rule.description}")
    print(f"Condition: {rule.condition}")
    print(f"Weight: {rule.weight}")
    print(f"Hard Reject: {rule.hard_reject}")
    print(f"Enabled: {rule.enabled}")
    print()


def example_2_create_configuration():
    """Example 2: Create a complete rule configuration."""
    print("=" * 60)
    print("Example 2: Creating a complete rule configuration")
    print("=" * 60)
    
    config = RuleConfiguration(
        version="1.0",
        rules=[
            Rule(
                rule_id="kyc_required",
                description="KYC verification is required",
                condition="kyc_verified == False",
                weight=0.0,
                hard_reject=True
            ),
            Rule(
                rule_id="account_maturity",
                description="Account is mature (90+ days)",
                condition="account_age_days >= 90",
                weight=0.3
            ),
            Rule(
                rule_id="high_volume",
                description="High monthly transaction volume",
                condition="monthly_volume >= 10000",
                weight=0.2
            )
        ],
        decision_thresholds=DecisionThresholds(
            approve_threshold=0.7,
            reject_threshold=0.3,
            default_score=0.5
        )
    )
    
    print(f"Configuration Version: {config.version}")
    print(f"Number of Rules: {len(config.rules)}")
    print(f"Approve Threshold: {config.decision_thresholds.approve_threshold}")
    print(f"Reject Threshold: {config.decision_thresholds.reject_threshold}")
    print(f"Default Score: {config.decision_thresholds.default_score}")
    print()
    
    # Print all rules
    print("Rules:")
    for rule in config.rules:
        print(f"  - {rule.rule_id}: {rule.description} (weight={rule.weight})")
    print()


def example_3_load_from_json():
    """Example 3: Load configuration from JSON."""
    print("=" * 60)
    print("Example 3: Loading configuration from JSON")
    print("=" * 60)
    
    json_str = """
    {
        "version": "1.0",
        "rules": [
            {
                "rule_id": "age_minimum",
                "description": "User must be at least 18 years old",
                "condition": "age < 18",
                "weight": 0.0,
                "hard_reject": true
            },
            {
                "rule_id": "trusted_country",
                "description": "User from trusted country",
                "condition": "country in ['US', 'GB', 'CA', 'AU']",
                "weight": 0.15
            }
        ],
        "decision_thresholds": {
            "approve_threshold": 0.7,
            "reject_threshold": 0.3,
            "default_score": 0.5
        }
    }
    """
    
    json_data = json.loads(json_str)
    config = RuleConfiguration(**json_data)
    
    print(f"Loaded configuration version: {config.version}")
    print(f"Number of rules: {len(config.rules)}")
    print()
    
    # Print rules
    for rule in config.rules:
        print(f"Rule: {rule.rule_id}")
        print(f"  Description: {rule.description}")
        print(f"  Condition: {rule.condition}")
        print(f"  Weight: {rule.weight}")
        print(f"  Hard Reject: {rule.hard_reject}")
        print()


def example_4_validation_errors():
    """Example 4: Handling validation errors."""
    print("=" * 60)
    print("Example 4: Handling validation errors")
    print("=" * 60)
    
    # Example 4a: Invalid weight
    print("4a. Attempting to create rule with invalid weight (1.5)...")
    try:
        Rule(
            rule_id="invalid_weight",
            description="Rule with invalid weight",
            condition="age >= 18",
            weight=1.5  # Invalid: must be in [0, 1]
        )
    except ValidationError as e:
        print(f"✗ Validation Error: {e.error_count()} error(s)")
        for error in e.errors():
            print(f"  - Field: {error['loc'][0]}, Error: {error['msg']}")
    print()
    
    # Example 4b: Invalid rule_id pattern
    print("4b. Attempting to create rule with invalid rule_id pattern...")
    try:
        Rule(
            rule_id="Invalid-Rule-ID",  # Invalid: must be snake_case
            description="Rule with invalid ID",
            condition="age >= 18",
            weight=0.5
        )
    except ValidationError as e:
        print(f"✗ Validation Error: {e.error_count()} error(s)")
        for error in e.errors():
            print(f"  - Field: {error['loc'][0]}, Error: {error['msg']}")
    print()
    
    # Example 4c: Duplicate rule_ids
    print("4c. Attempting to create configuration with duplicate rule_ids...")
    try:
        RuleConfiguration(
            version="1.0",
            rules=[
                Rule(
                    rule_id="duplicate_rule",
                    description="First rule",
                    condition="age >= 18",
                    weight=0.5
                ),
                Rule(
                    rule_id="duplicate_rule",  # Duplicate!
                    description="Second rule",
                    condition="country == 'US'",
                    weight=0.3
                )
            ]
        )
    except ValidationError as e:
        print(f"✗ Validation Error: {e.error_count()} error(s)")
        for error in e.errors():
            print(f"  - Field: {error['loc'][0]}, Error: {error['msg']}")
    print()
    
    # Example 4d: Invalid threshold order
    print("4d. Attempting to create thresholds with reject > approve...")
    try:
        DecisionThresholds(
            approve_threshold=0.3,
            reject_threshold=0.7  # Invalid: must be <= approve_threshold
        )
    except ValidationError as e:
        print(f"✗ Validation Error: {e.error_count()} error(s)")
        for error in e.errors():
            print(f"  - Field: {error['loc'][0]}, Error: {error['msg']}")
    print()


def example_5_json_serialization():
    """Example 5: JSON serialization and deserialization."""
    print("=" * 60)
    print("Example 5: JSON serialization and deserialization")
    print("=" * 60)
    
    # Create configuration
    config = RuleConfiguration(
        version="1.0",
        rules=[
            Rule(
                rule_id="test_rule",
                description="Test rule",
                condition="age >= 18",
                weight=0.5
            )
        ]
    )
    
    # Serialize to JSON
    json_data = config.model_dump()
    json_str = json.dumps(json_data, indent=2)
    
    print("Serialized configuration:")
    print(json_str)
    print()
    
    # Deserialize back
    loaded_data = json.loads(json_str)
    loaded_config = RuleConfiguration(**loaded_data)
    
    print("Deserialized configuration:")
    print(f"  Version: {loaded_config.version}")
    print(f"  Rules: {len(loaded_config.rules)}")
    print(f"  First rule ID: {loaded_config.rules[0].rule_id}")
    print()


def main():
    """Run all examples."""
    example_1_create_rule_programmatically()
    example_2_create_configuration()
    example_3_load_from_json()
    example_4_validation_errors()
    example_5_json_serialization()
    
    print("=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
