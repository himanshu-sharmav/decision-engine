"""
Rule loader for loading and validating rule configurations.

This module provides functionality to load rule configurations from JSON files
and validate them using the SafeExpressionEvaluator.
"""

import json
from pathlib import Path
from typing import Union

from .rule_models import RuleConfiguration, Rule
from .expression_evaluator import SafeExpressionEvaluator, EvaluationError


class RuleConfigurationError(Exception):
    """Exception raised when rule configuration is invalid."""
    pass


class RuleLoader:
    """
    Loads and validates rule configurations from JSON files.
    
    This class handles:
    - Loading rule configurations from JSON files
    - Validating rule syntax using SafeExpressionEvaluator
    - Providing detailed error messages for invalid configurations
    
    Example:
        loader = RuleLoader()
        config = loader.load_from_file("config/rules.json")
        # Returns: RuleConfiguration object with validated rules
    """
    
    def __init__(self):
        """Initialize the rule loader with a SafeExpressionEvaluator."""
        self.evaluator = SafeExpressionEvaluator()
    
    def load_from_file(self, file_path: Union[str, Path]) -> RuleConfiguration:
        """
        Load and validate rule configuration from a JSON file.
        
        Args:
            file_path: Path to the JSON configuration file
        
        Returns:
            Validated RuleConfiguration object
        
        Raises:
            RuleConfigurationError: If the file cannot be read, parsed, or validated
        
        Example:
            loader = RuleLoader()
            config = loader.load_from_file("config/rules.json")
        """
        file_path = Path(file_path)
        
        # Check if file exists
        if not file_path.exists():
            raise RuleConfigurationError(
                f"Rule configuration file not found: {file_path}"
            )
        
        # Check if file is readable
        if not file_path.is_file():
            raise RuleConfigurationError(
                f"Rule configuration path is not a file: {file_path}"
            )
        
        try:
            # Read and parse JSON file
            with open(file_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
        except json.JSONDecodeError as e:
            raise RuleConfigurationError(
                f"Invalid JSON in rule configuration file: {e}"
            )
        except IOError as e:
            raise RuleConfigurationError(
                f"Failed to read rule configuration file: {e}"
            )
        
        # Parse and validate using Pydantic
        try:
            config = RuleConfiguration(**config_data)
        except Exception as e:
            raise RuleConfigurationError(
                f"Invalid rule configuration structure: {e}"
            )
        
        # Validate rule expressions
        self._validate_rule_expressions(config)
        
        return config
    
    def load_from_dict(self, config_data: dict) -> RuleConfiguration:
        """
        Load and validate rule configuration from a dictionary.
        
        Args:
            config_data: Dictionary containing rule configuration
        
        Returns:
            Validated RuleConfiguration object
        
        Raises:
            RuleConfigurationError: If the configuration is invalid
        
        Example:
            loader = RuleLoader()
            config = loader.load_from_dict({
                "version": "1.0",
                "rules": [...],
                "decision_thresholds": {...}
            })
        """
        if not isinstance(config_data, dict):
            raise RuleConfigurationError(
                "Configuration data must be a dictionary"
            )
        
        # Parse and validate using Pydantic
        try:
            config = RuleConfiguration(**config_data)
        except Exception as e:
            raise RuleConfigurationError(
                f"Invalid rule configuration structure: {e}"
            )
        
        # Validate rule expressions
        self._validate_rule_expressions(config)
        
        return config
    
    def _validate_rule_expressions(self, config: RuleConfiguration) -> None:
        """
        Validate all rule expressions for syntax and safety.
        
        Args:
            config: The rule configuration to validate
        
        Raises:
            RuleConfigurationError: If any rule expression is invalid or unsafe
        """
        errors = []
        
        for rule in config.rules:
            try:
                # Validate the expression syntax and safety
                self.evaluator.validate(rule.condition)
            except EvaluationError as e:
                errors.append(
                    f"Rule '{rule.rule_id}': {e}"
                )
        
        if errors:
            error_message = "Rule validation failed:\n" + "\n".join(
                f"  - {error}" for error in errors
            )
            raise RuleConfigurationError(error_message)
    
    def validate_rule(self, rule: Rule) -> bool:
        """
        Validate a single rule's expression.
        
        Args:
            rule: The rule to validate
        
        Returns:
            True if the rule is valid
        
        Raises:
            RuleConfigurationError: If the rule expression is invalid or unsafe
        
        Example:
            loader = RuleLoader()
            rule = Rule(
                rule_id="test_rule",
                description="Test rule",
                condition="age >= 18",
                weight=0.5
            )
            loader.validate_rule(rule)  # Returns: True
        """
        try:
            self.evaluator.validate(rule.condition)
            return True
        except EvaluationError as e:
            raise RuleConfigurationError(
                f"Rule '{rule.rule_id}' validation failed: {e}"
            )
