"""Command-line interface for env-guard."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from env_guard.generator import check_example, write_example
from env_guard.loader import load_env
from env_guard.schema import EnvSchema
from env_guard.validation import EnvValidationError

_INITIAL_SCHEMA = '''# Environment configuration for env-guard.

[[vars]]
name = "APP_ENV"
type = "enum"
choices = ["development", "test", "production"]
required = true
description = "Application runtime environment."

[[vars]]
name = "PORT"
type = "port"
required = false
default = 8000
description = "Port used by the local web server."

[[vars]]
name = "DATABASE_URL"
type = "url"
required = true
secret = true
description = "Connection URL for the primary database."
'''


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="env-guard",
        description="Validate environment variables and sync examples.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    validate_command = commands.add_parser(
        "validate",
        help="validate configured environment variables",
    )
    validate_command.add_argument("--env", default=".env", help="dotenv file (default: .env)")
    validate_command.add_argument("--schema", default="env.schema.toml", help="schema file")

    sync_command = commands.add_parser("sync-example", help="write a generated .env.example")
    sync_command.add_argument("--schema", default="env.schema.toml", help="schema file")
    sync_command.add_argument("--out", default=".env.example", help="output file")

    check_command = commands.add_parser(
        "check-example",
        help="check whether .env.example is up to date",
    )
    check_command.add_argument("--schema", default="env.schema.toml", help="schema file")
    check_command.add_argument("--example", default=".env.example", help="example file")

    init_command = commands.add_parser("init", help="create a starter env.schema.toml")
    init_command.add_argument("--out", default="env.schema.toml", help="output file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "init":
            output = Path(args.out)
            if output.exists():
                print(f"Refusing to overwrite existing file: {output}", file=sys.stderr)
                return 1
            output.write_text(_INITIAL_SCHEMA, encoding="utf-8")
            print(f"Created {output}")
            return 0

        schema = EnvSchema.from_file(args.schema)
        if args.command == "validate":
            load_env(schema, env_file=args.env)
            print("Environment is valid.")
            return 0
        if args.command == "sync-example":
            write_example(schema, args.out)
            print(f"Wrote {args.out}")
            return 0
        if args.command == "check-example":
            if check_example(schema, args.example):
                print(f"{args.example} is up to date.")
                return 0
            print(f"{args.example} is out of date; run env-guard sync-example.", file=sys.stderr)
            return 1
    except EnvValidationError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(f"env-guard: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
