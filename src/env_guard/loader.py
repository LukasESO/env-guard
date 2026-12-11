"""Load dotenv files and validate application environment."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from env_guard.parser import load_dotenv
from env_guard.schema import EnvSchema
from env_guard.validation import validate


def load_env(
    schema: EnvSchema,
    env_file: str | Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Load and validate configuration; real process variables take precedence."""
    process_env = os.environ if environ is None else environ
    file_values = load_dotenv(env_file, environ=process_env) if env_file is not None else {}
    merged = {**file_values, **process_env}
    return validate(schema, merged)
