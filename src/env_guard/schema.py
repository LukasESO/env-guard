"""Declarative environment variable schemas and schema file loading."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_UNSET = object()
SUPPORTED_TYPES = {"str", "int", "float", "bool", "url", "port", "json", "list", "enum"}


@dataclass(frozen=True)
class Var:
    """Rules for one environment variable."""

    name: str
    type: str = "str"
    required: bool = True
    default: Any = field(default=_UNSET, repr=False)
    secret: bool = False
    pattern: str | None = None
    description: str = ""
    choices: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", self.name):
            raise ValueError(f"Invalid environment variable name: {self.name!r}")
        if self.type not in SUPPORTED_TYPES:
            raise ValueError(f"Unsupported type {self.type!r} for {self.name}")
        if self.type == "enum" and not self.choices:
            raise ValueError(f"Enum variable {self.name} must define choices")
        if self.pattern is not None:
            try:
                re.compile(self.pattern)
            except re.error as exc:
                raise ValueError(f"Invalid pattern for {self.name}: {exc}") from exc

    @property
    def has_default(self) -> bool:
        """Return whether a default value was explicitly supplied."""
        return self.default is not _UNSET


@dataclass(frozen=True)
class EnvSchema:
    """An ordered collection of environment variable definitions."""

    vars: tuple[Var, ...]

    def __init__(self, vars: list[Var] | tuple[Var, ...]) -> None:
        names = [var.name for var in vars]
        if len(set(names)) != len(names):
            raise ValueError("Environment variable names must be unique")
        object.__setattr__(self, "vars", tuple(vars))

    @classmethod
    def from_file(cls, path: str | Path) -> EnvSchema:
        """Load a JSON or TOML schema file."""
        schema_path = Path(path)
        text = schema_path.read_text(encoding="utf-8")
        if schema_path.suffix.lower() == ".json":
            data = json.loads(text)
        elif schema_path.suffix.lower() == ".toml":
            data = _load_toml(text)
        else:
            raise ValueError("Schema file must have a .toml or .json extension")
        if not isinstance(data, dict) or not isinstance(data.get("vars"), list):
            raise ValueError("Schema must contain a 'vars' array")
        return cls([_var_from_mapping(item) for item in data["vars"]])


def _var_from_mapping(item: Any) -> Var:
    if not isinstance(item, dict):
        raise ValueError("Each item in 'vars' must be an object")
    allowed = {"name", "type", "required", "default", "secret", "pattern", "description", "choices"}
    unknown = set(item) - allowed
    if unknown:
        raise ValueError(f"Unknown schema keys: {', '.join(sorted(unknown))}")
    try:
        return Var(
            name=item["name"],
            type=item.get("type", "str"),
            required=item.get("required", True),
            default=item.get("default", _UNSET),
            secret=item.get("secret", False),
            pattern=item.get("pattern"),
            description=item.get("description", ""),
            choices=tuple(item.get("choices", ())),
        )
    except KeyError as exc:
        raise ValueError("Each variable must have a 'name'") from exc


def _load_toml(text: str) -> dict[str, Any]:
    """Read the schema's small TOML subset, with tomllib when available."""
    try:
        import tomllib
    except ModuleNotFoundError:
        return _load_simple_toml(text)
    return tomllib.loads(text)


def _load_simple_toml(text: str) -> dict[str, Any]:
    """Parse [[vars]] tables and scalar/array values for Python 3.10."""
    result: dict[str, Any] = {"vars": []}
    current: dict[str, Any] | None = None
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line == "[[vars]]":
            current = {}
            result["vars"].append(current)
            continue
        if current is None or "=" not in line:
            raise ValueError(f"Invalid TOML schema at line {line_number}")
        key, raw_value = (part.strip() for part in line.split("=", 1))
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ValueError(f"Invalid key at line {line_number}")
        current[key] = _parse_toml_value(raw_value, line_number)
    return result


def _parse_toml_value(raw: str, line_number: int) -> Any:
    if raw in {"true", "false"}:
        return raw == "true"
    if raw.startswith('"') and raw.endswith('"'):
        return json.loads(raw)
    if raw.startswith("'") and raw.endswith("'"):
        return raw[1:-1]
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [_parse_toml_value(part.strip(), line_number) for part in _split_toml_array(inner)]
    try:
        return int(raw)
    except ValueError:
        try:
            return float(raw)
        except ValueError as exc:
            raise ValueError(f"Unsupported TOML value at line {line_number}") from exc


def _split_toml_array(value: str) -> list[str]:
    parts: list[str] = []
    start = 0
    quote: str | None = None
    escaped = False
    for index, character in enumerate(value):
        if escaped:
            escaped = False
        elif character == "\\" and quote == '"':
            escaped = True
        elif quote:
            if character == quote:
                quote = None
        elif character in {"'", '"'}:
            quote = character
        elif character == ",":
            parts.append(value[start:index])
            start = index + 1
    parts.append(value[start:])
    return parts
