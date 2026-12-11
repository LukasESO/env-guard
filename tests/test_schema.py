import json

import pytest

from env_guard.schema import EnvSchema, Var


def test_loads_toml_schema(tmp_path) -> None:
    path = tmp_path / "env.schema.toml"
    path.write_text(
        '[[vars]]\nname = "MODE"\ntype = "enum"\nchoices = ["dev", "prod"]\nrequired = true\n',
        encoding="utf-8",
    )
    schema = EnvSchema.from_file(path)
    assert schema.vars == (Var("MODE", type="enum", choices=("dev", "prod")),)


def test_loads_json_schema(tmp_path) -> None:
    path = tmp_path / "schema.json"
    content = json.dumps({"vars": [{"name": "COUNT", "type": "int", "default": 2}]})
    path.write_text(content, encoding="utf-8")
    assert EnvSchema.from_file(path).vars[0].default == 2


def test_rejects_duplicate_names_and_invalid_definitions() -> None:
    with pytest.raises(ValueError, match="unique"):
        EnvSchema([Var("SAME"), Var("SAME")])
    with pytest.raises(ValueError, match="choices"):
        Var("MODE", type="enum")
