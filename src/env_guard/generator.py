"""Generate and check schema-synchronized .env.example files."""

from __future__ import annotations

import json
from pathlib import Path

from env_guard.schema import EnvSchema, Var


def render_example(schema: EnvSchema) -> str:
    """Render a stable, documented dotenv example from a schema."""
    sections: list[str] = []
    for variable in schema.vars:
        lines: list[str] = []
        if variable.description:
            lines.extend(f"# {line}" for line in variable.description.splitlines())
        metadata = f"# type: {variable.type}; {'required' if variable.required else 'optional'}"
        if variable.secret:
            metadata += "; secret"
        lines.append(metadata)
        value = _example_value(variable)
        lines.append(f"{variable.name}={value}")
        sections.append("\n".join(lines))
    return "\n\n".join(sections) + ("\n" if sections else "")


def write_example(schema: EnvSchema, path: str | Path) -> None:
    """Write a generated example file."""
    Path(path).write_text(render_example(schema), encoding="utf-8")


def check_example(schema: EnvSchema, path: str | Path) -> bool:
    """Return whether the target file exactly matches the generated example."""
    try:
        current = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return False
    return current == render_example(schema)


def _example_value(variable: Var) -> str:
    if variable.secret:
        return ""
    if variable.has_default:
        default = variable.default
        if isinstance(default, (dict, list)):
            return json.dumps(default, separators=(",", ":"))
        return str(default)
    if variable.type == "bool":
        return "false"
    if variable.type == "list":
        return ""
    if variable.type == "enum":
        return variable.choices[0]
    if variable.type == "json":
        return "{}"
    return ""
