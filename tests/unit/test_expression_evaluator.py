"""
Unit tests for SafeExpressionEvaluator.

Tests cover:
- Basic expression evaluation with comparison operators
- Logical operators (and, or, not)
- Membership operators (in, not in)
- Boolean return type validation
- Error handling for invalid expressions
- Safety checks for disallowed operations
"""

import pytest

from decision_engine.expression_evaluator import EvaluationError, SafeExpressionEvaluator


class TestSafeExpressionEvaluator:
    """Test suite for SafeExpressionEvaluator class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.evaluator = SafeExpressionEvaluator()
    
    # Test comparison operators
    
    def test_equality_operator(self):
        """Test == operator."""
        assert self.evaluator.evaluate("age == 25", {"age": 25}) is True
        assert self.evaluator.evaluate("age == 25", {"age": 30}) is False
        assert self.evaluator.evaluate("country == 'US'", {"country": "US"}) is True
        assert self.evaluator.evaluate("kyc_verified == True", {"kyc_verified": True}) is True
    
    def test_inequality_operator(self):
        """Test != operator."""
        assert self.evaluator.evaluate("age != 25", {"age": 30}) is True
        assert self.evaluator.evaluate("age != 25", {"age": 25}) is False
        assert self.evaluator.evaluate("country != 'US'", {"country": "GB"}) is True
    
    def test_less_than_operator(self):
        """Test < operator."""
        assert self.evaluator.evaluate("age < 18", {"age": 17}) is True
        assert self.evaluator.evaluate("age < 18", {"age": 18}) is False
        assert self.evaluator.evaluate("age < 18", {"age": 25}) is False
    
    def test_less_than_or_equal_operator(self):
        """Test <= operator."""
        assert self.evaluator.evaluate("age <= 18", {"age": 17}) is True
        assert self.evaluator.evaluate("age <= 18", {"age": 18}) is True
        assert self.evaluator.evaluate("age <= 18", {"age": 19}) is False
    
    def test_greater_than_operator(self):
        """Test > operator."""
        assert self.evaluator.evaluate("age > 18", {"age": 19}) is True
        assert self.evaluator.evaluate("age > 18", {"age": 18}) is False
        assert self.evaluator.evaluate("age > 18", {"age": 17}) is False
    
    def test_greater_than_or_equal_operator(self):
        """Test >= operator."""
        assert self.evaluator.evaluate("age >= 18", {"age": 19}) is True
        assert self.evaluator.evaluate("age >= 18", {"age": 18}) is True
        assert self.evaluator.evaluate("age >= 18", {"age": 17}) is False
    
    # Test logical operators
    
    def test_and_operator(self):
        """Test and operator."""
        assert self.evaluator.evaluate(
            "age >= 18 and kyc_verified == True",
            {"age": 25, "kyc_verified": True}
        ) is True
        assert self.evaluator.evaluate(
            "age >= 18 and kyc_verified == True",
            {"age": 25, "kyc_verified": False}
        ) is False
        assert self.evaluator.evaluate(
            "age >= 18 and kyc_verified == True",
            {"age": 17, "kyc_verified": True}
        ) is False
    
    def test_or_operator(self):
        """Test or operator."""
        assert self.evaluator.evaluate(
            "age < 18 or kyc_verified == False",
            {"age": 17, "kyc_verified": True}
        ) is True
        assert self.evaluator.evaluate(
            "age < 18 or kyc_verified == False",
            {"age": 25, "kyc_verified": False}
        ) is True
        assert self.evaluator.evaluate(
            "age < 18 or kyc_verified == False",
            {"age": 25, "kyc_verified": True}
        ) is False
    
    def test_not_operator(self):
        """Test not operator."""
        assert self.evaluator.evaluate("not kyc_verified", {"kyc_verified": False}) is True
        assert self.evaluator.evaluate("not kyc_verified", {"kyc_verified": True}) is False
        assert self.evaluator.evaluate(
            "not (age < 18)",
            {"age": 25}
        ) is True
    
    def test_complex_logical_expression(self):
        """Test complex expressions with multiple logical operators."""
        context = {
            "age": 25,
            "kyc_verified": True,
            "account_age_days": 100,
            "monthly_volume": 5000
        }
        
        # Complex AND/OR combination
        assert self.evaluator.evaluate(
            "age >= 18 and (kyc_verified == True or account_age_days >= 90)",
            context
        ) is True
        
        # Multiple conditions
        assert self.evaluator.evaluate(
            "age >= 18 and kyc_verified == True and account_age_days >= 90 and monthly_volume >= 1000",
            context
        ) is True
    
    # Test membership operators
    
    def test_in_operator(self):
        """Test in operator."""
        assert self.evaluator.evaluate(
            "country in ['US', 'GB', 'CA']",
            {"country": "US"}
        ) is True
        assert self.evaluator.evaluate(
            "country in ['US', 'GB', 'CA']",
            {"country": "FR"}
        ) is False
    
    def test_not_in_operator(self):
        """Test not in operator."""
        assert self.evaluator.evaluate(
            "country not in ['US', 'GB', 'CA']",
            {"country": "FR"}
        ) is True
        assert self.evaluator.evaluate(
            "country not in ['US', 'GB', 'CA']",
            {"country": "US"}
        ) is False
    
    # Test boolean return type validation
    
    def test_non_boolean_result_raises_error(self):
        """Test that non-boolean results raise EvaluationError."""
        # Arithmetic operators are not allowed (they don't return booleans)
        with pytest.raises(EvaluationError, match="Operator not allowed"):
            self.evaluator.evaluate("age + 10", {"age": 25})
        
        with pytest.raises(EvaluationError, match="must evaluate to boolean"):
            self.evaluator.evaluate("'hello'", {})
        
        with pytest.raises(EvaluationError, match="must evaluate to boolean"):
            self.evaluator.evaluate("42", {})
    
    # Test error handling
    
    def test_empty_expression_raises_error(self):
        """Test that empty expressions raise EvaluationError."""
        with pytest.raises(EvaluationError, match="must be a non-empty string"):
            self.evaluator.evaluate("", {"age": 25})
    
    def test_none_expression_raises_error(self):
        """Test that None expression raises EvaluationError."""
        with pytest.raises(EvaluationError, match="must be a non-empty string"):
            self.evaluator.evaluate(None, {"age": 25})
    
    def test_invalid_context_raises_error(self):
        """Test that invalid context raises EvaluationError."""
        with pytest.raises(EvaluationError, match="Context must be a dictionary"):
            self.evaluator.evaluate("age >= 18", "not a dict")
    
    def test_syntax_error_raises_evaluation_error(self):
        """Test that syntax errors raise EvaluationError."""
        with pytest.raises(EvaluationError, match="Invalid expression syntax"):
            self.evaluator.evaluate("age >= ", {"age": 25})
        
        with pytest.raises(EvaluationError, match="Invalid expression syntax"):
            self.evaluator.evaluate("age >=== 18", {"age": 25})
    
    def test_undefined_variable_raises_error(self):
        """Test that undefined variables raise EvaluationError."""
        with pytest.raises(EvaluationError, match="Undefined variable"):
            self.evaluator.evaluate("age >= 18", {"name": "John"})
    
    def test_type_error_raises_evaluation_error(self):
        """Test that type errors raise EvaluationError."""
        with pytest.raises(EvaluationError, match="Type error"):
            self.evaluator.evaluate("age >= 'eighteen'", {"age": 25})
    
    # Test safety checks
    
    def test_function_calls_not_allowed(self):
        """Test that function calls are rejected during validation."""
        with pytest.raises(EvaluationError, match="Function calls are not allowed"):
            self.evaluator.validate("len(country)")
        
        with pytest.raises(EvaluationError, match="Function calls are not allowed"):
            self.evaluator.validate("print('hello')")
    
    def test_import_statements_not_allowed(self):
        """Test that import statements are rejected during validation."""
        with pytest.raises(EvaluationError, match="Import statements are not allowed"):
            self.evaluator.validate("import os")
        
        with pytest.raises(EvaluationError, match="Import statements are not allowed"):
            self.evaluator.validate("from os import path")
    
    def test_attribute_access_not_allowed(self):
        """Test that attribute access is rejected during validation."""
        with pytest.raises(EvaluationError, match="Attribute access is not allowed"):
            self.evaluator.validate("user.age >= 18")
        
        # obj.method() has both attribute access and function call, either error is acceptable
        with pytest.raises(EvaluationError, match="(Attribute access|Function calls) (is|are) not allowed"):
            self.evaluator.validate("obj.method()")
    
    def test_subscript_operations_not_allowed(self):
        """Test that subscript operations are rejected during validation."""
        with pytest.raises(EvaluationError, match="Subscript operations are not allowed"):
            self.evaluator.validate("data[0] == 5")
        
        with pytest.raises(EvaluationError, match="Subscript operations are not allowed"):
            self.evaluator.validate("dict['key'] == 'value'")
    
    # Test validation method
    
    def test_validate_valid_expression(self):
        """Test that valid expressions pass validation."""
        assert self.evaluator.validate("age >= 18") is True
        assert self.evaluator.validate("age >= 18 and kyc_verified == True") is True
        assert self.evaluator.validate("country in ['US', 'GB']") is True
    
    def test_validate_invalid_syntax(self):
        """Test that invalid syntax fails validation."""
        with pytest.raises(EvaluationError, match="Invalid expression syntax"):
            self.evaluator.validate("age >= ")
    
    def test_validate_empty_expression(self):
        """Test that empty expression fails validation."""
        with pytest.raises(EvaluationError, match="must be a non-empty string"):
            self.evaluator.validate("")
    
    # Test edge cases
    
    def test_boolean_literals(self):
        """Test expressions with boolean literals."""
        assert self.evaluator.evaluate("True", {}) is True
        assert self.evaluator.evaluate("False", {}) is False
        assert self.evaluator.evaluate("True and False", {}) is False
        assert self.evaluator.evaluate("True or False", {}) is True
    
    def test_numeric_comparisons(self):
        """Test comparisons with various numeric types."""
        assert self.evaluator.evaluate("value >= 10.5", {"value": 15.7}) is True
        assert self.evaluator.evaluate("value >= 10.5", {"value": 10.5}) is True
        assert self.evaluator.evaluate("value >= 10.5", {"value": 9.3}) is False
    
    def test_string_comparisons(self):
        """Test comparisons with strings."""
        assert self.evaluator.evaluate("name == 'John'", {"name": "John"}) is True
        assert self.evaluator.evaluate("name != 'Jane'", {"name": "John"}) is True
    
    def test_empty_list_membership(self):
        """Test membership with empty list."""
        assert self.evaluator.evaluate("country in []", {"country": "US"}) is False
        assert self.evaluator.evaluate("country not in []", {"country": "US"}) is True
    
    def test_context_isolation(self):
        """Test that evaluations don't affect each other's context."""
        context1 = {"age": 25}
        context2 = {"age": 17}
        
        result1 = self.evaluator.evaluate("age >= 18", context1)
        result2 = self.evaluator.evaluate("age >= 18", context2)
        
        assert result1 is True
        assert result2 is False
        
        # Ensure original contexts are not modified
        assert context1 == {"age": 25}
        assert context2 == {"age": 17}
