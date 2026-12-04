import asyncio
from types import SimpleNamespace

import pytest

from app.llm.application.errors import LlmError
from app.llm.infrastructure.gemini_client import GeminiLlmClient


class FakeGenai:
    def __init__(self, text: str | None = "ok", delay: float = 0, error: Exception | None = None):
        self.calls: list[dict] = []
        self._text, self._delay, self._error = text, delay, error
        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=self._generate))
        self.active = 0
        self.max_active = 0

    async def _generate(self, model: str, contents: object, config: object = None):
        self.calls.append({"model": model, "contents": contents})
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            await asyncio.sleep(self._delay)
        finally:
            self.active -= 1
        if self._error:
            raise self._error
        return SimpleNamespace(text=self._text)


def client(fake: FakeGenai, timeout: float = 5, max_concurrency: int = 2) -> GeminiLlmClient:
    return GeminiLlmClient(
        fake, model="gemini-test", timeout_seconds=timeout, max_concurrency=max_concurrency
    )


async def test_generate_sends_prompt_to_configured_model_and_returns_text() -> None:
    fake = FakeGenai("hello")
    assert await client(fake).generate("say hi") == "hello"
    assert fake.calls[0]["model"] == "gemini-test"


async def test_generate_from_pdf_sends_pdf_part_and_prompt() -> None:
    fake = FakeGenai("# md")
    assert await client(fake).generate_from_pdf("to markdown", b"%PDF-x") == "# md"
    assert len(fake.calls[0]["contents"]) == 2


async def test_empty_response_is_an_error() -> None:
    with pytest.raises(LlmError):
        await client(FakeGenai(text=None)).generate("x")


async def test_timeout_becomes_a_safe_error() -> None:
    with pytest.raises(LlmError) as info:
        await client(FakeGenai(delay=1), timeout=0.01).generate("x")
    assert "timed out" in str(info.value)


async def test_sdk_errors_are_wrapped_without_leaking_details() -> None:
    with pytest.raises(LlmError) as info:
        await client(FakeGenai(error=RuntimeError("key=SECRET"))).generate("x")
    assert "SECRET" not in str(info.value)


async def test_concurrency_is_limited() -> None:
    fake = FakeGenai(delay=0.02)
    c = client(fake, max_concurrency=2)
    await asyncio.gather(*(c.generate("x") for _ in range(6)))
    assert fake.max_active == 2
