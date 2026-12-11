# env-guard

[![CI](https://github.com/LukasESO/env-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/LukasESO/env-guard/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/env-guard)](https://pypi.org/project/env-guard/)
[![Python](https://img.shields.io/pypi/pyversions/env-guard)](https://pypi.org/project/env-guard/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Validate, type, and load application environment variables at startup—and keep `.env.example` in sync with a declarative schema.** `env-guard` has no runtime dependencies and targets Python 3.10+.

## Why env-guard?

| | env-guard |
|---|---|
| Runtime dependencies | Zero; Python standard library only |
| Startup diagnostics | Reports all configuration errors together |
| Example-file drift | Generate or check `.env.example` from the schema |
| Secret handling | Masks secret values in errors and omits defaults from examples |
| Interfaces | Small Python API and lightweight CLI |

Supported types are `str`, `int`, `float`, `bool`, `url`, `port`, `json`, `list`, and `enum`. Rules can include required values, defaults, regular-expression patterns, descriptions, and secret masking.

## Install

```shell
pip install env-guard
```

## Python API

```python
from env_guard import EnvSchema, Var, load_env

schema = EnvSchema(
    [
        Var("APP_ENV", type="enum", choices=("development", "production")),
        Var("PORT", type="port", default=8000, required=False),
        Var("DATABASE_URL", type="url", secret=True),
    ]
)

settings = load_env(schema, env_file=".env")
print(settings["PORT"])  # int: 8000
```

`load_env` returns validated, coerced values. Variables already present in `os.environ` take precedence over values loaded from the dotenv file. A validation failure raises `EnvValidationError` with all issues; secret values are redacted.

## Schema files

`env.schema.toml`:

```toml
[[vars]]
name = "APP_ENV"
type = "enum"
choices = ["development", "production"]
required = true
description = "Application runtime environment."

[[vars]]
name = "PORT"
type = "port"
required = false
default = 8000
description = "Port used by the web server."

[[vars]]
name = "DATABASE_URL"
type = "url"
secret = true
description = "Connection URL for the primary database."
```

JSON schemas use the same structure with a top-level `vars` array. TOML is supported on Python 3.10 as well as newer versions; no TOML package is installed.

## CLI

```shell
env-guard init
env-guard validate --env .env --schema env.schema.toml
env-guard sync-example --schema env.schema.toml --out .env.example
env-guard check-example --schema env.schema.toml --example .env.example
```

`check-example` exits non-zero if the generated content differs, making it suitable for local hooks and CI.

## pre-commit

Install env-guard in your project and add this hook:

```yaml
repos:
  - repo: https://github.com/LukasESO/env-guard
    rev: v0.1.0
    hooks:
      - id: env-guard-check-example
        args: [--schema, env.schema.toml, --example, .env.example]
```

Create a release tag before using it as `rev`, or pin the commit SHA. The hook is a local Python entry point and has no additional runtime dependencies.

## GitHub Actions

```yaml
- name: Install env-guard
  run: python -m pip install env-guard
- name: Check environment example
  run: env-guard check-example --schema env.schema.toml --example .env.example
```

## Security notes

Mark credentials and other sensitive values with `secret = true` (or `secret=True` in Python). Their supplied values are never included in validation diagnostics, and their defaults are never rendered into `.env.example`. Treat actual `.env` files as secrets and do not commit them.

## License

MIT. See [LICENSE](LICENSE).
