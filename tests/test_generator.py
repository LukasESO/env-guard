from env_guard import EnvSchema, Var
from env_guard.generator import check_example, write_example


def test_secret_is_not_written_and_example_is_synchronized(tmp_path) -> None:
    schema = EnvSchema(
        [
            Var("API_TOKEN", secret=True, default="must-never-appear", description="Access token."),
            Var("PORT", type="port", default=8080),
        ]
    )
    target = tmp_path / ".env.example"
    write_example(schema, target)
    content = target.read_text(encoding="utf-8")
    assert "must-never-appear" not in content
    assert "API_TOKEN=" in content
    assert "PORT=8080" in content
    assert check_example(schema, target)
    target.write_text("stale\n", encoding="utf-8")
    assert not check_example(schema, target)
