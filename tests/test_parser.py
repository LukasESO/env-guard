from env_guard.parser import parse_dotenv


def test_parses_quotes_comments_multiline_and_expansion() -> None:
    result = parse_dotenv(
        'BASE=hello\n'
        'PLAIN=${BASE}-world # trailing comment\n'
        "SINGLE=' literal # text '\n"
        'DOUBLE="line one\\nline two"\n'
        'MULTI="first\nsecond"\n',
        environ={},
    )
    assert result == {
        "BASE": "hello",
        "PLAIN": "hello-world",
        "SINGLE": " literal # text ",
        "DOUBLE": "line one\nline two",
        "MULTI": "first\nsecond",
    }


def test_environment_takes_precedence_and_is_not_reloaded_from_file() -> None:
    result = parse_dotenv("TOKEN=file\nCOPY=$TOKEN\n", environ={"TOKEN": "process"})
    assert result == {"COPY": "process"}


def test_rejects_unterminated_quotes() -> None:
    try:
        parse_dotenv('VALUE="missing', environ={})
    except ValueError as error:
        assert "Unterminated" in str(error)
    else:
        raise AssertionError("Expected malformed dotenv input to fail")
