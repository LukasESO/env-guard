"""Validate and load environment configuration with no runtime dependencies."""

from env_guard.loader import load_env
from env_guard.schema import EnvSchema, Var
from env_guard.validation import EnvValidationError

__all__ = ["EnvSchema", "EnvValidationError", "Var", "load_env"]
__version__ = "0.1.0"
