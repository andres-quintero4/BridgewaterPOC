from fakeredis import FakeAsyncRedis

from app.container import build_worker, enabled_parsers
from app.shared.settings import Settings


def test_openai_parser_is_unavailable_without_a_key() -> None:
    assert enabled_parsers(Settings(_env_file=None, openai_api_key="")) == {"pypdf", "gemini"}


def test_openai_parser_is_available_with_a_key() -> None:
    settings = Settings(_env_file=None, openai_api_key="k")
    assert enabled_parsers(settings) == {"pypdf", "gemini", "openai"}


def test_openai_default_model_is_gpt_5_mini() -> None:
    assert Settings(_env_file=None).openai_model == "gpt-5-mini"


def test_worker_builds_with_and_without_the_openai_key() -> None:
    for key in ("", "k"):
        settings = Settings(_env_file=None, gemini_api_key="g", openai_api_key=key)
        loop, _queue = build_worker(settings, FakeAsyncRedis(), consumer="t")
        assert loop is not None
