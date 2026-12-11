# Contributing

Thanks for helping improve env-guard. Bug reports, documentation fixes, and focused pull requests are welcome.

## Development setup

```shell
git clone https://github.com/LukasESO/env-guard.git
cd env-guard
python -m pip install -e ".[dev]"
pytest
ruff check .
```

The runtime package must remain dependency-free and support Python 3.10+. Add focused tests for behavior changes and avoid committing real environment files, credentials, or generated artifacts unrelated to the change.

## Pull requests

Please describe the behavior being changed, include tests where appropriate, and ensure the test suite and Ruff pass on your branch. Keep changes scoped and update user-facing documentation when behavior or the CLI changes.
