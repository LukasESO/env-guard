"""A small, dependency-free parser for dotenv files."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path

_ASSIGNMENT = re.compile(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$")
_EXPANSION = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)")


def parse_dotenv(text: str, environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """Parse dotenv content, supporting quotes, comments, multiline quotes, and expansion."""
    base = os.environ if environ is None else environ
    raw_values: dict[str, str] = {}
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if not line or line.startswith("#"):
            continue
        match = _ASSIGNMENT.match(line)
        if match is None:
            raise ValueError(f"Invalid .env assignment on line {index}")
        key, value = match.groups()
        value = value.strip()
        if value.startswith(("'", '"')):
            quote = value[0]
            collected = [value[1:]]
            while not _has_closing_quote(collected[-1], quote):
                if index >= len(lines):
                    raise ValueError(f"Unterminated quoted value for {key} on line {index}")
                collected.append(lines[index])
                index += 1
            joined = "\n".join(collected)
            content, trailing = _split_quoted(joined, quote)
            if trailing.strip() and not trailing.lstrip().startswith("#"):
                raise ValueError(f"Unexpected text after quoted value for {key}")
            value = content
            if quote == '"':
                value = _expand(value, {**raw_values, **base})
        else:
            value = _strip_comment(value).strip()
            value = _expand(value, {**raw_values, **base})
        raw_values[key] = value
    return {key: value for key, value in raw_values.items() if key not in base}


def load_dotenv(path: str | Path, environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """Read and parse a dotenv file without mutating the process environment."""
    return parse_dotenv(Path(path).read_text(encoding="utf-8"), environ=environ)


def _has_closing_quote(value: str, quote: str) -> bool:
    escaped = False
    for character in value:
        if escaped:
            escaped = False
        elif character == "\\" and quote == '"':
            escaped = True
        elif character == quote:
            return True
    return False


def _split_quoted(value: str, quote: str) -> tuple[str, str]:
    escaped = False
    for index, character in enumerate(value):
        if escaped:
            escaped = False
        elif character == "\\" and quote == '"':
            escaped = True
        elif character == quote:
            content = value[:index]
            if quote == '"':
                content = content.replace(r"\n", "\n").replace(r"\r", "\r")
                content = content.replace(r"\"", '"').replace(r"\\", "\\")
            return content, value[index + 1 :]
    raise ValueError("Unterminated quoted value")


def _strip_comment(value: str) -> str:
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
        elif character == "#":
            return value[:index].rstrip()
    return value


def _expand(value: str, variables: Mapping[str, str]) -> str:
    def replacement(match: re.Match[str]) -> str:
        key = match.group(1) or match.group(2) or ""
        return variables.get(key, "")

    return _EXPANSION.sub(replacement, value)
