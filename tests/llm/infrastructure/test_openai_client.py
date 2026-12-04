import asyncio
import base64
from types import SimpleNamespace

import pytest

from app.llm.application.errors import LlmError
from app.llm.infrastructure.openai_client import OpenAiLlmClient


class FakeOpenAi:
    def __init__(self, text: str | None = "ok", delay: float = 0, error: Exception | None = None):
        self.calls: list[dict] = []
        self._text, self._delay, self._error = text, delay, error
        self.responses = SimpleNamespace(create=self._create)
        self.active = 0
        self.max_active = 0

    async def _create(self, model: str, input: object):
        self.calls.append({"model": model, "input": input})
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            await asyncio.sleep(self._delay)
        finally:
            self.active -= 1
        if self._error:
            raise self._error
        return SimpleNamespace(output_text=self._text)


def client(fake: FakeOpenAi, timeout: float = 5, max_concurrency: int = 2) -> OpenAiLlmClient:
    return OpenAiLlmClient(
        fake, model="gpt-test", timeout_seconds=timeout, max_concurrency=max_concurrency
    )


async def test_generate_sends_prompt_to_configured_model_and_returns_text() -> None:
    fake = FakeOpenAi("hello")
    assert await client(fake).generate("say hi") == "hello"
    assert fake.calls[0]["model"] == "gpt-test"
    assert fake.calls[0]["input"] == "say hi"


async def test_generate_from_pdf_sends_the_pdf_as_a_base64_file_and_the_prompt() -> None:
    fake = FakeOpenAi("# md")
    assert await client(fake).generate_from_pdf("to markdown", b"%PDF-x") == "# md"
    (message,) = fake.calls[0]["input"]
    file_part, text_part = message["content"]
    assert file_part["type"] == "input_file"
    assert file_part["file_data"] == (
        "data:application/pdf;base64," + base64.b64encode(b"%PDF-x").decode()
    )
    assert text_part == {"type": "input_text", "text": "to markdown"}


async def test_empty_response_is_an_error() -> None:
    with pytest.raises(LlmError):
        await client(FakeOpenAi(text="  ")).generate("x")


async def test_timeout_becomes_a_safe_error() -> None:
    with pytest.raises(LlmError) as info:
        await client(FakeOpenAi(delay=1), timeout=0.01).generate("x")
    assert "timed out" in str(info.value)


async def test_sdk_errors_are_wrapped_without_leaking_details() -> None:
    with pytest.raises(LlmError) as info:
        await client(FakeOpenAi(error=RuntimeError("key=SECRET"))).generate("x")
    assert "SECRET" not in str(info.value)


async def test_concurrency_is_limited() -> None:
    fake = FakeOpenAi(delay=0.02)
    c = client(fake, max_concurrency=2)
    await asyncio.gather(*(c.generate("x") for _ in range(6)))
    assert fake.max_active == 2
