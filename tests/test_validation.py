import pytest

from env_guard import EnvSchema, EnvValidationError, Var, load_env
from env_guard.validation import validate


def test_coerces_supported_types() -> None:
    schema = EnvSchema(
        [
            Var("TEXT"),
            Var("COUNT", type="int"),
            Var("RATIO", type="float"),
            Var("ENABLED", type="bool"),
            Var("PORT", type="port"),
            Var("URL", type="url"),
            Var("DATA", type="json"),
            Var("ITEMS", type="list"),
            Var("MODE", type="enum", choices=("dev", "prod")),
        ]
    )
    result = validate(
        schema,
        {
            "TEXT": " hello ",
            "COUNT": "4",
            "RATIO": "1.5",
            "ENABLED": "yes",
            "PORT": "8080",
            "URL": "https://example.test/path",
            "DATA": '{"ok":true}',
            "ITEMS": "a, b",
            "MODE": "prod",
        },
    )
    assert result == {
        "TEXT": "hello",
        "COUNT": 4,
        "RATIO": 1.5,
        "ENABLED": True,
        "PORT": 8080,
        "URL": "https://example.test/path",
        "DATA": {"ok": True},
        "ITEMS": ["a", "b"],
        "MODE": "prod",
    }


def test_aggregates_errors_and_masks_secrets() -> None:
    schema = EnvSchema(
        [
            Var("TOKEN", type="int", secret=True),
            Var("PORT", type="port"),
            Var("MISSING", required=True),
        ]
    )
    with pytest.raises(EnvValidationError) as caught:
        validate(schema, {"TOKEN": "never-print-me", "PORT": "70000"})
    message = str(caught.value)
    assert "TOKEN" in message and "<redacted>" in message
    assert "never-print-me" not in message
    assert "PORT" in message and "MISSING" in message


def test_defaults_and_pattern_are_applied() -> None:
    schema = EnvSchema([Var("WORKERS", type="int", default=3), Var("CODE", pattern=r"[A-Z]{2}")])
    assert validate(schema, {"CODE": "AB"}) == {"WORKERS": 3, "CODE": "AB"}
    with pytest.raises(EnvValidationError):
        validate(schema, {"CODE": "bad"})


def test_load_env_uses_process_values_over_dotenv(tmp_path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("PORT=8000\n", encoding="utf-8")
    schema = EnvSchema([Var("PORT", type="port")])
    assert load_env(schema, env_file, environ={"PORT": "9000"}) == {"PORT": 9000}
