"""Value coercion, validation, and aggregated configuration errors."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

from env_guard.schema import EnvSchema, Var


class EnvValidationError(ValueError):
    """Raised when one or more environment variables fail validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = tuple(errors)
        report = "\n".join(f"  - {error}" for error in errors)
        super().__init__(f"Environment validation failed:\n{report}")


def validate(schema: EnvSchema, values: Mapping[str, str]) -> dict[str, Any]:
    """Validate all declared values and return their coerced values."""
    result: dict[str, Any] = {}
    errors: list[str] = []
    for variable in schema.vars:
        present = variable.name in values
        if not present and variable.has_default:
            raw: Any = variable.default
        elif not present:
            if variable.required:
                errors.append(f"{variable.name}: required value is missing")
            continue
        else:
            raw = values[variable.name]

        display_value = "<redacted>" if variable.secret else repr(raw)
        try:
            converted = _coerce(raw, variable)
            if variable.pattern is not None and not re.fullmatch(variable.pattern, str(converted)):
                raise ValueError(f"value does not match pattern {variable.pattern!r}")
            result[variable.name] = converted
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            reason = "invalid value" if variable.secret else str(exc)
            errors.append(f"{variable.name}: {reason} (value: {display_value})")
    if errors:
        raise EnvValidationError(errors)
    return result


def _coerce(value: Any, variable: Var) -> Any:
    if variable.type == "str":
        return str(value).strip()
    if variable.type == "int":
        if isinstance(value, bool):
            raise ValueError("expected an integer")
        return int(str(value).strip())
    if variable.type == "float":
        if isinstance(value, bool):
            raise ValueError("expected a number")
        return float(str(value).strip())
    if variable.type == "bool":
        normalized = str(value).strip().lower()
        truthy = {"true", "yes", "1", "on"}
        falsy = {"false", "no", "0", "off"}
        if normalized in truthy:
            return True
        if normalized in falsy:
            return False
        raise ValueError("expected true/false, yes/no, on/off, or 1/0")
    if variable.type == "port":
        port = int(str(value).strip())
        if not 1 <= port <= 65535:
            raise ValueError("port must be between 1 and 65535")
        return port
    if variable.type == "url":
        url = str(value).strip()
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or not parsed.hostname:
            raise ValueError("expected an absolute HTTP or HTTPS URL")
        try:
            _ = parsed.port
        except ValueError as exc:
            raise ValueError("URL contains an invalid port") from exc
        return url
    if variable.type == "json":
        return json.loads(value if isinstance(value, str) else json.dumps(value))
    if variable.type == "list":
        if isinstance(value, list):
            return [str(item).strip() for item in value]
        return [item.strip() for item in str(value).split(",") if item.strip()]
    if variable.type == "enum":
        normalized = str(value).strip()
        if normalized not in variable.choices:
            raise ValueError(f"expected one of {', '.join(variable.choices)}")
        return normalized
    raise ValueError(f"unsupported type {variable.type!r}")
