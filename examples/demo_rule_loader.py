"""
Demonstration of RuleLoader functionality.

This script shows how to use the RuleLoader to load and validate
rule configurations from JSON files.
"""

from pathlib import Path
from decision_engine import RuleLoader, RuleConfigurationError


def main():
    """Demonstrate RuleLoader functionality."""
    print("=" * 60)
    print("RuleLoader Demonstration")
    print("=" * 60)
    print()
    
    # Initialize the loader
    loader = RuleLoader()
    print("✓ RuleLoader initialized")
    print()
    
    # Load the sample configuration
    config_path = Path("config/rules.json")
    
    if not config_path.exists():
        print(f"✗ Configuration file not found: {config_path}")
        return
    
    try:
        print(f"Loading configuration from: {config_path}")
        config = loader.load_from_file(config_path)
        print("✓ Configuration loaded successfully")
        print()
        
        # Display configuration details
        print(f"Configuration Version: {config.version}")
        print(f"Number of Rules: {len(config.rules)}")
        print()
        
        # Display decision thresholds
        print("Decision Thresholds:")
        print(f"  - Approve: >= {config.decision_thresholds.approve_threshold}")
        print(f"  - Reject:  <= {config.decision_thresholds.reject_threshold}")
        print(f"  - Default Score: {config.decision_thresholds.default_score}")
        print()
        
        # Display rules
        print("Rules:")
        print("-" * 60)
        
        for i, rule in enumerate(config.rules, 1):
            print(f"\n{i}. {rule.rule_id}")
            print(f"   Description: {rule.description}")
            print(f"   Condition: {rule.condition}")
            print(f"   Weight: {rule.weight}")
            print(f"   Hard Reject: {rule.hard_reject}")
            print(f"   Enabled: {rule.enabled}")
        
        print()
        print("-" * 60)
        
        # Count rule types
        enabled_rules = [r for r in config.rules if r.enabled]
        hard_reject_rules = [r for r in config.rules if r.hard_reject]
        weighted_rules = [r for r in config.rules if r.weight > 0]
        
        print()
        print("Summary:")
        print(f"  - Total Rules: {len(config.rules)}")
        print(f"  - Enabled Rules: {len(enabled_rules)}")
        print(f"  - Hard Reject Rules: {len(hard_reject_rules)}")
        print(f"  - Weighted Rules: {len(weighted_rules)}")
        print()
        
        # Validate all rules
        print("Validating all rule expressions...")
        all_valid = True
        for rule in config.rules:
            try:
                loader.validate_rule(rule)
            except RuleConfigurationError as e:
                print(f"✗ Rule '{rule.rule_id}' validation failed: {e}")
                all_valid = False
        
        if all_valid:
            print("✓ All rule expressions are valid and safe")
        
        print()
        print("=" * 60)
        print("Demonstration complete!")
        print("=" * 60)
        
    except RuleConfigurationError as e:
        print(f"✗ Failed to load configuration: {e}")
        return


if __name__ == "__main__":
    main()
