"""
Safe expression evaluator for rule conditions.

This module provides a secure way to evaluate boolean expressions using the simpleeval library.
It restricts evaluation to whitelisted operators and ensures expressions return boolean values.
"""

import ast
import operator
from typing import Any, Dict

from simpleeval import SimpleEval, NameNotDefined, OperatorNotDefined, FeatureNotAvailable


class EvaluationError(Exception):
    """Exception raised when expression evaluation fails."""
    pass


class SafeExpressionEvaluator:
    """
    Safely evaluates boolean expressions with restricted operations.
    
    This evaluator uses simpleeval to prevent code injection vulnerabilities
    by only allowing whitelisted operators and preventing access to system
    functions, file operations, or network operations.
    
    Supported operators:
    - Comparison: ==, !=, <, <=, >, >=
    - Logical: and, or, not
    - Membership: in, not in
    
    Example:
        evaluator = SafeExpressionEvaluator()
        result = evaluator.evaluate("age >= 18", {"age": 25})
        # Returns: True
    """
    
    def __init__(self):
        """Initialize the safe expression evaluator with whitelisted operators."""
        self.evaluator = SimpleEval()
        
        # Whitelist safe operators only
        self.evaluator.operators = {
            # Comparison operators
            ast.Eq: operator.eq,        # ==
            ast.NotEq: operator.ne,     # !=
            ast.Lt: operator.lt,        # <
            ast.LtE: operator.le,       # <=
            ast.Gt: operator.gt,        # >
            ast.GtE: operator.ge,       # >=
            # Logical operators
            ast.And: operator.and_,     # and
            ast.Or: operator.or_,       # or
            ast.Not: operator.not_,     # not
            # Membership operators
            ast.In: lambda x, y: x in y,      # in
            ast.NotIn: lambda x, y: x not in y,  # not in
        }
        
        # Disable functions to prevent function calls
        self.evaluator.functions = {}
        
        # Names will be set per evaluation with the context
        self.evaluator.names = {}
        
        # Enable list and tuple literals for membership testing (e.g., "country in ['US', 'GB']")
        # This is safe because we're only allowing literal values, not arbitrary expressions
        self.evaluator.nodes[ast.List] = self._eval_list
        self.evaluator.nodes[ast.Tuple] = self._eval_tuple
    
    def _eval_list(self, node):
        """Evaluate a list literal."""
        return [self.evaluator._eval(item) for item in node.elts]
    
    def _eval_tuple(self, node):
        """Evaluate a tuple literal."""
        return tuple(self.evaluator._eval(item) for item in node.elts)
    
    def evaluate(self, expression: str, context: Dict[str, Any]) -> bool:
        """
        Safely evaluate a boolean expression with the given context.
        
        Args:
            expression: The boolean expression to evaluate (e.g., "age >= 18")
            context: Dictionary of variable names and their values
        
        Returns:
            The boolean result of the expression evaluation
        
        Raises:
            EvaluationError: If the expression is invalid, unsafe, or doesn't return a boolean
        
        Example:
            evaluator = SafeExpressionEvaluator()
            result = evaluator.evaluate(
                "age >= 18 and kyc_verified == True",
                {"age": 25, "kyc_verified": True}
            )
            # Returns: True
        """
        if not expression or not isinstance(expression, str):
            raise EvaluationError("Expression must be a non-empty string")
        
        if not isinstance(context, dict):
            raise EvaluationError("Context must be a dictionary")
        
        try:
            # Set the context for this evaluation
            self.evaluator.names = context.copy()
            
            # Evaluate the expression
            result = self.evaluator.eval(expression)
            
            # Ensure the result is a boolean
            if not isinstance(result, bool):
                raise EvaluationError(
                    f"Expression must evaluate to boolean, got {type(result).__name__}"
                )
            
            return result
            
        except EvaluationError:
            # Re-raise our own errors
            raise
        except NameNotDefined as e:
            raise EvaluationError(f"Undefined variable in expression: {e}")
        except OperatorNotDefined as e:
            # This happens when trying to use arithmetic operators like +, -, *, /
            # which we don't allow since they don't return booleans
            raise EvaluationError(f"Operator not allowed in boolean expression: {e}")
        except FeatureNotAvailable as e:
            raise EvaluationError(f"Feature not allowed in expression: {e}")
        except SyntaxError as e:
            raise EvaluationError(f"Invalid expression syntax: {e}")
        except TypeError as e:
            raise EvaluationError(f"Type error in expression: {e}")
        except Exception as e:
            raise EvaluationError(f"Failed to evaluate expression: {e}")
    
    def validate(self, expression: str) -> bool:
        """
        Validate that an expression has valid syntax without evaluating it.
        
        Args:
            expression: The expression to validate
        
        Returns:
            True if the expression is syntactically valid
        
        Raises:
            EvaluationError: If the expression has invalid syntax or uses disallowed operations
        
        Example:
            evaluator = SafeExpressionEvaluator()
            evaluator.validate("age >= 18")  # Returns: True
            evaluator.validate("import os")  # Raises: EvaluationError
        """
        if not expression or not isinstance(expression, str):
            raise EvaluationError("Expression must be a non-empty string")
        
        # Check for import statements before parsing (they can't be parsed in eval mode)
        if 'import ' in expression:
            raise EvaluationError("Import statements are not allowed in expressions")
        
        try:
            # Parse the expression to check syntax
            tree = ast.parse(expression, mode='eval')
            
            # Check for disallowed operations
            self._check_safe_ast(tree)
            
            return True
            
        except SyntaxError as e:
            raise EvaluationError(f"Invalid expression syntax: {e}")
        except EvaluationError:
            # Re-raise our own errors
            raise
        except Exception as e:
            raise EvaluationError(f"Expression validation failed: {e}")
    
    def _check_safe_ast(self, tree: ast.AST) -> None:
        """
        Check that the AST only contains safe operations.
        
        Args:
            tree: The AST to check
        
        Raises:
            EvaluationError: If the AST contains disallowed operations
        """
        for node in ast.walk(tree):
            # Disallow imports
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                raise EvaluationError("Import statements are not allowed in expressions")
            
            # Disallow attribute access (prevents object manipulation)
            if isinstance(node, ast.Attribute):
                raise EvaluationError("Attribute access is not allowed in expressions")
            
            # Disallow function calls (except those in our whitelist, which is empty)
            if isinstance(node, ast.Call):
                raise EvaluationError("Function calls are not allowed in expressions")
            
            # Disallow subscripting (prevents list/dict access)
            if isinstance(node, ast.Subscript):
                raise EvaluationError("Subscript operations are not allowed in expressions")
